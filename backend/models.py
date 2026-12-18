from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, LargeBinary, String, Text, UniqueConstraint, func
from sqlalchemy.types import JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class InstagramMessage(Base):
    __tablename__ = "instagram_messages"
    __table_args__ = (
        UniqueConstraint("account_id", "message_id"),
        CheckConstraint("reply_status IN ('none','sending','sent','failed','unknown')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    account_id: Mapped[str] = mapped_column(String(40))
    message_id: Mapped[str] = mapped_column(String(300))
    sender_id: Mapped[str] = mapped_column(String(40))
    text: Mapped[str] = mapped_column(String(4096))
    kind: Mapped[str] = mapped_column(String(16))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    stored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reply_text: Mapped[str | None] = mapped_column(String(1000))
    reply_status: Mapped[str] = mapped_column(String(16), server_default="none")
    reply_id: Mapped[str | None] = mapped_column(String(300))
    reply_error: Mapped[str | None] = mapped_column(String(40))
    reply_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("goals.id"))
    auto_task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"), unique=True)
    ai_source: Mapped[str | None] = mapped_column(String(24))
    ai_error: Mapped[str | None] = mapped_column(String(48))


class WhatsAppMessage(Base):
    """Verified inbound WhatsApp Cloud API message; a reply may be attempted at most once."""

    __tablename__ = "whatsapp_messages"
    __table_args__ = (
        UniqueConstraint("phone_id", "message_id"),
        CheckConstraint("reply_status IN ('none','sending','sent','failed','unknown')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    phone_id: Mapped[str] = mapped_column(String(40))
    message_id: Mapped[str] = mapped_column(String(300))
    sender: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(String(4096))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    stored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reply_text: Mapped[str | None] = mapped_column(String(4096))
    reply_status: Mapped[str] = mapped_column(String(16), server_default="none")
    reply_id: Mapped[str | None] = mapped_column(String(300))
    reply_error: Mapped[str | None] = mapped_column(String(40))
    reply_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SocialSettings(Base):
    __tablename__ = "social_settings"
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    dm_auto: Mapped[bool] = mapped_column(Boolean, default=False)
    dm_enabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    publishing: Mapped[bool] = mapped_column(Boolean, default=False)
    daily_dm_limit: Mapped[int] = mapped_column(default=25)
    brand_context: Mapped[str] = mapped_column(String(2000), default="")


class SocialAsset(Base):
    __tablename__ = "social_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    token: Mapped[str] = mapped_column(String(64), unique=True)
    mime: Mapped[str] = mapped_column(String(32))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    public_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SocialPost(Base):
    __tablename__ = "social_posts"
    __table_args__ = (CheckConstraint("status IN ('draft','creating','processing','ready','publishing','published','failed','unknown','cancelled')"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    account_id: Mapped[str] = mapped_column(String(40))
    asset_id: Mapped[int | None] = mapped_column(ForeignKey("social_assets.id"))
    caption: Mapped[str] = mapped_column(String(2200))
    media_type: Mapped[str] = mapped_column(String(16))
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(16), default="draft")
    container_id: Mapped[str | None] = mapped_column(String(40))
    media_id: Mapped[str | None] = mapped_column(String(40))
    error: Mapped[str | None] = mapped_column(String(48))
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Company(Base):
    __tablename__ = "companies"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
    username: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))


class Department(Base):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("company_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (UniqueConstraint("company_id", "number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"))
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    number: Mapped[str] = mapped_column(String(12))
    name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(120))
    active: Mapped[bool] = mapped_column(Boolean)


class EmployeePermission(Base):
    __tablename__ = "employee_permissions"
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), primary_key=True)
    permission: Mapped[str] = mapped_column(String(80), primary_key=True)


class Goal(Base):
    __tablename__ = "goals"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    instruction: Mapped[str] = mapped_column(String(2000))


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("status IN ('queued','running','done','failed','cancelled')"),
        CheckConstraint("attempts >= 0 AND attempts <= 3"),
        Index("ix_tasks_claim", "status", "available_at", "id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"), index=True)
    depends_on: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"))
    kind: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(12), default="queued")
    attempts: Mapped[int] = mapped_column(default=0)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[str | None] = mapped_column(String(2200))
    # Faz 5: toplantı görevleri (meeting_round / meeting_conclude) ait oldukları toplantıyı gösterir.
    meeting_id: Mapped[int | None] = mapped_column(ForeignKey("meetings.id", name="fk_tasks_meeting"), index=True)


class AuditEvent(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"), index=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"))
    event: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InternalMessage(Base):
    __tablename__ = "internal_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), unique=True)
    body: Mapped[str] = mapped_column(String(2200))


class Business(Base):
    __tablename__ = "businesses"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    source: Mapped[str] = mapped_column(String(20))
    external_id: Mapped[str | None] = mapped_column(String(200))
    phone_key: Mapped[str | None] = mapped_column(String(40))
    address_key: Mapped[str | None] = mapped_column(String(700))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    data: Mapped[dict[str, object]] = mapped_column(JSON)


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (
        CheckConstraint("status IN ('discovered','awaiting_approval','qualified','opted_out','hot')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), unique=True)
    status: Mapped[str] = mapped_column(String(24), default="discovered")


class Proposal(Base):
    __tablename__ = "proposals"
    __table_args__ = (
        CheckConstraint("price_kurus > 0"),
        CheckConstraint("status IN ('awaiting_approval','approved','rejected')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), index=True)
    scope: Mapped[str] = mapped_column(String(2000))
    price_kurus: Mapped[int]
    monthly_kurus: Mapped[int] = mapped_column(default=0, server_default="0")
    status: Mapped[str] = mapped_column(String(24), default="awaiting_approval")


class Opportunity(Base):
    __tablename__ = "job_opportunities"
    __table_args__ = (UniqueConstraint("company_id", "source_url"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(String(2048))
    skills: Mapped[list[str]] = mapped_column(JSON)


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (CheckConstraint("limit_kurus >= 0"),)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    limit_kurus: Mapped[int]


class FinanceEntry(Base):
    __tablename__ = "finance_entries"
    __table_args__ = (
        UniqueConstraint("company_id", "reference"),
        CheckConstraint("amount_kurus > 0"),
        CheckConstraint("kind IN ('reserved','released','expense','payment')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    reference: Mapped[str] = mapped_column(String(120))
    amount_kurus: Mapped[int]
    kind: Mapped[str] = mapped_column(String(16))
    proposal_id: Mapped[int | None] = mapped_column(ForeignKey("proposals.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"
    __table_args__ = (CheckConstraint("state IN ('received','awaiting_approval','mock_sent')"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), index=True)
    body: Mapped[str] = mapped_column(String(2000))
    state: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Operations(Base):
    __tablename__ = "operations"
    __table_args__ = (CheckConstraint("interval_seconds IS NULL OR interval_seconds >= 60"),)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    stopped: Mapped[bool] = mapped_column(Boolean, default=False)
    instruction: Mapped[str | None] = mapped_column(String(2000))
    interval_seconds: Mapped[int | None]
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProviderUsage(Base):
    __tablename__ = "provider_usage"
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), primary_key=True)
    model: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(24))
    prompt_tokens: Mapped[int | None]
    completion_tokens: Mapped[int | None]
    total_tokens: Mapped[int | None]
    http_status: Mapped[int | None]
    request_id: Mapped[str | None] = mapped_column(String(128))
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_message: Mapped[str | None] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Ortak LLM geçidi (Faz 7): sağlayıcı, rezerve edilen token ve çağrıyı yapan çalışan.
    provider: Mapped[str | None] = mapped_column(String(24))
    reserved_tokens: Mapped[int | None]
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))


class DepartmentAssignment(Base):
    __tablename__ = "department_assignments"
    __table_args__ = (
        CheckConstraint("status IN ('assigned','completed','failed','cancelled')"),
        UniqueConstraint("task_id", "step"),
        UniqueConstraint("execution_task_id", name="uq_assignment_execution_task"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    execution_task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id", name="fk_assignment_execution_task"))
    step: Mapped[int]
    instruction: Mapped[str] = mapped_column(String(250))
    status: Mapped[str] = mapped_column(String(16), default="assigned")
    output: Mapped[str | None] = mapped_column(String(2000))


class DailyTokenBudget(Base):
    __tablename__ = "daily_token_budgets"
    __table_args__ = (CheckConstraint("limit_tokens >= 0"),)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    scope: Mapped[int] = mapped_column(primary_key=True)
    limit_tokens: Mapped[int]


# --- Otonom iş gücü (0013) ---------------------------------------------------

class AgentProfile(Base):
    """Bir çalışanın ajan kimliği. Etkinlik durumu Employee.active'den okunur."""
    __tablename__ = "agent_profiles"
    __table_args__ = (CheckConstraint("daily_token_limit >= 0"),)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    specialty: Mapped[str] = mapped_column(String(200))
    system_prompt: Mapped[str] = mapped_column(String(4000))
    responsibilities: Mapped[list[str]] = mapped_column(JSON)
    skills: Mapped[list[str]] = mapped_column(JSON)
    tools: Mapped[list[str]] = mapped_column(JSON)
    forbidden: Mapped[list[str]] = mapped_column(JSON)
    model_preference: Mapped[str | None] = mapped_column(String(200))
    daily_token_limit: Mapped[int] = mapped_column(default=20000)


class GoalRun(Base):
    """Atlas tarafından yönetilen hedefin döngü ve bütçe sınırları."""
    __tablename__ = "goal_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('planning','running','needs_staffing','synthesizing',"
            "'awaiting_approval','approved','rejected','failed','stopped')"
        ),
        CheckConstraint("agent_calls >= 0 AND agent_calls <= max_agent_calls"),
        CheckConstraint("message_count >= 0 AND message_count <= max_messages"),
        CheckConstraint("max_depth >= 0 AND max_depth <= 3"),
        CheckConstraint("max_tool_calls >= 0 AND max_tool_calls <= 20", name="ck_goal_runs_max_tool_calls"),
        CheckConstraint("tokens_reserved >= 0 AND tokens_used >= 0 AND token_budget >= 0"),
    )
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    status: Mapped[str] = mapped_column(String(24), default="planning")
    max_agent_calls: Mapped[int] = mapped_column(default=12)
    agent_calls: Mapped[int] = mapped_column(default=0)
    max_messages: Mapped[int] = mapped_column(default=40)
    message_count: Mapped[int] = mapped_column(default=0)
    max_depth: Mapped[int] = mapped_column(default=2)
    max_tool_calls: Mapped[int] = mapped_column(default=6, server_default="6")
    token_budget: Mapped[int] = mapped_column(default=60000)
    tokens_reserved: Mapped[int] = mapped_column(default=0)
    tokens_used: Mapped[int] = mapped_column(default=0)
    plan_source: Mapped[str | None] = mapped_column(String(16))
    plan_note: Mapped[str | None] = mapped_column(String(500))
    final_report: Mapped[str | None] = mapped_column(String(8000))
    decision_note: Mapped[str | None] = mapped_column(String(500))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WorkItem(Base):
    """Kişiye özel görev. Kuyruk yürütmesi tasks tablosundaki bir görevle yapılır."""
    __tablename__ = "work_items"
    __table_args__ = (
        CheckConstraint(
            "status IN ('blocked','unstaffed','queued','running','done','failed','cancelled')"
        ),
        CheckConstraint("review_status IN ('pending','accepted','needs_revision','rejected')"),
        CheckConstraint("depth >= 0 AND depth <= 3"),
        UniqueConstraint("goal_id", "step_key"),
        UniqueConstraint("task_id", name="uq_work_item_task"),
        Index("ix_work_items_employee_status", "employee_id", "status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"), index=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    step_key: Mapped[str] = mapped_column(String(40))
    skill: Mapped[str] = mapped_column(String(40))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("work_items.id"))
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id", name="fk_work_item_task"))
    title: Mapped[str] = mapped_column(String(200))
    instruction: Mapped[str] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(16), default="blocked")
    depth: Mapped[int] = mapped_column(default=0)
    output: Mapped[str | None] = mapped_column(String(4000))
    output_source: Mapped[str | None] = mapped_column(String(16))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    review_status: Mapped[str] = mapped_column(String(16), default="pending")
    review_note: Mapped[str | None] = mapped_column(String(500))
    tokens_used: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WorkDependency(Base):
    __tablename__ = "work_dependencies"
    __table_args__ = (CheckConstraint("work_item_id <> depends_on_id"),)
    work_item_id: Mapped[int] = mapped_column(ForeignKey("work_items.id"), primary_key=True)
    depends_on_id: Mapped[int] = mapped_column(ForeignKey("work_items.id"), primary_key=True)


class AgentMessage(Base):
    """Kalıcı şirket içi mesaj. Gönderen/alıcı boşsa patron veya sistemdir."""
    __tablename__ = "agent_messages"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('assignment','request','result','report','help_request','review','meeting','escalation')"
        ),
        Index("ix_agent_messages_goal", "goal_id", "id"),
        Index("ix_agent_messages_recipient", "recipient_employee_id", "id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"))
    work_item_id: Mapped[int | None] = mapped_column(ForeignKey("work_items.id"))
    sender_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    recipient_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    kind: Mapped[str] = mapped_column(String(16))
    body: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AgentRun(Base):
    """Bir ajan çağrısı denemesi; çifte çağrı engeli ve token muhasebesi."""
    __tablename__ = "agent_runs"
    __table_args__ = (
        UniqueConstraint("work_item_id", "attempt"),
        CheckConstraint("reserved_tokens >= 0"),
        Index("ix_agent_runs_employee_created", "employee_id", "created_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    work_item_id: Mapped[int] = mapped_column(ForeignKey("work_items.id"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    attempt: Mapped[int]
    provider: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(24), default="attempted")
    reserved_tokens: Mapped[int] = mapped_column(default=0)
    total_tokens: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProviderHealth(Base):
    """LLM sağlayıcısının kalıcı devre kesici durumu (Faz 7)."""
    __tablename__ = "provider_health"
    provider: Mapped[str] = mapped_column(String(24), primary_key=True)
    consecutive_failures: Mapped[int] = mapped_column(default=0, server_default="0")
    opened_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str | None] = mapped_column(String(24))
    last_http_status: Mapped[int | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AgentMemory(Base):
    """Çalışana özel kalıcı hafıza kaydı (Faz 6). Yalnız PostgreSQL; vektör DB yok."""
    __tablename__ = "agent_memories"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('task_summary','business_rule','company_fact','customer_fact','report',"
            "'strategy_success','strategy_failure')"
        ),
        Index("ix_agent_memories_employee_archived_created", "employee_id", "archived", "created_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    kind: Mapped[str] = mapped_column(String(24))
    content: Mapped[str] = mapped_column(String(1000))
    source: Mapped[str] = mapped_column(String(24))
    source_ref: Mapped[str | None] = mapped_column(String(120))
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("goals.id"))
    work_item_id: Mapped[int | None] = mapped_column(ForeignKey("work_items.id"))
    verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    consent_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


# --- Dijital toplantı odası (0017) -------------------------------------------

class Meeting(Base):
    """Departman toplantısı. Yürütme `tasks` kuyruğunda `queue_goal_id` hedefi altında yapılır."""
    __tablename__ = "meetings"
    __table_args__ = (
        CheckConstraint("status IN ('scheduled','running','concluded','cancelled','failed')"),
        CheckConstraint("max_rounds >= 1 AND max_rounds <= 3"),
        CheckConstraint("rounds_done >= 0 AND rounds_done <= max_rounds"),
        CheckConstraint("agent_calls >= 0 AND agent_calls <= max_agent_calls"),
        CheckConstraint("tokens_reserved >= 0 AND tokens_used >= 0 AND token_budget >= 0"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("goals.id"))
    # Kuyruk görevlerinin bağlı olduğu hedef: goal_id doluysa o, değilse toplantıya özel gizli hedef.
    queue_goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"))
    topic: Mapped[str] = mapped_column(String(300))
    agenda: Mapped[list[str]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12), default="scheduled")
    max_rounds: Mapped[int] = mapped_column(default=2, server_default="2")
    rounds_done: Mapped[int] = mapped_column(default=0, server_default="0")
    created_by: Mapped[str] = mapped_column(String(16))
    source: Mapped[str | None] = mapped_column(String(16))
    summary: Mapped[str | None] = mapped_column(String(4000))
    note: Mapped[str | None] = mapped_column(String(500))
    token_budget: Mapped[int] = mapped_column(default=30000, server_default="30000")
    tokens_reserved: Mapped[int] = mapped_column(default=0, server_default="0")
    tokens_used: Mapped[int] = mapped_column(default=0, server_default="0")
    max_agent_calls: Mapped[int] = mapped_column(default=3, server_default="3")
    agent_calls: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    concluded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"
    __table_args__ = (CheckConstraint("role IN ('chair','member')"),)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(16))


class MeetingTurn(Base):
    __tablename__ = "meeting_turns"
    __table_args__ = (UniqueConstraint("meeting_id", "round", "employee_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), index=True)
    round: Mapped[int]
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    content: Mapped[str] = mapped_column(String(1500))
    source: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MeetingDecision(Base):
    __tablename__ = "meeting_decisions"
    __table_args__ = (
        CheckConstraint("kind IN ('decision','action','approval_required')"),
        CheckConstraint("status IN ('open','approved','rejected','done')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(String(500))
    owner_employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    due_hint: Mapped[str | None] = mapped_column(String(60))
    requires_patron: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    status: Mapped[str] = mapped_column(String(12), default="open", server_default="open")


# --- Planlı operasyonlar (0018) ---------------------------------------------

SCHEDULE_KINDS = ("morning_report", "daily_lead_research", "daily_opportunity_research", "eod_department_reports",
                  "weekly_finance_review", "weekly_strategy_meeting")


class Schedule(Base):
    __tablename__ = "schedules"
    __table_args__ = (
        UniqueConstraint("company_id", "kind"),
        CheckConstraint("kind IN ('morning_report','daily_lead_research','daily_opportunity_research',"
                        "'eod_department_reports','weekly_finance_review','weekly_strategy_meeting')"),
        CheckConstraint("hour >= 0 AND hour <= 23"),
        CheckConstraint("minute >= 0 AND minute <= 59"),
        CheckConstraint("weekday IS NULL OR (weekday >= 0 AND weekday <= 6)"),
        CheckConstraint("max_agent_calls >= 1 AND max_agent_calls <= 30"),
        CheckConstraint("token_budget >= 0 AND token_budget <= 200000"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    hour: Mapped[int] = mapped_column(default=9, server_default="9")
    minute: Mapped[int] = mapped_column(default=0, server_default="0")
    weekday: Mapped[int | None]
    timezone: Mapped[str] = mapped_column(String(40), default="Europe/Istanbul", server_default="Europe/Istanbul")
    max_agent_calls: Mapped[int] = mapped_column(default=8, server_default="8")
    token_budget: Mapped[int] = mapped_column(default=30000, server_default="30000")
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ScheduleRun(Base):
    __tablename__ = "schedule_runs"
    __table_args__ = (
        UniqueConstraint("schedule_id", "period_key"),
        CheckConstraint("status IN ('created','skipped','failed')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("schedules.id"), index=True)
    period_key: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(12))
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("goals.id"))
    meeting_id: Mapped[int | None] = mapped_column(ForeignKey("meetings.id"))
    report: Mapped[str | None] = mapped_column(String(8000))
    note: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# --- Araç yürütme (0019) ------------------------------------------------------

TOOL_CALL_STATUSES = ("requested", "denied", "running", "done", "failed", "awaiting_approval", "approved",
                      "rejected", "not_integrated")


class ToolCall(Base):
    """Bir çalışanın araç isteği ve sonucu. Parametreler temizlenmiş ve sınırlıdır; anahtar saklanmaz."""
    __tablename__ = "tool_calls"
    __table_args__ = (
        CheckConstraint("status IN ('requested','denied','running','done','failed','awaiting_approval',"
                        "'approved','rejected','not_integrated')"),
        CheckConstraint("access IN ('read','write','external')"),
        Index("ix_tool_calls_employee_created", "employee_id", "created_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("goals.id"), index=True)
    work_item_id: Mapped[int | None] = mapped_column(ForeignKey("work_items.id"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    tool: Mapped[str] = mapped_column(String(40))
    access: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(20))
    arguments: Mapped[dict[str, object]] = mapped_column(JSON)
    result_summary: Mapped[str | None] = mapped_column(String(2000))
    source: Mapped[str] = mapped_column(String(24))
    error_code: Mapped[str | None] = mapped_column(String(64))
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id"), index=True)
    follow_up_item_id: Mapped[int | None] = mapped_column(ForeignKey("work_items.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IntegrationUsage(Base):
    """SerpAPI/Firecrawl gibi dış entegrasyonların günlük çağrı sayacı (kota)."""
    __tablename__ = "integration_usage"
    __table_args__ = (CheckConstraint("calls >= 0"),)
    provider: Mapped[str] = mapped_column(String(24), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    calls: Mapped[int] = mapped_column(default=0, server_default="0")


SITE_AUDIT_STATUSES = ("queued", "fetched", "failed", "robots_blocked", "blocked_url")
REDESIGN_STATUSES = ("draft", "awaiting_approval", "approved", "rejected")
OUTREACH_STATUSES = ("draft", "awaiting_approval", "approved", "sending", "sent", "sent_manual", "failed", "unknown", "rejected")


class SiteAudit(Base):
    """İşletme web sitesinin statik HTML denetimi (Faz 11). Ham HTML saklanmaz; yalnız bulgular ve olgular."""
    __tablename__ = "site_audits"
    __table_args__ = (
        CheckConstraint("status IN ('queued','fetched','failed','robots_blocked','blocked_url')"),
        CheckConstraint("score IS NULL OR (score >= 0 AND score <= 100)"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    url: Mapped[str] = mapped_column(String(2048))
    final_url: Mapped[str | None] = mapped_column(String(2048))
    status: Mapped[str] = mapped_column(String(20))
    http_status: Mapped[int | None]
    error_code: Mapped[str | None] = mapped_column(String(64))
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    page_bytes: Mapped[int | None]
    score: Mapped[int | None]
    findings: Mapped[dict[str, object]] = mapped_column(JSON)
    facts: Mapped[dict[str, object]] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(24), default="FETCH")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SiteRedesign(Base):
    """Denetim olgularından üretilen tek dosyalık yenileme taslağı ve before/after raporu (patron onaylı)."""
    __tablename__ = "site_redesigns"
    __table_args__ = (
        CheckConstraint("status IN ('draft','awaiting_approval','approved','rejected')"),
        CheckConstraint("length(html) <= 300000"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("site_audits.id"), index=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    template: Mapped[str] = mapped_column(String(24))
    html: Mapped[str] = mapped_column(Text)
    report_html: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="awaiting_approval")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_note: Mapped[str | None] = mapped_column(String(500))


class OutreachDraft(Base):
    """Müşteri adayına gidecek iletişim taslağı. Her mesaj patron onayıyla gider: e-posta patron `send` deyince SMTP ile
    (`sent`), WhatsApp wa.me bağlantısıyla patronun telefonundan (`sent_manual`). Otomatik gönderim yoktur."""
    __tablename__ = "outreach_drafts"
    __table_args__ = (
        CheckConstraint("channel IN ('email','whatsapp')"),
        CheckConstraint("status IN ('draft','awaiting_approval','approved','sending','sent','sent_manual','failed',"
                        "'unknown','rejected')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    redesign_id: Mapped[int | None] = mapped_column(ForeignKey("site_redesigns.id"), index=True)  # genel taslakta boş
    business_id: Mapped[int | None] = mapped_column(ForeignKey("businesses.id"), index=True)
    lead_id: Mapped[int | None] = mapped_column(ForeignKey("leads.id"), index=True)
    channel: Mapped[str] = mapped_column(String(12))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(String(4000))
    source: Mapped[str] = mapped_column(String(24))
    opt_out_line: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="awaiting_approval")
    consent_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_manual_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Onaylı dış iletişim (aşama 1): alıcı kayıttan gelir, gönderim yalnız patron onayından sonra.
    recipient: Mapped[str | None] = mapped_column(String(254))  # e-posta adresi veya E.164 telefon (+905...)
    recipient_source: Mapped[str | None] = mapped_column(String(12))  # "kayıt" | "site"
    created_by: Mapped[str | None] = mapped_column(String(40))  # "patron" | "employee:<id>"
    approved_by: Mapped[str | None] = mapped_column(String(120))
    decision_note: Mapped[str | None] = mapped_column(String(500))
    sending_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    message_id: Mapped[str | None] = mapped_column(String(300))
    error_code: Mapped[str | None] = mapped_column(String(64))
    # Satış hattı: 1 = ilk mesaj, 2 = takip; takip ilk taslağa bağlanır (iş parçacığı için).
    step: Mapped[int] = mapped_column(default=1, server_default="1")
    follow_up_of: Mapped[int | None] = mapped_column(ForeignKey("outreach_drafts.id"))


class SalesPipelineState(Base):
    """Şirket başına satış hattı durumu: acil durdurma anahtarı, otomatik duraklatma ve zamanlayıcı izleri."""
    __tablename__ = "sales_pipeline_state"
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    kill_switch: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    auto_paused: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    auto_send: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")  # otomatik gönderim, varsayılan kapalı
    pause_reason: Mapped[str | None] = mapped_column(String(300))
    next_send_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_inbox_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(64))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SalesPipelineRun(Base):
    """Günlük aşama kaydı (araştırma, zenginleştirme, taslak, rapor); (şirket, aşama, gün) benzersizdir."""
    __tablename__ = "sales_pipeline_runs"
    __table_args__ = (UniqueConstraint("company_id", "stage", "day"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    stage: Mapped[str] = mapped_column(String(24))
    day: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12), default="running")
    attempts: Mapped[int] = mapped_column(default=1, server_default="1")
    result: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SalesReply(Base):
    """Gelen kutusundan okunan ve bir taslağa eşlenen yanıt; `message_id` ile tekilleştirilir."""
    __tablename__ = "sales_replies"
    __table_args__ = (UniqueConstraint("company_id", "message_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    draft_id: Mapped[int | None] = mapped_column(ForeignKey("outreach_drafts.id"), index=True)
    business_id: Mapped[int | None] = mapped_column(ForeignKey("businesses.id"), index=True)
    message_id: Mapped[str] = mapped_column(String(300))
    from_address: Mapped[str] = mapped_column(String(254))
    subject: Mapped[str] = mapped_column(String(300))
    excerpt: Mapped[str] = mapped_column(String(2000))
    classification: Mapped[str] = mapped_column(String(16))
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StudioChannel(Base):
    __tablename__ = "studio_channels"
    __table_args__ = (
        UniqueConstraint("company_id", "slug"),
        CheckConstraint("language IN ('en','tr')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    slug: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    language: Mapped[str] = mapped_column(String(2))
    series: Mapped[str] = mapped_column(String(500))
    voice: Mapped[str] = mapped_column(String(80))


class VideoProject(Base):
    __tablename__ = "video_projects"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','queued','voicing','rendering','review','approved','uploading',"
            "'uploaded','failed','rejected')"
        ),
        Index("ix_video_projects_status", "status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("studio_channels.id"))
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(5000), default="")
    script: Mapped[str] = mapped_column(String(40000))
    story: Mapped[dict[str, object] | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16), default="draft")
    attempts: Mapped[int] = mapped_column(default=0)
    log: Mapped[str] = mapped_column(String(4000), default="")
    output_file: Mapped[str | None] = mapped_column(String(300))
    youtube_video_id: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
