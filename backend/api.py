import os
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from backend.models import Company, Department, Employee, EmployeePermission, Goal, Task, User
from backend.security import hash_password, verify_password
from backend.workflow import cancel_goal, create_goal


def create_app(database_url: str, session_key: str, secure_cookie: bool = True) -> FastAPI:
    if len(session_key) < 32:
        raise ValueError("SESSION_KEY en az 32 karakter olmalı")
    engine = create_engine(database_url, pool_pre_ping=True)
    signer = URLSafeTimedSerializer(session_key, salt="aisirket-session")
    dummy_hash = hash_password(session_key)
    web = Path(__file__).resolve().parents[1] / "web"
    app = FastAPI(title="AI Company OS")
    app.mount("/assets", StaticFiles(directory=web), name="assets")

    def get_db() -> Iterator[Session]:
        with Session(engine) as db:
            yield db

    Db = Annotated[Session, Depends(get_db)]

    def current_user(request: Request, db: Db) -> User:
        try:
            user_id = signer.loads(request.cookies.get("company_session", ""), max_age=28800)
        except BadSignature:
            raise HTTPException(401, "Oturum gerekli") from None
        user = db.get(User, user_id)
        if user is None:
            raise HTTPException(401, "Oturum gerekli")
        return user

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(web / "index.html")

    @app.get("/health")
    def health(db: Db) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    @app.post("/api/session", status_code=204)
    def login(credentials: Credentials, response: Response, db: Db) -> None:
        user = db.scalar(select(User).where(User.username == credentials.username))
        valid = verify_password(credentials.password, user.password_hash if user else dummy_hash)
        if user is None or not valid:
            raise HTTPException(401, "Kullanıcı adı veya parola hatalı")
        response.set_cookie(
            "company_session", signer.dumps(user.id), httponly=True, secure=secure_cookie,
            samesite="strict", max_age=28800,
        )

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

    @app.post("/api/goals", status_code=201)
    def submit_goal(payload: Instruction, db: Db, user: Patron) -> dict[str, int]:
        with db.begin_nested():
            goal = create_goal(db, user.company_id, payload.instruction)
        db.commit()
        return {"id": goal.id}

    @app.get("/api/goals")
    def goals(db: Db, user: Patron) -> list[dict[str, object]]:
        records = db.scalars(select(Goal).where(Goal.company_id == user.company_id).order_by(Goal.id.desc()))
        return [
            {"id": goal.id, "instruction": goal.instruction, "tasks": [
                {"kind": task.kind, "status": task.status, "result": task.result}
                for task in db.scalars(select(Task).where(Task.goal_id == goal.id).order_by(Task.id))
            ]}
            for goal in records
        ]

    @app.delete("/api/goals/{goal_id}/tasks", status_code=204)
    def cancel(goal_id: int, db: Db, user: Patron) -> None:
        goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.company_id == user.company_id))
        if goal is None:
            raise HTTPException(404, "Hedef bulunamadı")
        cancel_goal(db, goal.id)
        db.commit()

    return app


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)


class Instruction(BaseModel):
    instruction: str = Field(min_length=1, max_length=2000, pattern=r"\S")


def app_from_env() -> FastAPI:
    return create_app(
        os.environ["DATABASE_URL"], os.environ["SESSION_KEY"],
        secure_cookie=os.environ.get("LOCAL_HTTP") != "1",
    )
