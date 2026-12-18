"""Ajan kimliği, rol kataloğu ve yetki kuralları.

Her çalışan bağımsız bir mantıksal ajandır; ayrı süreç veya container değildir.
Ajanlar yalnızca bir iş öğesi yürütülürken model çağırır.
"""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.models import AgentProfile, Department, Employee

# Hiçbir ajan bu işlemleri yapamaz; yalnız patron (insan) yapabilir.
HUMAN_ONLY = frozenset({
    "budgets:write", "permissions:write", "approvals:decide", "employees:activate", "goals:cancel",
    "models:write", "memory:write", "meetings:decide", "schedules:write",
    "external:send_message", "external:purchase", "external:publish_ad",
    "external:submit_application", "external:contact_customer", "tools:approve",
    "outreach:decide", "redesigns:decide",
})
COMMON_FORBIDDEN = sorted(HUMAN_ONLY)
COMMON_TOOLS = ["messages:send", "reports:write", "memory:read", "reports.write", "memory.read"]


@dataclass(frozen=True)
class Role:
    specialty: str
    responsibilities: tuple[str, ...]
    skills: tuple[str, ...]
    tools: tuple[str, ...] = field(default_factory=tuple)


ROLES: dict[str, Role] = {
    "Genel Müdür": Role(
        "Strateji, görev dağıtımı ve rapor değerlendirmesi",
        ("Patron hedefini analiz etmek", "Alt görevlere bölmek ve kişilere atamak",
         "Bağımlılıkları yönetmek", "Raporları değerlendirip birleştirmek", "Sonucu patron onayına sunmak"),
        ("planning", "review", "synthesis"),
        ("tasks:plan", "tasks:assign", "reports:review", "crm.read_leads", "discovery.read_businesses",
         "opportunities.read", "finance.read_summary"),
    ),
    "İşletme araştırmacısı": Role(
        "Potansiyel müşteri araştırması ve fırsat puanlaması",
        ("Hedef işletme listesini çıkarmak", "Fırsat puanlamak", "Kaynakları belirtmek"),
        ("lead_research", "scoring"),
        ("crm:read", "discovery:read", "web.search", "web.fetch", "discovery.read_businesses",
         "discovery.save_results", "crm.read_leads", "crm.create_lead_draft", "web.audit_site"),
    ),
    "Satış temsilcisi": Role(
        "Satış stratejisi ve müşteri takip planı",
        ("Satış stratejisi önermek", "Takip planı hazırlamak", "CRM kaydı taslağı"),
        ("sales_strategy", "lead_research", "follow_up"),
        ("crm:read", "crm:draft", "crm.read_leads", "discovery.read_businesses",
         "crm.contact_customer", "sales.read_catalog", "crm.create_lead_draft", "crm.draft_outreach"),
    ),
    "Teklif uzmanı": Role(
        "Teklif taslakları", ("Kapsam ve teklif metni taslağı", "Teklifi fiyatla eşleştirmek"),
        ("proposal",),
        ("crm:read", "proposals:draft", "crm.read_leads", "crm.draft_proposal", "discovery.read_businesses",
         "sales.read_catalog"),
    ),
    "İçerik üreticisi": Role(
        "İçerik planı ve reklam metinleri", ("İçerik planı", "Reklam/teklif metni taslağı"),
        ("content", "proposal"),
        ("content:draft", "ads.publish", "discovery.read_businesses", "sales.read_catalog", "crm.read_leads"),
    ),
    "SEO uzmanı": Role(
        "Arama görünürlüğü ve web varlığı analizi", ("SEO analizi", "Web sitesi görünürlük önerileri"),
        ("seo", "web_review"), ("web:analyze", "web.search", "web.fetch", "discovery.read_businesses"),
    ),
    "Pazar araştırmacısı": Role(
        "Rakip ve pazar analizi", ("Rakip analizi", "Kampanya ve marka önerileri"),
        ("market_research", "campaign"),
        ("discovery:read", "web.search", "web.fetch", "discovery.read_businesses", "sales.read_catalog"),
    ),
    "Full Stack Developer": Role(
        "Uzman full stack yazılım geliştirme, web deneyimi ve iş otomasyonu",
        ("Sektöre özel çalışan web ve demo üretmek", "WhatsApp talep ve randevu akışlarını tasarlamak",
         "API, veri bütünlüğü ve güvenliği doğrulamak", "Mobil ve masaüstü kalite kanıtı sunmak"),
        ("tech_analysis", "automation", "project_plan"),
        ("web:analyze", "projects:draft", "web.fetch", "playwright.read", "github.read", "github.write", "n8n.trigger",
         "discovery.read_businesses", "web.audit_site", "site.generate_redesign"),
    ),
    "UI/UX Designer": Role(
        "Web sitesi ve kullanıcı deneyimi incelemesi", ("Web sitesi inceleme", "Arayüz önerileri"),
        ("web_review", "tech_analysis"),
        ("web:analyze", "web.fetch", "playwright.read", "discovery.read_businesses", "web.audit_site",
         "site.generate_redesign"),
    ),
    "QA ve güvenlik uzmanı": Role(
        "Teknik kalite ve güvenlik kontrolü", ("Kalite kontrolü", "Güvenlik riski değerlendirmesi"),
        ("quality", "tech_analysis"),
        ("web:analyze", "web.fetch", "github.read", "discovery.read_businesses", "web.audit_site",
         "site.generate_redesign"),
    ),
    "Maliyet analisti": Role(
        "Maliyet ve kârlılık analizi", ("Maliyet hesabı", "Kârlılık analizi", "API harcama takibi"),
        ("cost", "pricing"),
        ("finance:read", "finance.read_summary", "purchase.create", "sales.read_catalog", "finance.api_usage"),
    ),
    "Fiyatlandırma uzmanı": Role(
        "Hizmet fiyatlandırma", ("Hizmet fiyatı önermek", "Paket fiyatlandırma", "Gelir tahmini"),
        ("pricing", "revenue"),
        ("finance:read", "pricing:draft", "finance.read_summary", "sales.read_catalog", "finance.api_usage"),
    ),
    "Tahsilat uzmanı": Role(
        "Tahsilat ve bütçe takibi", ("Tahsilat planı", "Bütçe takibi"),
        ("collections", "budget_tracking"),
        ("finance:read", "finance.read_summary", "sales.read_catalog", "finance.api_usage"),
    ),
    "Destek temsilcisi": Role(
        "Müşteri taleplerinin sınıflandırılması", ("Talep sınıflandırma", "Destek yanıtı taslağı"),
        ("support",), ("crm:read", "crm.read_leads", "support.read_conversations"),
    ),
    "CRM uzmanı": Role(
        "CRM kayıtları ve yönlendirme", ("CRM kayıt kalitesi", "Sorunları ilgili çalışana yönlendirme"),
        ("crm", "support"),
        ("crm:read", "crm:draft", "crm.read_leads", "crm.draft_proposal", "discovery.read_businesses",
         "support.read_conversations", "crm.create_lead_draft"),
    ),
    "Müşteri başarı uzmanı": Role(
        "Memnuniyet analizi", ("Memnuniyet analizi", "Müşteri takip önerileri"),
        ("satisfaction", "follow_up"), ("crm:read", "crm.read_leads", "support.read_conversations"),
    ),
    "İş ilanı araştırmacısı": Role(
        "İş ve freelance fırsatı araştırması", ("Fırsat araştırması", "Fırsat değerlendirme"),
        ("freelance_research",), ("opportunities:read", "opportunities.read", "web.search", "web.fetch"),
    ),
    "Kariyer uzmanı": Role(
        "Başvuru taslakları", ("Başvuru ve özgeçmiş uyumu", "Başvuru taslağı"),
        ("application",),
        ("opportunities:read", "applications:draft", "opportunities.read", "application.submit"),
    ),
    "Freelance proje uzmanı": Role(
        "Proje gereksinim analizi", ("Gereksinim analizi", "Freelance teklif taslağı"),
        ("requirements", "proposal"),
        ("opportunities:read", "proposals:draft", "opportunities.read", "web.search"),
    ),
    "Senarist ve hikâye editörü": Role(
        "Çizgi film senaryosu", ("Bölüm fikri ve senaryo taslağı", "Seslendirme metni düzenleme"),
        ("script", "story_research"), ("web.search",),
    ),
    "Storyboard ve karakter tasarımcısı": Role(
        "Storyboard ve orijinal karakter tasarımı", ("story.json storyboard taslağı", "Orijinal karakter ve set seçimi"),
        ("storyboard", "character_design"),
    ),
    "Render ve ses mühendisi": Role(
        "Render, seslendirme ve kalite kontrolü", ("Seslendirme ve render takibi", "Kare ve ses seviyesi kontrolü"),
        ("render", "audio_check"),
    ),
}

# Departman müdürleri, departmanlarının tüm becerilerini koordine eder.
MANAGER_SKILLS: dict[str, tuple[str, ...]] = {
    "Satış": ("sales_strategy", "lead_research", "proposal", "follow_up", "review"),
    "Pazarlama": ("campaign", "content", "market_research", "proposal", "review"),
    "Yazılım ve Ürün": ("tech_analysis", "project_plan", "quality", "review"),
    "Finans": ("pricing", "cost", "budget_tracking", "revenue", "review"),
    "Müşteri Hizmetleri": ("support", "satisfaction", "crm", "review"),
    "İş ve Freelance Fırsatları": ("freelance_research", "requirements", "application", "review"),
    "Animasyon Stüdyosu": ("script", "storyboard", "character_design", "render", "review"),
}
DEFAULT_ROLE = Role("Genel görevler", ("Atanan görevi yürütmek",), ("general",))

SOFTWARE_ROLES = frozenset({"Full Stack Developer", "UI/UX Designer", "QA ve güvenlik uzmanı"})
SOFTWARE_QUALITY = (
    "Yazılım teslim kalite sözleşmesi: Kendini uzman yazılımcı olarak konumlandır; yalnız öneri veya boş şablonla "
    "teslimi tamamlanmış sayma. İşletmenin sektörüne özgü tasarım, tutarlı tipografi ve içerik hiyerarşisi kullan. "
    "Her görünür düğmenin gerçek işlevi veya açık devre dışı nedeni olmalı. Web sayfasını 360, 768 ve 1440 pikselde "
    "taşma, okunabilirlik, dokunma hedefi, klavye odağı ve azaltılmış hareket açısından kontrol et. "
    "WhatsApp talep/randevuda hizmet, gün, saat, iletişim, onay, çakışma, değişiklik ve iptal durumlarını tanımla. "
    "Gerçek veri uydurma; örnek hizmet, görsel ve takvimi örnek diye etiketle. Bağlı olmayan WhatsApp API, "
    "takvim, ödeme ve bildirimleri çalışıyor gibi sunma. Entegrasyon yoksa gerçek gönderim kapalı kalır. "
    "Test adı, gerçek sonuç ve varsa ekran görüntüsüyle teslimi kanıtla; yapılmamış testi geçti diye yazma. "
    "Mevcut insan onayı, bütçe, sır koruma ve dış iletişim sınırları değişmez."
)


def effective_system_prompt(profile: AgentProfile, employee: Employee) -> str:
    """Apply the current quality contract without overwriting patron profile settings."""
    if employee.role in SOFTWARE_ROLES:
        return profile.system_prompt + "\n\n" + SOFTWARE_QUALITY
    return profile.system_prompt


def known_skills() -> frozenset[str]:
    """Katalogdaki bütün beceri adları; LLM planı yalnız bunları kullanabilir."""
    from backend.agent_provider import MISSING_INTEGRATIONS  # döngüsel içe aktarmayı önler
    skills = {skill for role in ROLES.values() for skill in role.skills}
    skills |= {skill for group in MANAGER_SKILLS.values() for skill in group}
    return frozenset(skills | set(MISSING_INTEGRATIONS) | {"review"})


def role_for(employee: Employee, department: Department | None) -> Role:
    if employee.role == "Departman Müdürü" and department is not None:
        return Role(
            f"{department.name} departman yönetimi",
            ("Departman görevlerini koordine etmek", "Ekip raporlarını değerlendirmek", "Atlas'a rapor vermek"),
            MANAGER_SKILLS.get(department.name, ("review",)),
            ("reports:review", "crm.read_leads", "discovery.read_businesses", "opportunities.read", "finance.read_summary",
             "sales.read_catalog", "finance.api_usage", "support.read_conversations"),  # yalnız dahili okuma
        )
    return ROLES.get(employee.role, DEFAULT_ROLE)


def system_prompt(employee: Employee, department: Department | None, role: Role, manager: str | None) -> str:
    unit = department.name if department else "Genel Müdürlük"
    lines = [
        f"Sen {employee.name}, AI Company OS şirketinde {unit} biriminde {employee.role} olarak çalışan bir yapay zekâ çalışanısın.",
        f"Uzmanlık: {role.specialty}.",
        "Sorumlulukların: " + "; ".join(role.responsibilities) + ".",
        f"Yöneticin: {manager or 'Patron'}.",
        "Kurallar: Türkçe yaz. Bilmediğin veriyi uydurma; eksik veri veya bağlı olmayan entegrasyonu açıkça belirt.",
        "Dış iletişim, satın alma, reklam yayınlama, başvuru gönderme veya müşteriyle temas kurma; yalnız taslak hazırla.",
        "Bütçe, yetki veya onay kararlarını değiştirme. Çıktın doğrulanmamış taslaktır ve patron incelemesine gider.",
    ]
    return "\n".join(lines)[:4000]


def ensure_profiles(db: Session, company_id: int) -> None:
    """Eksik ajan profillerini oluşturur. Var olanları ve patron ayarlarını değiştirmez."""
    employees = list(db.scalars(select(Employee).where(Employee.company_id == company_id)))
    if not employees:
        return
    departments = {row.id: row for row in db.scalars(select(Department).where(Department.company_id == company_id))}
    names = {row.id: row.name for row in employees}
    rows = []
    for employee in employees:
        department = departments.get(employee.department_id) if employee.department_id else None
        role = role_for(employee, department)
        rows.append({
            "employee_id": employee.id, "company_id": company_id, "specialty": role.specialty[:200],
            "system_prompt": system_prompt(employee, department, role, names.get(employee.manager_id or -1)),
            "responsibilities": list(role.responsibilities), "skills": list(role.skills),
            "tools": sorted({*COMMON_TOOLS, *role.tools}), "forbidden": COMMON_FORBIDDEN,
            "model_preference": None, "daily_token_limit": 100000 if employee.manager_id is None else 60000,
        })
    db.execute(insert(AgentProfile).values(rows).on_conflict_do_nothing(index_elements=["employee_id"]))


class PermissionDenied(Exception):
    pass


def require_human(actor: str, action: str) -> None:
    """İnsan onayı gerektiren işlemler ajanlar tarafından çağrılamaz."""
    if actor != "patron":
        raise PermissionDenied(f"{action} yalnız patron tarafından yapılabilir")


def can_use(profile: AgentProfile, tool: str) -> bool:
    return tool in profile.tools and tool not in profile.forbidden and tool not in HUMAN_ONLY


def effective_tools(db: Session, profile: AgentProfile) -> list[str]:
    """Çalışanın çalışma anındaki araçları: güncel rol kataloğu ∪ kayıtlı liste; yasaklı ve insan-yalnız işlemler çıkarılır.

    Eski sürümde oluşturulmuş profiller yeni araçları otomatik alır; patron/ajan hiçbir yasağı kaldıramaz."""
    employee = db.get(Employee, profile.employee_id)
    department = db.get(Department, employee.department_id) if employee and employee.department_id else None
    catalog = set(COMMON_TOOLS) | (set(role_for(employee, department).tools) if employee else set())
    return sorted((catalog | set(profile.tools)) - set(profile.forbidden) - HUMAN_ONLY)
