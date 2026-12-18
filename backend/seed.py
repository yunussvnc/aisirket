import os

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from backend.models import Company, Department, Employee, EmployeePermission, StudioChannel, User
from backend.studio import CHANNELS, DEPARTMENT
from backend.security import hash_password

DEPARTMENTS = (
    ("Satış", "Ece", (("Arda", "İşletme araştırmacısı"), ("Selin", "Satış temsilcisi"), ("Kerem", "Teklif uzmanı"))),
    ("Pazarlama", "Zeynep", (("Elif", "İçerik üreticisi"), ("Can", "SEO uzmanı"), ("Bora", "Pazar araştırmacısı"))),
    ("Yazılım ve Ürün", "Eren", (("Mert", "Full Stack Developer"), ("Ada", "UI/UX Designer"), ("Emre", "QA ve güvenlik uzmanı"))),
    ("Finans", "Defne", (("Burak", "Maliyet analisti"), ("İrem", "Fiyatlandırma uzmanı"), ("Ozan", "Tahsilat uzmanı"))),
    ("Müşteri Hizmetleri", "Duru", (("Ayşe", "Destek temsilcisi"), ("Kaan", "CRM uzmanı"), ("Melis", "Müşteri başarı uzmanı"))),
    ("İş ve Freelance Fırsatları", "Ali", (("Deniz", "İş ilanı araştırmacısı"), ("Aslı", "Kariyer uzmanı"), ("Yiğit", "Freelance proje uzmanı"))),
    DEPARTMENT,
)
ACTIVE = {"Atlas", "Arda", "Selin", "Mert", "Deniz"}


def seed(db: Session, username: str, password: str) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(731521)"))
    if db.scalar(select(Company).where(Company.name == "AI Company OS")):
        return
    if len(password) < 16:
        raise ValueError("Patron parolası en az 16 karakter olmalı")
    company = Company(name="AI Company OS")
    db.add(company)
    db.flush()
    db.add(User(company_id=company.id, username=username, password_hash=hash_password(password)))

    def employee(name: str, role: str, department_id: int | None, manager_id: int | None, number: int) -> int:
        row = Employee(
            company_id=company.id, department_id=department_id, manager_id=manager_id,
            number=f"AI-{number:03}", name=name, role=role, active=name in ACTIVE,
        )
        db.add(row)
        db.flush()
        db.add(EmployeePermission(employee_id=row.id, permission="tasks:plan" if number == 1 else "tasks:assigned"))
        return row.id

    atlas = employee("Atlas", "Genel Müdür", None, None, 1)
    for index, (name, manager, staff) in enumerate(DEPARTMENTS):
        department = Department(company_id=company.id, name=name)
        db.add(department)
        db.flush()
        number = 2 + index * 4
        manager_id = employee(manager, "Departman Müdürü", department.id, atlas, number)
        for offset, (person, role) in enumerate(staff, 1):
            employee(person, role, department.id, manager_id, number + offset)
    for slug, (channel_name, language, voice, series) in CHANNELS.items():
        db.add(StudioChannel(company_id=company.id, slug=slug, name=channel_name, language=language,
                             voice=voice, series=series))


if __name__ == "__main__":
    with Session(create_engine(os.environ["DATABASE_URL"])) as session, session.begin():
        seed(session, os.environ.get("BOSS_USERNAME", "patron"), os.environ["BOSS_PASSWORD"])
