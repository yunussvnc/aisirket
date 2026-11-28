from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.types import JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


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
        CheckConstraint("status IN ('discovered','awaiting_approval','qualified','opted_out')"),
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
