"""Planlı 7/24 şirket operasyonları (Faz 8).

Zamanlamalar varsayılan olarak KAPALIDIR; yalnız patron açar. Her zamanlama dönem başına en çok bir kez
çalışır: `schedule_runs(schedule_id, period_key)` benzersizliği iki worker yarışsa bile çift çalışmayı
engeller. Kaçırılan dönemler geriye dönük doldurulmaz. Oluşturulan hedef ve toplantılar normal hedef/toplantıdır:
acil durdurmaya, bütçelere ve patron onayına tabidir; dışarıya hiçbir şey gönderilmez.
"""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from backend import finance, meetings, sales_rules, workforce
from backend.agents import ensure_profiles, require_human
from backend.models import (
    AgentMessage, AgentRun, Department, Employee, GoalRun, Meeting, MeetingDecision, Operations, Schedule,
    ProviderUsage, ScheduleRun, WorkItem,
)
from backend.token_budget import daily_usage
from backend.workflow import lock_operations

WEEKLY = frozenset({"weekly_finance_review", "weekly_strategy_meeting"})
RESEARCH = frozenset({"daily_lead_research", "daily_opportunity_research", "weekly_finance_review"})
ACTIVE_GOAL = ("running", "needs_staffing", "planning", "synthesizing")
DEFAULT_TIMEZONE = "Europe/Istanbul"
TZDATA_MISSING_MESSAGE = ("Saat dilimi verisi (tzdata) bulunamadı; planlı işler hesaplanamıyor. Sunucuda "
                          "`python -c \"import zoneinfo; zoneinfo.ZoneInfo('Europe/Istanbul')\"` çalışmalı; "
                          "gerekirse `tzdata` paketi kurulmalı.")


class TimezoneDataError(ValueError):
    """IANA saat dilimi veritabanı yok: 500 yerine okunabilir bir hata olarak yüzeye çıkar."""


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, OSError, ValueError):
        raise TimezoneDataError(TZDATA_MISSING_MESSAGE) from None


def check_timezone_data() -> str | None:
    """Açılışta çağrılır: saat dilimi verisi yoksa sabit hata iletisini, varsa None döner."""
    try:
        zone(DEFAULT_TIMEZONE)
    except TimezoneDataError as error:
        return str(error)
    return None
# kind -> (saat, dakika, hafta günü)
DEFAULTS: dict[str, tuple[int, int, int | None]] = {
    "morning_report": (8, 30, None), "daily_lead_research": (9, 30, None),
    "daily_opportunity_research": (10, 0, None), "eod_department_reports": (18, 0, None),
    "weekly_finance_review": (9, 0, 0), "weekly_strategy_meeting": (10, 0, 0),
}
LABELS = {
    "morning_report": "Sabah raporu", "daily_lead_research": "Günlük müşteri adayı araştırması",
    "daily_opportunity_research": "Günlük fırsat araştırması", "eod_department_reports": "Gün sonu departman raporları",
    "weekly_finance_review": "Haftalık finans değerlendirmesi", "weekly_strategy_meeting": "Haftalık strateji toplantısı",
}
NO_LIVE_DATA = (
    "Gerçek işletme, kişi, ilan veya rakam UYDURMA; yalnız araç sonuçlarındaki kayıtlara dayan. Bağlı olmayan veya kotası "
    "dolan bir kaynak için çıktıyı MOCK/plan olarak etiketle. Dış iletişimi yalnız crm.draft_outreach taslağıyla hazırla; "
    "gönderimi sistemin Atlas kural kapısı ve göndericisi yapar. Taslaklarda parasal vaat, indirim veya sonuç taahhüdü yazma."
)
INSTRUCTIONS = {
    "daily_lead_research": "Günlük potansiyel müşteri araştırması yap. Hizmetlerimiz: randevu otomasyonu, hasta/müşteri "
                           "takibi, WhatsApp randevu asistanı ve web sitesi. Adımlar: (1) discovery.save_results ile (SerpAPI) "
                           "bugünün odağındaki işletmeleri bul ve kaydet; (2) web sitesi olanlar için web.audit_site ve "
                           "web.fetch (Firecrawl) ile iletişim e-postasını doğrula; yalnız işletmenin kendi alan adındaki "
                           "veya iletişim sayfasında açıkça yazan adresi kullan; (3) adresi bulunanlar için crm.draft_outreach "
                           "ile kısa, kişiselleştirilmiş taslak hazırla. " + NO_LIVE_DATA,
    "daily_opportunity_research": "Günlük iş ve freelance fırsat araştırma planı hazırla: taranacak kaynak türleri, "
                                  "uygunluk ölçütleri ve takip adımları. " + NO_LIVE_DATA,
    "weekly_finance_review": "Finans departmanı için haftalık finans değerlendirmesi hazırla: gelir/gider/rezerv "
                             "durumu, bütçe uyumu ve riskler. Yalnız aşağıdaki 'Kayıtlı veriler' bloğundaki sistem "
                             "rakamlarına dayan; başka rakam uydurma. Ödeme, tahsilat veya harcama yapma.",
}


# --- zaman hesabı ------------------------------------------------------------------------------

def _at(day: date, hour: int, minute: int, tz: ZoneInfo) -> datetime:
    """Yerel duvar saatini UTC anına çevirir; yaz saati boşluğunda ileri, belirsizlikte ilk anı alır."""
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz).astimezone(UTC)


def _fits(schedule: Schedule, day: date) -> bool:
    return schedule.weekday is None or day.weekday() == schedule.weekday


def next_run_after(schedule: Schedule, now: datetime) -> datetime:
    tz = zone(schedule.timezone)
    today = now.astimezone(tz).date()
    for offset in range(0, 16):
        day = today + timedelta(days=offset)
        if _fits(schedule, day):
            candidate = _at(day, schedule.hour, schedule.minute, tz)
            if candidate > now:
                return candidate
    raise ValueError("Sonraki çalışma zamanı hesaplanamadı")


def latest_due(schedule: Schedule, now: datetime) -> datetime:
    """`now` veya öncesindeki en son planlı an (yalnız en güncel dönem çalışır)."""
    tz = zone(schedule.timezone)
    today = now.astimezone(tz).date()
    for offset in range(0, 16):
        day = today - timedelta(days=offset)
        if _fits(schedule, day):
            candidate = _at(day, schedule.hour, schedule.minute, tz)
            if candidate <= now:
                return candidate
    return now


def period_key(schedule: Schedule, occurrence: datetime) -> str:
    local = occurrence.astimezone(zone(schedule.timezone))
    if schedule.kind in WEEKLY:
        year, week, _ = local.isocalendar()
        return f"{year}-W{week:02d}"
    return local.date().isoformat()


def local_day_window(schedule: Schedule, now: datetime) -> tuple[datetime, datetime]:
    tz = zone(schedule.timezone)
    day = now.astimezone(tz).date()
    return _at(day, 0, 0, tz), _at(day + timedelta(days=1), 0, 0, tz)


# --- kayıt yönetimi ----------------------------------------------------------------------------

def ensure_schedules(db: Session, company_id: int) -> None:
    """Eksik zamanlamaları KAPALI olarak oluşturur; var olanlara dokunmaz (idempotent)."""
    rows = [{"company_id": company_id, "kind": kind, "enabled": False, "hour": hour, "minute": minute,
             "weekday": weekday, "timezone": DEFAULT_TIMEZONE, "max_agent_calls": 8, "token_budget": 120000}
            for kind, (hour, minute, weekday) in DEFAULTS.items()]
    db.execute(pg_insert(Schedule).values(rows).on_conflict_do_nothing(index_elements=["company_id", "kind"]))
    db.flush()


def configure(db: Session, actor: str, schedule: Schedule, *, enabled: bool, hour: int, minute: int,
              weekday: int | None, max_agent_calls: int | None, token_budget: int | None,
              now: datetime | None = None) -> None:
    require_human(actor, "schedules:write")
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise ValueError("Saat 0-23, dakika 0-59 olmalı")
    if schedule.kind in WEEKLY:
        if weekday is None or not 0 <= weekday <= 6:
            raise ValueError("Haftalık zamanlamalar için hafta günü (0=Pazartesi ... 6=Pazar) zorunludur")
    elif weekday is not None:
        raise ValueError("Günlük zamanlamalarda hafta günü verilemez")
    if max_agent_calls is not None and not 1 <= max_agent_calls <= 30:
        raise ValueError("max_agent_calls 1-30 olmalı")
    if token_budget is not None and not 0 <= token_budget <= 200000:
        raise ValueError("token_budget 0-200000 olmalı")
    stamp = now or datetime.now(UTC)
    schedule.hour, schedule.minute, schedule.weekday = hour, minute, weekday
    if max_agent_calls is not None:
        schedule.max_agent_calls = max_agent_calls
    if token_budget is not None:
        schedule.token_budget = token_budget
    schedule.enabled = enabled
    schedule.next_run_at = next_run_after(schedule, stamp) if enabled else None
    schedule.updated_at = stamp


# --- raporlar (yalnız veritabanı; LLM çağrısı yok) -----------------------------------------------

def _tl(kurus: int) -> str:
    return f"{kurus / 100:,.2f} TL"


def finance_block(db: Session, company_id: int) -> str:
    """Sistem kayıtlarındaki finans ve token rakamları; hedefe açık veri bloğu olarak verilir (en çok 900 karakter)."""
    money = finance.report(db, company_id)
    usage = daily_usage(db, company_id)
    return (f"Kayıtlı veriler (sistem kayıtlarından; değiştirme, başka rakam ekleme): limit {_tl(money['limit_kurus'])}, "
            f"harcanan {_tl(money['spent_kurus'])}, rezerve {_tl(money['reserved_kurus'])}, kullanılabilir "
            f"{_tl(money['available_kurus'])}, tahsil edilen {_tl(money['received_kurus'])}, net nakit "
            f"{_tl(money['net_cash_kurus'])}, potansiyel {_tl(money['potential_kurus'])}; bugünkü token kullanımı "
            f"{usage['reported_tokens']} bildirilen + {usage['reserved_tokens']} rezerve / günlük şirket sınırı "
            f"{usage['limit_tokens']}.")[:900]


def morning_report(db: Session, schedule: Schedule, now: datetime) -> str:
    company_id = schedule.company_id
    local = now.astimezone(zone(schedule.timezone))
    by_status = dict(db.execute(select(GoalRun.status, func.count()).where(GoalRun.company_id == company_id)
                                .group_by(GoalRun.status)).tuples().all())
    open_goals = sum(by_status.get(status, 0) for status in ACTIVE_GOAL)
    awaiting = list(db.scalars(select(GoalRun.goal_id).where(
        GoalRun.company_id == company_id, GoalRun.status == "awaiting_approval").order_by(GoalRun.goal_id)))
    items = dict(db.execute(select(WorkItem.status, func.count()).where(WorkItem.company_id == company_id)
                            .group_by(WorkItem.status)).tuples().all())
    pending_decisions = db.scalar(select(func.count()).select_from(MeetingDecision).join(
        Meeting, Meeting.id == MeetingDecision.meeting_id).where(
        Meeting.company_id == company_id, MeetingDecision.status == "open",
        (MeetingDecision.requires_patron.is_(True)) | (MeetingDecision.kind == "approval_required"))) or 0
    usage = daily_usage(db, company_id)
    goal_tokens = db.execute(select(func.coalesce(func.sum(GoalRun.tokens_used), 0),
                                    func.coalesce(func.sum(GoalRun.token_budget), 0)).where(
        GoalRun.company_id == company_id, GoalRun.status.in_(ACTIVE_GOAL))).one()
    money = finance.report(db, company_id)
    stopped = bool(db.scalar(select(Operations.stopped).where(Operations.company_id == company_id)))
    departments = db.execute(select(Department.name, func.count(Employee.id).filter(Employee.active.is_(True)))
                             .outerjoin(Employee, Employee.department_id == Department.id)
                             .where(Department.company_id == company_id).group_by(Department.id, Department.name)
                             .order_by(Department.id)).tuples().all()
    inactive = [name for name, active in departments if not active]
    lines = [
        f"SABAH RAPORU - {local.date().isoformat()} (kaynak: sistem kayıtları; yapay zekâ çağrısı yok)",
        f"Acil durdurma: {'ETKİN - işler durduruldu' if stopped else 'kapalı'}",
        f"Hedefler: {open_goals} açık, {by_status.get('awaiting_approval', 0)} patron onayı bekliyor"
        + (f" (hedef no: {', '.join(map(str, awaiting[:10]))})" if awaiting else ""),
        "İş öğeleri: " + (", ".join(f"{name}={count}" for name, count in sorted(items.items())) or "kayıt yok"),
        f"Patron onayı bekleyen toplantı kararı: {pending_decisions}",
        f"Bugünkü token kullanımı (UTC günü): {usage['reported_tokens']} bildirilen + {usage['reserved_tokens']} "
        f"rezerve / günlük şirket sınırı {usage['limit_tokens']}",
        f"Açık hedeflerin token kullanımı: {int(goal_tokens[0])} / bütçe {int(goal_tokens[1])}",
        f"Finans: limit {_tl(money['limit_kurus'])}, harcanan {_tl(money['spent_kurus'])}, rezerve "
        f"{_tl(money['reserved_kurus'])}, kullanılabilir {_tl(money['available_kurus'])}, tahsil edilen "
        f"{_tl(money['received_kurus'])}, net nakit {_tl(money['net_cash_kurus'])}, potansiyel "
        f"{_tl(money['potential_kurus'])}",
        "Etkin çalışanı olmayan departmanlar: " + (", ".join(inactive) if inactive else "yok"),
    ]
    return "\n".join(lines)[:8000]


def _agent_tokens(db: Session, members: object, start: datetime, end: datetime) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(func.coalesce(AgentRun.total_tokens, AgentRun.reserved_tokens)), 0))
                         .where(AgentRun.employee_id.in_(members), AgentRun.created_at >= start,  # type: ignore[arg-type]
                                AgentRun.created_at < end)) or 0)


def _call_tokens(db: Session, members: object, start: datetime, end: datetime) -> int:
    """AgentRun'sız çağrılar (Atlas planı/özeti, toplantı turları): ProviderUsage.employee_id ile izlenir."""
    return int(db.scalar(select(func.coalesce(func.sum(func.coalesce(
        ProviderUsage.total_tokens, ProviderUsage.reserved_tokens, 0)), 0))
        .where(ProviderUsage.employee_id.in_(members), ProviderUsage.created_at >= start,  # type: ignore[arg-type]
               ProviderUsage.created_at < end)) or 0)


def eod_report(db: Session, schedule: Schedule, now: datetime) -> str:
    company_id = schedule.company_id
    start, end = local_day_window(schedule, now)
    local = now.astimezone(zone(schedule.timezone))
    lines = [f"GÜN SONU DEPARTMAN RAPORLARI - {local.date().isoformat()} (kaynak: sistem kayıtları; "
             "yapay zekâ çağrısı yok)"]
    for department in db.scalars(select(Department).where(Department.company_id == company_id).order_by(Department.id)):
        members = select(Employee.id).where(Employee.department_id == department.id)
        done = db.scalar(select(func.count()).select_from(WorkItem).where(
            WorkItem.department_id == department.id, WorkItem.status == "done",
            WorkItem.completed_at >= start, WorkItem.completed_at < end)) or 0
        failed = db.scalar(select(func.count()).select_from(WorkItem).where(
            WorkItem.department_id == department.id, WorkItem.status == "failed",
            WorkItem.completed_at >= start, WorkItem.completed_at < end)) or 0
        messages = db.scalar(select(func.count()).select_from(AgentMessage).where(
            AgentMessage.sender_employee_id.in_(members), AgentMessage.created_at >= start,
            AgentMessage.created_at < end)) or 0
        tokens = _agent_tokens(db, members, start, end)
        extra = _call_tokens(db, members, start, end)
        active = db.scalar(select(func.count()).select_from(Employee).where(
            Employee.department_id == department.id, Employee.active.is_(True))) or 0
        lines.append(f"- {department.name}: {done} tamamlanan, {failed} başarısız iş öğesi; {messages} mesaj; "
                     f"{int(tokens) + int(extra)} token (ajan çağrıları {int(tokens)} + toplantı/Atlas çağrıları "
                     f"{int(extra)}); etkin çalışan {active}")
    chair = _call_tokens(db, select(Employee.id).where(Employee.company_id == company_id, Employee.department_id.is_(None)),
                         start, end)
    if chair:  # kullanım yoksa satır eklenmez
        lines.append(f"- Genel Müdürlük (Atlas): {int(chair)} token (plan, özet ve toplantı başkanlığı çağrıları)")
    return "\n".join(lines)[:8000]


# --- çalıştırma --------------------------------------------------------------------------------

def _previous_active(db: Session, schedule: Schedule) -> bool:
    if schedule.kind == "weekly_strategy_meeting":
        return (db.scalar(select(func.count()).select_from(ScheduleRun).join(
            Meeting, Meeting.id == ScheduleRun.meeting_id).where(
            ScheduleRun.schedule_id == schedule.id, Meeting.status.in_(meetings.ACTIVE))) or 0) > 0
    return (db.scalar(select(func.count()).select_from(ScheduleRun).join(
        GoalRun, GoalRun.goal_id == ScheduleRun.goal_id).where(
        ScheduleRun.schedule_id == schedule.id, GoalRun.status.in_(ACTIVE_GOAL))) or 0) > 0


def _produce(db: Session, schedule: Schedule, row: ScheduleRun, now: datetime) -> None:
    kind = schedule.kind
    if kind == "morning_report":
        row.report = morning_report(db, schedule, now)
    elif kind == "eod_department_reports":
        row.report = eod_report(db, schedule, now)
    elif _previous_active(db, schedule):
        row.status, row.note = "skipped", "Önceki çalışmadan açık iş sürüyor; yenisi oluşturulmadı."
    elif kind in RESEARCH:
        instruction = INSTRUCTIONS[kind]
        if kind == "daily_lead_research":  # gün bazlı segment+ilçe dönüşü (backend/sales_rules.py)
            instruction = f"{instruction} {sales_rules.focus_text(now.astimezone(zone(schedule.timezone)).date())}"
        if kind == "weekly_finance_review":  # yalnız kayıtlı rakamlar; canlı veri uydurma yasağı eklenir
            instruction = f"{instruction} {finance_block(db, schedule.company_id)} {NO_LIVE_DATA}"
        goal = workforce.create_goal(db, schedule.company_id, instruction,
                                     max_agent_calls=schedule.max_agent_calls, token_budget=schedule.token_budget)
        row.goal_id = goal.id
    else:  # weekly_strategy_meeting
        meeting = meetings.create_meeting(
            db, "patron", schedule.company_id, "Haftalık strateji toplantısı",
            ["Geçen haftanın özeti ve bekleyen işler", "Bu haftanın öncelikleri ve riskler",
             "Bütçe ve kaynak durumu (canlı veri kaynağı bağlı değilse varsayım yapma)"],
            None, None, 1, schedule.token_budget, created_by="schedule")
        meeting.max_agent_calls = min(meeting.max_agent_calls, max(schedule.max_agent_calls, 2))
        row.meeting_id = meeting.id


def execute_schedule(db: Session, schedule: Schedule, key: str, now: datetime) -> ScheduleRun | None:
    """Çağıran `lock_operations` kilidini tutar. Dönem daha önce çalıştıysa None döner."""
    inserted = db.execute(pg_insert(ScheduleRun).values(schedule_id=schedule.id, period_key=key, status="created")
                          .on_conflict_do_nothing(index_elements=["schedule_id", "period_key"])
                          .returning(ScheduleRun.id)).scalar()
    if inserted is None:
        return None
    row = db.get_one(ScheduleRun, inserted)
    stopped = bool(db.scalar(select(Operations.stopped).where(Operations.company_id == schedule.company_id)))
    if stopped:
        row.status, row.note = "skipped", "Acil durdurma etkin; iş oluşturulmadı."
    else:
        try:
            with db.begin_nested():
                ensure_profiles(db, schedule.company_id)
                _produce(db, schedule, row, now)
        except ValueError as error:
            row.status, row.goal_id, row.meeting_id, row.report = "failed", None, None, None
            row.note = str(error)[:300]
        except Exception as error:  # tek zamanlamanın hatası diğerlerini ve worker'ı durdurmaz
            workforce.log_event("schedule_failed", schedule_id=schedule.id, error=type(error).__name__)
            row.status, row.goal_id, row.meeting_id, row.report = "failed", None, None, None
            row.note = f"Beklenmeyen hata: {type(error).__name__}"
    schedule.last_run_at = now
    db.flush()
    return row


def run_due_schedules(engine: Engine, now: datetime | None = None, limit: int = 20) -> int:
    """Vadesi gelen zamanlamaları çalıştırır; tekrar tekrar çağrılması güvenlidir. Oluşturulan kayıt sayısını döner."""
    now = now or datetime.now(UTC)
    with Session(engine) as db:  # kilitsiz ön kontrol: boşta worker her saniye kilit almasın
        if db.scalar(select(Schedule.id).where(Schedule.enabled.is_(True), Schedule.next_run_at <= now).limit(1)) is None:
            return 0
    count = 0
    with Session(engine) as db, db.begin():
        lock_operations(db)
        due = db.scalars(select(Schedule).where(Schedule.enabled.is_(True), Schedule.next_run_at <= now)
                         .order_by(Schedule.next_run_at, Schedule.id).limit(limit)).all()
        for schedule in due:
            key = period_key(schedule, latest_due(schedule, now))
            if execute_schedule(db, schedule, key, now) is not None:
                count += 1
            schedule.next_run_at = next_run_after(schedule, now)  # kaçırılan dönemler doldurulmaz
    return count


def enabled_kinds(db: Session, company_id: int) -> list[str]:
    """Şirkette etkin Faz 8 zamanlama türleri (eski zamanlayıcıyı bastırır)."""
    return list(db.scalars(select(Schedule.kind).where(
        Schedule.company_id == company_id, Schedule.enabled.is_(True)).order_by(Schedule.id)))


LEGACY_BLOCKED_MESSAGE = ("Faz 8 zamanlamaları etkin olduğu için eski tek talimatlı zamanlayıcı kullanılamaz; "
                          "önce planlı operasyonları kapatın.")
LEGACY_EXISTS_MESSAGE = ("Eski tek talimatlı zamanlayıcı tanımlı; Faz 8 zamanlamasını açmak onu devre dışı bırakır. "
                         "Eski zamanlayıcıyı açıkça kaldırmak için replace_legacy=true gönderin.")


def manual_key(now: datetime) -> str:
    return "manual-" + now.astimezone(UTC).strftime("%Y%m%d%H%M")


MANUAL_COOLDOWN = timedelta(minutes=10)
COOLDOWN_MESSAGE = "Bu zamanlama için manuel çalıştırmalar arasında en az 10 dakika olmalı"


def manual_cooldown_active(db: Session, schedule: Schedule, now: datetime) -> bool:
    """Aynı zamanlamanın son manuel çalıştırması 10 dakikadan yeni mi? (`run-now` kapalı zamanlamada da serbesttir)"""
    last = db.scalar(select(func.max(ScheduleRun.created_at)).where(
        ScheduleRun.schedule_id == schedule.id, ScheduleRun.period_key.like("manual-%")))
    return last is not None and now - last < MANUAL_COOLDOWN
