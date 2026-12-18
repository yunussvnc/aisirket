import csv
import hmac
from datetime import UTC, datetime, timedelta
import os
import time
from collections.abc import Awaitable, Callable, Iterator
from pathlib import Path
from typing import Literal
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from backend import proposal_template, schedules, tools
from backend.demo import DemoTemplate, demo_csp, render_demo, zip_demo
from backend.discovery import Listing, findings, inspect_html, mock_listing, parse_csv, save_listings, search_serpapi
from backend.finance import AmountInput, BudgetInput, lock_budget, record_deposit as save_deposit, report, totals
from backend.models import Budget, Business, Company, ConversationMessage, DailyTokenBudget, Department, DepartmentAssignment, Employee, EmployeePermission, FinanceEntry, Goal, Lead, Meeting, Operations, Opportunity, OutreachDraft, Proposal, ProviderUsage, Task, User
from backend.opportunities import CandidateInput, OpportunityInput, clean_skills, match_skills
from backend.pilot import pilot_snapshot
from backend.sales import catalog, suggestion
from backend.security import hash_password, verify_password
from backend.token_budget import daily_usage
from backend.workflow import cancel_goal, create_goal, lock_operations, stop_running
from backend.approvals_api import register as register_approvals
from backend.outreach_api import register as register_outreach
from backend.partnership_api import register as register_partnership
from backend.revenue_api import register as register_revenue
from backend.pipeline_api import register as register_pipeline
from backend.instagram_api import register as register_instagram
from backend.whatsapp_api import register as register_whatsapp
from backend.social_api import register as register_social
from backend.site_api import register as register_site
from backend.studio.routes import register as register_studio
from backend.workforce_api import register as register_workforce


MAX_FAILURES, LOCK_SECONDS, MAX_TRACKED = 5, 15 * 60, 10_000


class AttemptLimiter:
    """Süreç içi basit hatalı-deneme sınırlayıcı (şifre değiştirme ucu): anahtar başına 5 hatada 15 dk kilit.

    Durum yalnız bu süreçtedir; çok işçili dağıtımda her işçi kendi sayacını tutar (etkin sınır işçi sayısıyla
    çarpılır). Paylaşımlı sınır gerekirse Redis/veritabanı kullanılmalı. Bellek MAX_TRACKED kayıtla sınırlıdır."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.state: dict[tuple[str, str], tuple[int, float]] = {}  # anahtar -> (hata sayısı, son hata zamanı)

    def _prune(self, now: float) -> None:
        for key in [key for key, (_, last) in self.state.items() if now - last >= LOCK_SECONDS]:
            del self.state[key]
        while len(self.state) >= MAX_TRACKED:  # üst sınır: en eski kayıt atılır
            del self.state[next(iter(self.state))]

    def check(self, key: tuple[str, str]) -> None:
        entry = self.state.get(key)
        if entry is None:
            return
        count, last = entry
        if self.clock() - last >= LOCK_SECONDS:
            del self.state[key]
        elif count >= MAX_FAILURES:
            raise HTTPException(429, "Çok fazla deneme; daha sonra tekrar deneyin",
                                headers={"Retry-After": str(max(1, int(LOCK_SECONDS - (self.clock() - last))))})

    def fail(self, key: tuple[str, str]) -> None:
        now = self.clock()
        if key not in self.state:
            self._prune(now)
        count = self.state.get(key, (0, now))[0]
        self.state[key] = (count + 1, now)
        self.state[key] = self.state.pop(key)  # sona taşı: ekleme sırası = son hata sırası

    def success(self, key: tuple[str, str]) -> None:
        self.state.pop(key, None)


def create_app(database_url: str, session_key: str, secure_cookie: bool = True,
               clock: Callable[[], float] = time.monotonic) -> FastAPI:
    if len(session_key) < 32:
        raise ValueError("SESSION_KEY en az 32 karakter olmalı")
    engine = create_engine(database_url, pool_pre_ping=True)
    signer = URLSafeTimedSerializer(session_key, salt="aisirket-session")
    dummy_hash = hash_password(session_key)
    web = Path(__file__).resolve().parents[1] / "web"
    app = FastAPI(title="AI Company OS")
    limiter = AttemptLimiter(clock)  # create_app başına yalıtılmış

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Girdi (parola olabilir) ve ctx yanıtta yansıtılmaz; yalnız konum, ileti ve tür döner.
        return JSONResponse(status_code=422, content={"detail": [
            {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]} for error in exc.errors()]})
    app.mount("/assets", StaticFiles(directory=web), name="assets")

    @app.middleware("http")
    async def response_headers(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if request.url.path not in {"/docs", "/redoc", "/docs/oauth2-redirect"}:
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'",
            )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "private, no-store")
        return response

    def get_db() -> Iterator[Session]:
        with Session(engine) as db:
            yield db

    Db = Annotated[Session, Depends(get_db)]

    def current_user(request: Request, db: Db) -> User:
        try:
            token = signer.loads(request.cookies.get("company_session", ""), max_age=28800)
        except BadSignature:
            raise HTTPException(401, "Oturum gerekli") from None
        if not (isinstance(token, list) and len(token) == 2 and isinstance(token[0], int)):
            raise HTTPException(401, "Oturum gerekli")
        user = db.get(User, token[0])
        # Parola değişince eski parmak izi tutmaz: diğer oturumlar kendiliğinden geçersiz olur.
        if user is None or not hmac.compare_digest(str(token[1]), fingerprint(user)):
            raise HTTPException(401, "Oturum gerekli")
        return user

    def fingerprint(user: User) -> str:
        return hmac.new(session_key.encode(), user.password_hash.encode(), "sha256").hexdigest()[:32]

    def start_session(response: Response, user: User) -> None:
        response.set_cookie(
            "company_session", signer.dumps([user.id, fingerprint(user)]), httponly=True, secure=secure_cookie,
            samesite="strict", max_age=28800,
        )

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(web / "index.html")

    @app.get("/health")
    def health(db: Db) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    @app.post("/api/session", status_code=204)
    def login(credentials: Credentials, response: Response, db: Db) -> None:
        # Kaba kuvvet sınırı burada değil nginx'te (infra/nginx.conf `patron_login`, gerçek IP başına 6/dk, burst 5).
        # Uygulama içi kullanıcı-adı kilidi bilerek yok: proxy arkasında IP görünmediğinden saldırgan
        # "patron" hesabını dışarıdan kilitleyebilirdi.
        user = db.scalar(select(User).where(User.username == credentials.username))
        valid = verify_password(credentials.password, user.password_hash if user else dummy_hash)
        if user is None or not valid:
            raise HTTPException(401, "Kullanıcı adı veya parola hatalı")
        start_session(response, user)

    @app.post("/api/session/password", status_code=204)
    def change_password(payload: PasswordChange, request: Request, response: Response, db: Db,
                        user: Annotated[User, Depends(current_user)]) -> None:
        if len(payload.current_password) > 256 or len(payload.new_password) > 256:
            raise HTTPException(400, "Parola çok uzun")
        if len(payload.new_password) < 16:
            raise HTTPException(400, "Yeni parola en az 16 karakter olmalı")
        key = ("password", str(user.id))  # oturum gerekir: yalnız kendini kilitler; proxy IP'si anlamsız
        limiter.check(key)
        if not verify_password(payload.current_password, user.password_hash):
            limiter.fail(key)
            raise HTTPException(400, "Mevcut parola hatalı")
        limiter.success(key)
        if hmac.compare_digest(payload.new_password.encode(), payload.current_password.encode()):
            raise HTTPException(400, "Yeni parola eskisiyle aynı olamaz")
        user.password_hash = hash_password(payload.new_password)
        db.commit()
        start_session(response, user)  # bu oturum sürer; diğerleri yeni parmak iziyle geçersiz kalır

    @app.delete("/api/session", status_code=204)
    def logout(response: Response) -> None:
        response.delete_cookie("company_session", secure=secure_cookie, httponly=True, samesite="strict")

    @app.get("/api/organization")
    def organization(db: Db, user: Annotated[User, Depends(current_user)]) -> dict[str, object]:
        company = db.get_one(Company, user.company_id)
        departments = list(db.scalars(select(Department).where(Department.company_id == company.id)))
        employees = list(db.scalars(
            select(Employee).where(Employee.company_id == company.id).order_by(Employee.number)
        ))
        permissions: dict[int, list[str]] = {}
        for employee_id, permission in db.execute(
            select(EmployeePermission.employee_id, EmployeePermission.permission)
            .join(Employee).where(Employee.company_id == company.id)
        ):
            permissions.setdefault(employee_id, []).append(permission)
        return {
            "name": company.name,
            "departments": [{"id": row.id, "name": row.name} for row in departments],
            "employees": [
                {
                    "id": row.id, "name": row.name, "number": row.number, "role": row.role,
                    "department_id": row.department_id, "manager_id": row.manager_id,
                    "active": row.active, "permissions": permissions.get(row.id, []),
                }
                for row in employees
            ],
        }

    Patron = Annotated[User, Depends(current_user)]
    register_workforce(app, get_db, current_user)
    register_site(app, get_db, current_user)
    register_studio(app, get_db, current_user)
    register_approvals(app, get_db, current_user)
    register_outreach(app, get_db, current_user)
    register_partnership(app, get_db, current_user)
    register_revenue(app, get_db, current_user)
    register_pipeline(app, get_db, current_user)
    register_instagram(app, get_db, current_user)
    register_whatsapp(app, get_db, current_user)
    register_social(app, get_db, current_user)

    @app.post("/api/goals", status_code=201)
    def submit_goal(payload: Instruction, db: Db, user: Patron) -> dict[str, int]:
        with db.begin_nested():
            goal = create_goal(db, user.company_id, payload.instruction)
        db.commit()
        return {"id": goal.id}

    @app.get("/api/goals")
    def goals(db: Db, user: Patron) -> list[dict[str, object]]:
        hidden = select(Meeting.queue_goal_id).where(Meeting.goal_id.is_(None))  # toplantıya özel kuyruk hedefleri
        records = db.scalars(select(Goal).where(Goal.company_id == user.company_id, Goal.id.not_in(hidden))
                             .order_by(Goal.id.desc()))
        return [
            {"id": goal.id, "instruction": goal.instruction, "tasks": [
                {"kind": task.kind, "status": task.status, "result": task.result, "evren_status": provider_status}
                for task, provider_status in db.execute(
                    select(Task, ProviderUsage.status).outerjoin(ProviderUsage, ProviderUsage.task_id == Task.id)
                    .where(Task.goal_id == goal.id).order_by(Task.id)
                )
            ]}
            for goal in records
        ]

    @app.get("/api/goals/{goal_id}/assignments")
    def goal_assignments(goal_id: int, db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.execute(select(DepartmentAssignment, Department.name).join(
            Task, Task.id == DepartmentAssignment.task_id
        ).join(Goal).join(Department, Department.id == DepartmentAssignment.department_id).where(
            Goal.id == goal_id, Goal.company_id == user.company_id
        ).order_by(DepartmentAssignment.step))
        return [
            {"id": row.id, "department": name, "instruction": row.instruction,
             "status": row.status, "output": row.output, "execution_task_id": row.execution_task_id} for row, name in rows
        ]

    @app.put("/api/assignments/{assignment_id}/result")
    def assignment_result(
        assignment_id: int, payload: AssignmentResult, db: Db, user: Patron
    ) -> dict[str, str]:
        row = db.scalar(select(DepartmentAssignment).join(Task, Task.id == DepartmentAssignment.task_id).join(Goal).where(
            DepartmentAssignment.id == assignment_id, Goal.company_id == user.company_id
        ).with_for_update(of=DepartmentAssignment))
        if row is None:
            raise HTTPException(404, "Departman görevi bulunamadı")
        if row.status != "assigned" or row.execution_task_id is not None:
            raise HTTPException(409, "Departman görevi sonuç kabul etmiyor")
        row.status = payload.status
        row.output = payload.output
        db.commit()
        return {"status": payload.status}

    @app.post("/api/assignments/{assignment_id}/run", status_code=202)
    def run_assignment(assignment_id: int, db: Db, user: Patron) -> dict[str, int]:
        lock_operations(db)
        row = db.scalar(select(DepartmentAssignment).join(
            Task, Task.id == DepartmentAssignment.task_id
        ).join(Goal).where(
            DepartmentAssignment.id == assignment_id, Goal.company_id == user.company_id
        ).with_for_update(of=DepartmentAssignment))
        if row is None:
            raise HTTPException(404, "Departman görevi bulunamadı")
        operation = db.get(Operations, user.company_id)
        if row.status != "assigned" or (operation is not None and operation.stopped):
            raise HTTPException(409, "Departman görevi sıraya alınamıyor")
        if row.execution_task_id is None:
            parent = db.get_one(Task, row.task_id)
            job = Task(goal_id=parent.goal_id, kind="department_execute", depends_on=parent.id)
            db.add(job)
            db.flush()
            row.execution_task_id = job.id
        result = {"task_id": row.execution_task_id}
        db.commit()
        return result

    @app.get("/api/token-budgets")
    def token_budgets(db: Db, user: Patron) -> dict[str, object]:
        departments = db.scalars(select(Department).where(Department.company_id == user.company_id))
        return {
            "company": daily_usage(db, user.company_id),
            "departments": [{"id": row.id, "name": row.name, **daily_usage(db, user.company_id, row.id)}
                            for row in departments],
        }

    @app.put("/api/token-budgets/{scope}")
    def set_token_budget(scope: int, payload: TokenBudgetInput, db: Db, user: Patron) -> dict[str, int]:
        lock_operations(db)
        if scope != 0:
            department = db.get(Department, scope)
            if department is None or department.company_id != user.company_id:
                raise HTTPException(404, "Departman bulunamadı")
        db.merge(DailyTokenBudget(company_id=user.company_id, scope=scope, limit_tokens=payload.limit_tokens))
        db.commit()
        return {"limit_tokens": payload.limit_tokens}

    @app.get("/api/goals/{goal_id}/provider-usage")
    def goal_provider_usage(goal_id: int, db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.scalars(select(ProviderUsage).join(Task).join(Goal).where(
            Goal.id == goal_id, Goal.company_id == user.company_id
        ))
        return [
            {"provider": (row.provider or "evren").upper(), "model": row.model, "status": row.status, "prompt_tokens": row.prompt_tokens,
             "completion_tokens": row.completion_tokens, "total_tokens": row.total_tokens,
             "http_status": row.http_status, "request_id": row.request_id,
             "error_code": row.error_code, "error_message": row.error_message}
            for row in rows
        ]

    @app.delete("/api/goals/{goal_id}/tasks", status_code=204)
    def cancel(goal_id: int, db: Db, user: Patron) -> None:
        goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.company_id == user.company_id))
        if goal is None:
            raise HTTPException(404, "Hedef bulunamadı")
        lock_operations(db)
        cancel_goal(db, goal.id)
        db.commit()

    @app.get("/api/businesses")
    def businesses(db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.scalars(select(Business).where(Business.company_id == user.company_id)
                          .order_by(Business.id.desc()).limit(200))
        return [
            {**row.data, "id": row.id, "source": row.source,
             "collected_at": row.collected_at.isoformat()}
            for row in rows
        ]

    @app.post("/api/businesses")
    def import_listing(listing: Listing, db: Db, user: Patron) -> dict[str, int]:
        result = save_listings(db, user.company_id, "manual", [listing])
        db.commit()
        return result

    @app.post("/api/businesses/csv")
    def import_csv(payload: CsvInput, db: Db, user: Patron) -> dict[str, int]:
        try:
            listings = parse_csv(payload.content)
        except (ValueError, csv.Error):
            raise HTTPException(422, "CSV verisi geçersiz") from None
        result = save_listings(db, user.company_id, "csv", listings)
        db.commit()
        return result

    @app.post("/api/businesses/mock")
    def discover_mock(payload: DiscoveryQuery, db: Db, user: Patron) -> dict[str, int]:
        result = save_listings(db, user.company_id, "mock", [mock_listing(payload.city, payload.category)])
        db.commit()
        return result

    @app.post("/api/businesses/serpapi")
    def discover_serpapi(payload: DiscoveryQuery, db: Db, user: Patron) -> dict[str, int]:
        return import_serp_results(payload, db, user.company_id, 50)

    def import_serp_results(payload: DiscoveryQuery, db: Session, company_id: int, limit: int) -> dict[str, int]:
        serp_cfg = tools.config("serpapi")
        api_key = serp_cfg.key
        if not serp_cfg.enabled or not api_key:
            raise HTTPException(503, "SerpAPI kapalı")
        if serp_cfg.limit > 0:
            # SERPAPI_DAILY_LIMIT yapılandırılmışsa eski yol da aynı (dağıtım genelindeki) günlük kotayı kullanır.
            lock_operations(db)
            if not tools.reserve_quota(db, "serpapi"):
                db.rollback()
                raise HTTPException(429, "SerpAPI günlük kotası doldu")
            db.commit()
        try:
            with httpx.Client(timeout=8) as client:
                listings = search_serpapi(client, api_key, payload.city, payload.category)
        except (httpx.HTTPError, ValueError):
            raise HTTPException(502, "SerpAPI isteği başarısız") from None
        result = save_listings(db, company_id, "serpapi", listings[:limit])
        db.commit()
        return result

    @app.post("/api/businesses/{business_id}/html")
    def analyze_html(business_id: int, payload: HtmlInput, db: Db, user: Patron) -> dict[str, object]:
        row = db.scalar(select(Business).where(Business.id == business_id,
                        Business.company_id == user.company_id).with_for_update())
        if row is None:
            raise HTTPException(404, "İşletme bulunamadı")
        items = inspect_html(payload.html)
        for item in items:
            item.update(source_url=row.data.get("website"), observed_at=datetime.now(UTC).isoformat())
        base = Listing.model_validate(row.data)
        evidence, score = findings(base)
        evidence = [{**item, "source_url": base.source_url and str(base.source_url),
                     "observed_at": row.collected_at.isoformat()} for item in evidence]
        result = {"findings": evidence + items, "score": min(100, score + sum(int(str(e["points"])) for e in items))}
        row.data = {**row.data, **result}
        db.commit()
        return result

    @app.get("/api/leads")
    def crm_leads(db: Db, user: Patron) -> list[dict[str, object]]:
        records = db.execute(
            select(Lead, Business).join(Business, Business.id == Lead.business_id)
            .where(Business.company_id == user.company_id).order_by(Lead.id.desc()).limit(200)
        )
        return [
            {"id": lead.id, "business_id": business.id, "business_name": business.data["name"],
             "status": lead.status} for lead, business in records
        ]

    @app.post("/api/leads/{business_id}")
    def add_lead(business_id: int, db: Db, user: Patron) -> dict[str, int]:
        business = db.scalar(select(Business).where(Business.id == business_id,
                             Business.company_id == user.company_id).with_for_update())
        if business is None:
            raise HTTPException(404, "İşletme bulunamadı")
        lead = db.scalar(select(Lead).where(Lead.business_id == business.id))
        if lead is None:
            lead = Lead(business_id=business.id)
            db.add(lead)
            db.flush()
        lead_id = lead.id
        db.commit()
        return {"id": lead_id}

    def lock_lead(db: Session, company_id: int, lead_id: int) -> Lead:
        lead = db.scalar(select(Lead).join(Business, Business.id == Lead.business_id)
                         .where(Lead.id == lead_id, Business.company_id == company_id)
                         .with_for_update(of=Lead))
        if lead is None:
            raise HTTPException(404, "Müşteri adayı bulunamadı")
        return lead

    @app.get("/api/services")
    def services(user: Patron) -> list[dict[str, object]]:
        return catalog()

    @app.get("/api/leads/{lead_id}/proposals")
    def proposals(lead_id: int, db: Db, user: Patron) -> list[dict[str, object]]:
        lead = db.scalar(select(Lead).join(Business, Business.id == Lead.business_id)
                         .where(Lead.id == lead_id, Business.company_id == user.company_id))
        if lead is None:
            raise HTTPException(404, "Müşteri adayı bulunamadı")
        return [
            {"id": row.id, "scope": row.scope, "price_kurus": row.price_kurus, "status": row.status}
            for row in db.scalars(select(Proposal).where(Proposal.lead_id == lead.id)
                                  .order_by(Proposal.id.desc()).limit(50))
        ]

    @app.post("/api/leads/{lead_id}/proposals/from-plan", status_code=201)
    def proposal_from_plan(
        lead_id: int, payload: ProposalFromPlanInput, db: Db, user: Patron,
    ) -> dict[str, object]:
        """Onaylanmış paketlerden tek sayfalık teklif + kapora tutarı üretir."""
        lead = lock_lead(db, user.company_id, lead_id)
        business = db.get_one(Business, lead.business_id)
        company_name = payload.company_name or str(business.data.get("name") or "İşletmeniz")
        try:
            doc = proposal_template.build_proposal(
                payload.plan, company_name, payload.scope or "", payload.audit_paid,
            )
        except ValueError as error:
            raise HTTPException(400, str(error)) from None
        saved = save_proposal(
            lead, ProposalInput(
                scope=str(doc["scope"]), price_kurus=int(doc["setup_kurus"]),
                monthly_kurus=int(doc["monthly_kurus"]),
            ), db,
        )
        return {
            **saved,
            "document": doc["document"],
            "deposit_kurus": doc["deposit_kurus"],
            "monthly_kurus": doc["monthly_kurus"],
        }

    @app.post("/api/leads/{lead_id}/suggested-proposal", status_code=201)
    def suggest_proposal(lead_id: int, db: Db, user: Patron) -> dict[str, object]:
        lead = lock_lead(db, user.company_id, lead_id)
        business = db.get_one(Business, lead.business_id)
        scope, price = suggestion(business.data, business.source)
        return save_proposal(lead, ProposalInput(scope=scope, price_kurus=price), db)

    @app.post("/api/leads/{lead_id}/proposals", status_code=201)
    def draft_proposal(lead_id: int, payload: ProposalInput, db: Db, user: Patron) -> dict[str, object]:
        return save_proposal(lock_lead(db, user.company_id, lead_id), payload, db)

    def save_proposal(lead: Lead, payload: ProposalInput, db: Session) -> dict[str, object]:
        if lead.status in {"opted_out", "awaiting_approval"}:
            raise HTTPException(409, "Bu aday için yeni taslak oluşturulamaz")
        proposal = Proposal(
            lead_id=lead.id, scope=payload.scope, price_kurus=payload.price_kurus,
            monthly_kurus=payload.monthly_kurus,
        )
        db.add(proposal)
        lead.status = "awaiting_approval"
        db.flush()
        result = {"id": proposal.id, "status": proposal.status}
        db.commit()
        return result

    @app.post("/api/leads/{lead_id}/opt-out", status_code=204)
    def opt_out(lead_id: int, db: Db, user: Patron) -> None:
        lead = lock_lead(db, user.company_id, lead_id)
        lead.status = "opted_out"
        for proposal in db.scalars(select(Proposal).where(
            Proposal.lead_id == lead_id, Proposal.status == "awaiting_approval"
        )):
            proposal.status = "rejected"
        for outreach in db.scalars(select(OutreachDraft).where(
            OutreachDraft.lead_id == lead_id, OutreachDraft.status.in_(("draft", "awaiting_approval", "approved"))
        )):
            outreach.status = "rejected"  # Faz 11: çıkış talebi bekleyen/onaylı iletişim taslaklarını da kapatır
        db.commit()

    @app.post("/api/leads/{lead_id}/proposals/{proposal_id}/decision")
    def decide_proposal(
        lead_id: int, proposal_id: int, payload: ProposalDecision, db: Db, user: Patron
    ) -> dict[str, str]:
        lead = lock_lead(db, user.company_id, lead_id)
        proposal = db.scalar(select(Proposal).where(Proposal.id == proposal_id, Proposal.lead_id == lead.id))
        if proposal is None:
            raise HTTPException(404, "Teklif bulunamadı")
        if lead.status != "awaiting_approval" or proposal.status != "awaiting_approval":
            raise HTTPException(409, "Teklif karar beklemiyor")
        proposal.status = payload.status
        lead.status = "qualified" if payload.status == "approved" else "discovered"
        db.commit()
        return {"status": payload.status}

    def business_demo(db: Session, company_id: int, business_id: int, template: DemoTemplate) -> str:
        business = db.scalar(select(Business).where(Business.id == business_id,
                             Business.company_id == company_id))
        if business is None:
            raise HTTPException(404, "İşletme bulunamadı")
        return render_demo(str(business.data["name"]), str(business.data["city"]), template)

    @app.get("/api/businesses/{business_id}/demo", response_class=HTMLResponse)
    def preview_demo(business_id: int, template: DemoTemplate, db: Db, user: Patron) -> HTMLResponse:
        return HTMLResponse(business_demo(db, user.company_id, business_id, template), headers={
            "Content-Security-Policy": demo_csp(),
            "Cache-Control": "private, no-store",
        })

    @app.get("/api/businesses/{business_id}/demo.zip")
    def export_demo(business_id: int, template: DemoTemplate, db: Db, user: Patron) -> Response:
        content = zip_demo(business_demo(db, user.company_id, business_id, template))
        return Response(content, media_type="application/zip", headers={
            "Content-Disposition": f'attachment; filename="demo-{business_id}-{template}.zip"',
            "Cache-Control": "private, no-store",
        })

    @app.get("/api/opportunities")
    def opportunities(db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.scalars(select(Opportunity).where(Opportunity.company_id == user.company_id)
                          .order_by(Opportunity.id.desc()).limit(100))
        return [{"id": row.id, "title": row.title, "source_url": row.source_url, "skills": row.skills}
                for row in rows]

    @app.post("/api/opportunities", status_code=201)
    def save_opportunity(payload: OpportunityInput, db: Db, user: Patron) -> dict[str, int]:
        try:
            skills = list(clean_skills(payload.skills).values())
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        url = str(payload.source_url)
        if len(url) > 2048 or payload.source_url.username is not None:
            raise HTTPException(422, "Geçerli ilan bağlantısı gerekli")
        db.execute(text("SELECT pg_advisory_xact_lock(731524, :company_id)"), {"company_id": user.company_id})
        row = db.scalar(select(Opportunity).where(Opportunity.company_id == user.company_id,
                        Opportunity.source_url == url))
        if row is None:
            row = Opportunity(company_id=user.company_id, title=payload.title, source_url=url, skills=skills)
            db.add(row)
            db.flush()
        result = {"id": row.id}
        db.commit()
        return result

    @app.post("/api/opportunities/{opportunity_id}/match")
    def match_opportunity(opportunity_id: int, payload: CandidateInput, db: Db, user: Patron) -> dict[str, object]:
        row = db.scalar(select(Opportunity).where(Opportunity.id == opportunity_id,
                        Opportunity.company_id == user.company_id))
        if row is None:
            raise HTTPException(404, "İş fırsatı bulunamadı")
        try:
            result = match_skills(row.skills, payload.skills)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        return {
            **result,
            "source_url": row.source_url,
            "draft": "Merhaba, ilanınızla ilgileniyorum. Eşleşen becerilerim: "
                     + (", ".join(result["matched"]) if result["matched"]
                        else "Bu ilanda belirtilen beceriler için doğrulanmış eşleşme bulunamadı.")
                     + " Taslağı göndermeden önce deneyim ve portföy bilgilerimi gözden geçireceğim.",
        }

    @app.get("/api/finance")
    def finance_report(db: Db, user: Patron) -> dict[str, int]:
        lock_budget(db, user.company_id)
        return report(db, user.company_id)

    @app.put("/api/finance/budget")
    def set_budget(payload: BudgetInput, db: Db, user: Patron) -> dict[str, int]:
        lock_budget(db, user.company_id)
        current = totals(db, user.company_id)
        if payload.limit_kurus < current["spent_kurus"] + current["reserved_kurus"]:
            raise HTTPException(409, "Bütçe mevcut harcama ve rezervasyonları karşılamıyor")
        db.merge(Budget(company_id=user.company_id, limit_kurus=payload.limit_kurus))
        db.commit()
        return {"limit_kurus": payload.limit_kurus}

    @app.post("/api/finance/entries", status_code=201)
    def add_finance_entry(
        payload: AmountInput, kind: Literal["reserved", "payment"], db: Db, user: Patron
    ) -> dict[str, object]:
        lock_budget(db, user.company_id)
        row = db.scalar(select(FinanceEntry).where(FinanceEntry.company_id == user.company_id,
                                                   FinanceEntry.reference == payload.reference))
        if row is None:
            if kind == "reserved" and payload.amount_kurus > totals(db, user.company_id)["available_kurus"]:
                raise HTTPException(409, "Bütçe yetersiz")
            row = FinanceEntry(company_id=user.company_id, reference=payload.reference,
                               amount_kurus=payload.amount_kurus, kind=kind)
            db.add(row)
            db.flush()
        elif row.amount_kurus != payload.amount_kurus or (
            row.kind != kind and not (kind == "reserved" and row.kind in {"expense", "released"})
        ):
            raise HTTPException(409, "İşlem referansı daha önce kullanıldı")
        result = {"id": row.id, "kind": row.kind}
        db.commit()
        return result

    @app.post("/api/proposals/{proposal_id}/deposit", status_code=201)
    def record_deposit(
        proposal_id: int, payload: DepositInput, db: Db, user: Patron,
    ) -> dict[str, object]:
        """Kapora yalnızca doğrulanmış banka referansıyla, teklifin %50'si kadar yazılır."""
        proposal = db.scalar(
            select(Proposal).join(Lead).join(Business).where(
                Proposal.id == proposal_id, Business.company_id == user.company_id,
            )
        )
        if proposal is None:
            raise HTTPException(404, "Teklif bulunamadı")
        lock_budget(db, user.company_id)
        try:
            result = save_deposit(
                db, user.company_id, proposal, payload.reference, payload.amount_kurus,
            )
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        db.commit()
        return result

    @app.post("/api/finance/reservations/{entry_id}/resolve")
    def resolve_reservation(
        entry_id: int, kind: Literal["expense", "released"], db: Db, user: Patron
    ) -> dict[str, str]:
        lock_budget(db, user.company_id)
        row = db.scalar(select(FinanceEntry).where(FinanceEntry.id == entry_id,
                                                   FinanceEntry.company_id == user.company_id))
        if row is None:
            raise HTTPException(404, "Rezervasyon bulunamadı")
        if row.kind not in {"reserved", kind}:
            raise HTTPException(409, "Rezervasyon bu karara açık değil")
        row.kind = kind
        db.commit()
        return {"kind": kind}

    @app.get("/api/leads/{lead_id}/conversation")
    def conversation(lead_id: int, db: Db, user: Patron) -> list[dict[str, object]]:
        lead = lock_lead(db, user.company_id, lead_id)
        return [
            {"id": row.id, "body": row.body, "state": row.state, "channel": "mock"}
            for row in db.scalars(select(ConversationMessage).where(ConversationMessage.lead_id == lead.id)
                                  .order_by(ConversationMessage.id.desc()).limit(100))
        ]

    @app.post("/api/leads/{lead_id}/conversation", status_code=201)
    def record_message(lead_id: int, payload: MessageInput, db: Db, user: Patron) -> dict[str, object]:
        lead = lock_lead(db, user.company_id, lead_id)
        if payload.direction == "outbound" and lead.status == "opted_out":
            raise HTTPException(409, "İletişim kapalı")
        state = "received" if payload.direction == "inbound" else "awaiting_approval"
        message = ConversationMessage(lead_id=lead.id, body=payload.body, state=state)
        db.add(message)
        db.flush()
        result = {"id": message.id, "state": state, "channel": "mock"}
        db.commit()
        return result

    @app.post("/api/leads/{lead_id}/conversation/{message_id}/approve")
    def approve_message(
        lead_id: int, message_id: int, approval: MockApproval, db: Db, user: Patron
    ) -> dict[str, str]:
        lead = lock_lead(db, user.company_id, lead_id)
        if lead.status == "opted_out" or not approval.consent_confirmed:
            raise HTTPException(409, "İletişim izni gerekli")
        message = db.scalar(select(ConversationMessage).where(
            ConversationMessage.id == message_id, ConversationMessage.lead_id == lead.id
        ))
        if message is None:
            raise HTTPException(404, "Mesaj bulunamadı")
        if message.state not in {"awaiting_approval", "mock_sent"}:
            raise HTTPException(409, "Mesaj onaya açık değil")
        message.state = "mock_sent"
        db.commit()
        return {"state": "mock_sent", "channel": "mock"}

    @app.get("/api/operations")
    def operations_status(db: Db, user: Patron) -> dict[str, object]:
        row = db.get(Operations, user.company_id)
        suppressed_by = schedules.enabled_kinds(db, user.company_id)
        return {
            "stopped": row.stopped if row else False,
            "due_at": row.due_at.isoformat() if row and row.due_at else None,
            "interval_seconds": row.interval_seconds if row else None,
            # Faz 8 zamanlamaları etkinken eski tek talimatlı zamanlayıcı hedef oluşturmaz.
            "legacy_configured": bool(row and row.instruction is not None),
            "legacy_suppressed": bool(suppressed_by), "suppressed_by": suppressed_by,
        }

    @app.put("/api/operations/schedule")
    def set_schedule(payload: ScheduleInput, db: Db, user: Patron) -> dict[str, str]:
        lock_operations(db)
        if schedules.enabled_kinds(db, user.company_id):
            raise HTTPException(409, schedules.LEGACY_BLOCKED_MESSAGE)
        row = db.get(Operations, user.company_id)
        if row is None:
            row = Operations(company_id=user.company_id, stopped=False)
            db.add(row)
        row.instruction = payload.instruction
        row.interval_seconds = payload.interval_seconds
        due = datetime.now(UTC) + timedelta(seconds=payload.interval_seconds)
        row.due_at = due
        db.commit()
        return {"due_at": due.isoformat()}

    @app.delete("/api/operations/schedule", status_code=204)
    def clear_schedule(db: Db, user: Patron) -> None:
        lock_operations(db)
        row = db.get(Operations, user.company_id)
        if row is not None:
            row.instruction = None
            row.interval_seconds = None
            row.due_at = None
        db.commit()

    @app.put("/api/operations/stop")
    def set_stop(payload: StopInput, db: Db, user: Patron) -> dict[str, bool]:
        lock_operations(db)
        row = db.get(Operations, user.company_id)
        if row is None:
            row = Operations(company_id=user.company_id, stopped=payload.stopped)
            db.add(row)
        row.stopped = payload.stopped
        if payload.stopped:
            stop_running(db, user.company_id)
        db.commit()
        return {"stopped": payload.stopped}

    @app.post("/api/pilot/discover")
    def discover_pilot(payload: PilotDiscoveryQuery, db: Db, user: Patron) -> dict[str, int]:
        if not payload.source_permitted:
            raise HTTPException(422, "Veri kaynağının kullanım izni doğrulanmalı")
        return import_serp_results(payload, db, user.company_id, 10)

    @app.post("/api/pilot/import-csv")
    def import_pilot_csv(payload: PilotCsvInput, db: Db, user: Patron) -> dict[str, int]:
        if not payload.source_permitted:
            raise HTTPException(422, "Veri kaynağının kullanım izni doğrulanmalı")
        try:
            listings = parse_csv(payload.content)
        except (ValueError, csv.Error):
            raise HTTPException(422, "CSV verisi geçersiz") from None
        if not 1 <= len(listings) <= 10 or any(
            row.source_url is None or row.source_url.username is not None for row in listings
        ):
            raise HTTPException(422, "Her satır kaynak bağlantısı içermeli, parti boyutu 1–10 olmalı")
        result = save_listings(db, user.company_id, "csv", listings)
        db.commit()
        return result

    @app.get("/api/pilot/report")
    def pilot_report(db: Db, user: Patron) -> dict[str, dict[str, int]]:
        return pilot_snapshot(db, user.company_id)

    @app.put("/api/businesses/{business_id}/pilot-review")
    def review_pilot_business(
        business_id: int, payload: PilotReview, db: Db, user: Patron
    ) -> dict[str, str]:
        row = db.scalar(select(Business).where(Business.id == business_id, Business.company_id == user.company_id)
                        .with_for_update())
        if row is None:
            raise HTTPException(404, "İşletme bulunamadı")
        if row.source == "mock" or not row.data.get("source_url") or str(row.data["name"]).lower().startswith("[yerel test]"):
            raise HTTPException(409, "Gerçek kaynak bağlantısı olan bir işletme gerekli")
        state = "verified" if payload.verified else "unverified"
        row.data = {**row.data, "verification": state,
                    "lawful_processing": "reviewed" if payload.verified else "unreviewed",
                    "pilot_review_note": payload.note, "pilot_reviewed_at": datetime.now(UTC).isoformat()}
        db.commit()
        return {"verification": state}

    return app


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)


class PasswordChange(BaseModel):
    # Uzunluk denetimi uç noktada elle yapılır (parola mesajı sabit kalsın); 422 gövdesinden girdiyi
    # genel RequestValidationError işleyicisi çıkarır.
    current_password: str
    new_password: str


class Instruction(BaseModel):
    instruction: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class TokenBudgetInput(BaseModel):
    limit_tokens: int = Field(ge=0, le=100_000_000, strict=True)


class AssignmentResult(BaseModel):
    status: Literal["completed", "failed"]
    output: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class PilotReview(BaseModel):
    verified: bool = Field(strict=True)
    note: str = Field(min_length=1, max_length=1000, pattern=r"\S")


class ScheduleInput(BaseModel):
    instruction: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    interval_seconds: int = Field(ge=60, le=2_592_000, strict=True)


class StopInput(BaseModel):
    stopped: bool = Field(strict=True)


class MessageInput(BaseModel):
    direction: Literal["inbound", "outbound"]
    body: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class MockApproval(BaseModel):
    consent_confirmed: bool = Field(strict=True)


class ProposalInput(BaseModel):
    scope: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    price_kurus: int = Field(gt=0, le=2_000_000_000, strict=True)
    monthly_kurus: int = Field(default=0, ge=0, le=100_000_000, strict=True)


class ProposalFromPlanInput(BaseModel):
    plan: Literal["vitrin", "randevu", "otomasyon"]
    company_name: str | None = Field(default=None, max_length=120)
    scope: str | None = Field(default=None, max_length=2000)
    audit_paid: bool = False


class DepositInput(BaseModel):
    reference: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9_.-]+$")
    amount_kurus: int = Field(gt=0, le=2_000_000_000, strict=True)


class ProposalDecision(BaseModel):
    status: Literal["approved", "rejected"]


class HtmlInput(BaseModel):
    html: str = Field(min_length=1, max_length=250_000, pattern=r"\S")


class CsvInput(BaseModel):
    content: str = Field(min_length=1, max_length=250_000)


class PilotCsvInput(CsvInput):
    source_permitted: bool = Field(strict=True)


class DiscoveryQuery(BaseModel):
    city: str = Field(min_length=1, max_length=120, pattern=r"\S")
    category: str = Field(min_length=1, max_length=120, pattern=r"\S")


class PilotDiscoveryQuery(DiscoveryQuery):
    source_permitted: bool = Field(strict=True)


def app_from_env() -> FastAPI:
    return create_app(
        os.environ["DATABASE_URL"], os.environ["SESSION_KEY"],
        secure_cookie=os.environ.get("LOCAL_HTTP") != "1",
    )
