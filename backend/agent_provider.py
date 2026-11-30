"""Ajan çağrı arabirimi ve deterministik MOCK sağlayıcı.

MOCK çıktılar gerçek araştırma değildir; her çıktı bu durumu açıkça belirtir.
Gerçek sağlayıcılar (EVREN vb.) aynı arabirimi uygulayacak ve ortak bütçe/
kota denetiminden geçecek (Faz 7).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

# Departmanların bağlı olmayan veri kaynakları; MOCK çıktıda açıkça yazılır.
MISSING_INTEGRATIONS: dict[str, str] = {
    "lead_research": "Canlı işletme kaynağı (SerpAPI/izinli CSV) bu görev için bağlı değil",
    "sales_strategy": "Gerçek CRM dönüşüm verisi yok",
    "tech_analysis": "Hedef işletmelerin web siteleri canlı taranmadı (Playwright/Firecrawl bağlı değil)",
    "proposal": "Onaylı fiyat ve kapsam kataloğu dışında veri kullanılmadı",
    "pricing": "Gerçek maliyet kayıtları ve pazar fiyat verisi yok",
    "campaign": "Rakip ve sosyal medya verisi canlı toplanmadı",
    "content": "Marka kılavuzu ve geçmiş içerik verisi yok",
    "support": "Gerçek müşteri talebi kaydı yok",
    "freelance_research": "Canlı ilan kaynağı bağlı değil",
}


class MemoryLine(str):
    """Etiketli hafıza satırı. Metin olarak "etiket içerik" görünür; sağlayıcılar yapılandırılmış alanları kullanır,
    böylece model çıktısı içindeki sahte etiketler gerçek etiketten ayrı kalır."""

    label: str
    kind: str
    content: str

    def __new__(cls, label: str, kind: str, content: str) -> "MemoryLine":
        line = super().__new__(cls, f"{label} {content}")
        line.label, line.kind, line.content = label, kind, content
        return line

    def as_object(self) -> dict[str, str]:
        return {"label": self.label, "kind": self.kind, "content": self.content}


@dataclass(frozen=True)
class AgentRequest:
    employee_name: str
    role: str
    department: str
    skill: str
    system_prompt: str
    goal: str
    instruction: str
    inputs: tuple[str, ...] = ()
    model_preference: str | None = None  # "sağlayıcı:model"; yalnız geçit sağlayıcısı kullanır
    memories: tuple[str, ...] = ()  # Faz 6: etiketli çalışan hafızası satırları (MemoryLine)
    tools: tuple[Mapping[str, str], ...] = ()  # Faz 9: çalışanın isteyebileceği araçlar (id, title, access, args)
    data_context: tuple[Mapping[str, str], ...] = ()  # Faz 3: şirketin kayıtlı dahili verisi ({tool, summary, count})


@dataclass(frozen=True)
class HelpRequest:
    department: str
    question: str


@dataclass(frozen=True)
class ToolRequest:
    """Ajanın istediği araç; yetki, sınır ve onay denetimi workforce tarafında yapılır."""
    tool: str
    arguments: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class AgentResult:
    status: str  # ok | error
    text: str
    source: str  # MOCK | EVREN | ...
    total_tokens: int | None = None
    help_requests: tuple[HelpRequest, ...] = field(default_factory=tuple)
    tool_requests: tuple[ToolRequest, ...] = field(default_factory=tuple)  # Faz 9; MOCK asla araç istemez


class AgentProvider(Protocol):
    name: str
    model: str
    reserve_tokens: int

    def run(self, request: AgentRequest) -> AgentResult: ...


@dataclass
class Reservation:
    """Bir ajan çağrısı için atomik rezervasyonun sonucu.

    `refusal` doluysa çağrı yapılmaz. `record` yalnız çağrıyı yapan sağlayıcıya aittir
    ve B aşamasında doldurulup C aşamasında muhasebeye aktarılır.
    """
    provider: str
    model: str
    tokens: int
    refusal: str | None = None
    trial: bool = False
    retry_at: datetime | None = None  # devre kesici açıksa yeniden denemenin en erken zamanı
    transient: bool = False  # çağrı öncesi geçici ret (devre kesici/kota/eşzamanlılık): yeniden denenebilir
    record: object | None = None


@runtime_checkable
class ReservingProvider(AgentProvider, Protocol):
    """Seçim, kota ve devre kesici denetimini rezervasyon işleminde yapan sağlayıcı.

    `select` yalnız okur; `commit` bütün sınır denetimleri geçildikten sonra yazar;
    `run_reserved` işlem dışında çağrı yapar; `settle` sonucu aynı kilit altında işler.
    """

    def select(self, db: "Session", request: AgentRequest, company_id: int, task_id: int) -> Reservation: ...

    def commit(self, db: "Session", reservation: Reservation, task_id: int, employee_id: int | None = None) -> None: ...

    def run_reserved(self, request: AgentRequest, reservation: Reservation) -> AgentResult: ...

    def settle(self, db: "Session", reservation: Reservation, task_id: int) -> None: ...


@dataclass(frozen=True)
class JsonResult:
    """Atlas planı/özeti gibi ajan dışı JSON çağrılarının sonucu."""
    status: str  # ok | error
    text: str | None
    total_tokens: int | None
    source: str


@runtime_checkable
class JsonProvider(Protocol):
    """Atlas planlama ve sentez çağrıları için aynı üç aşamalı rezervasyon deseni."""

    def reserve_json(self, db: "Session", company_id: int, system: str, user: str, max_output_tokens: int,
                     preference: str | None) -> Reservation: ...

    def commit(self, db: "Session", reservation: Reservation, task_id: int, employee_id: int | None = None) -> None: ...

    def call_json(self, reservation: Reservation, system: str, user: str, max_output_tokens: int) -> JsonResult: ...

    def mark_invalid(self, reservation: Reservation, reason: str | None = None) -> None: ...

    def settle(self, db: "Session", reservation: Reservation, task_id: int) -> None: ...


class MockAgentProvider:
    """Model çağırmayan, token tüketmeyen, açıkça MOCK etiketli sağlayıcı."""

    name = "mock"
    model = "mock-deterministic"
    reserve_tokens = 0

    def run(self, request: AgentRequest) -> AgentResult:
        missing = MISSING_INTEGRATIONS.get(request.skill, "Bu görev için canlı veri kaynağı bağlı değil")
        lines = [
            f"[MOCK] {request.employee_name} ({request.role}, {request.department}) çalışma taslağı.",
            "Bu çıktı model çağrısı yapılmadan üretilmiş örnek bir iş planıdır; gerçek müşteri araştırması "
            "veya doğrulanmış veri içermez.",
            f"Görev: {request.instruction}",
            f"Eksik entegrasyon: {missing}.",
        ]
        if request.data_context:
            # Yalnız gerçek kayıtlar yazılır; işletme, fiyat veya müşteri uydurulmaz.
            records = sum(int(entry.get("count", "0") or 0) for entry in request.data_context)
            lines.append(f"Kullanılan kayıtlı veri: {records} kayıt (kaynaklar: "
                         + ", ".join(entry["tool"] for entry in request.data_context) + ")")
            lines.extend(entry["summary"] for entry in request.data_context)
        if request.inputs:
            lines.append("Kullanılan ekip raporları: " + "; ".join(item[:160] for item in request.inputs))
        if request.memories:
            lines.append(f"Kullanılan hafıza kaydı: {len(request.memories)}")
        lines.append("Önerilen sonraki adım: gerçek veri kaynağı bağlandığında bu taslak yeniden üretilmeli ve "
                     "patron onayı olmadan dış işlem yapılmamalı.")
        return AgentResult("ok", "\n".join(lines)[:4000], "MOCK", 0)


# --- Atlas planlaması ----------------------------------------------------------

@dataclass(frozen=True)
class PlannedStep:
    key: str
    department: str
    skill: str
    title: str
    instruction: str
    depends_on: tuple[str, ...] = ()


def _has(text: str, *words: str) -> bool:
    return any(word in text for word in words)


def mock_atlas_plan(goal: str) -> list[PlannedStep]:
    """Anahtar kelimeye dayalı, açıklanabilir ve deterministik MOCK plan."""
    text = goal.casefold()
    steps: list[PlannedStep] = []
    keys: set[str] = set()

    def add(step: PlannedStep) -> None:
        steps.append(step)
        keys.add(step.key)

    if _has(text, "müşteri", "satış", "sat", "araştır", "potansiyel", "crm"):
        add(PlannedStep("research", "Satış", "lead_research", "Müşteri araştırma planı",
                        "Hedef segment için potansiyel müşteri araştırma kriterlerini, kaynaklarını ve fırsat puanlama ölçütlerini hazırla."))
    if _has(text, "web", "site", "yazılım", "otomasyon", "asistan", "whatsapp", "randevu", "uygulama"):
        add(PlannedStep("tech", "Yazılım ve Ürün", "tech_analysis", "Teknik ihtiyaç analizi",
                        "Hedef işletmelerin olası teknik ihtiyaçlarını, otomasyon fırsatlarını ve proje kapsamını analiz et."))
    if _has(text, "kampanya", "pazarlama", "reklam", "sosyal medya", "marka", "rakip"):
        add(PlannedStep("campaign", "Pazarlama", "campaign", "Kampanya önerisi",
                        "Hedef segment için kampanya ve mesajlaşma önerisi hazırla.", tuple(k for k in ("research",) if k in keys)))
    if _has(text, "teklif", "sat"):
        add(PlannedStep("proposal", "Pazarlama", "proposal", "Teklif taslağı",
                        "Araştırma ve teknik analize dayanarak hizmet teklif metni taslağı hazırla.",
                        tuple(k for k in ("research", "tech") if k in keys)))
    if _has(text, "fiyat", "teklif", "maliyet", "bütçe", "gelir"):
        add(PlannedStep("pricing", "Finans", "pricing", "Fiyatlandırma",
                        "Hizmet paketleri için maliyet ve fiyat önerisi hazırla.",
                        tuple(k for k in ("tech", "research") if k in keys)))
    if _has(text, "destek", "şikayet", "talep", "memnuniyet"):
        add(PlannedStep("support", "Müşteri Hizmetleri", "support", "Talep sınıflandırma",
                        "Müşteri taleplerinin sınıflandırma ve yanıt taslağı yaklaşımını hazırla."))
    if _has(text, "freelance", "ilan", "iş fırsat", "başvuru"):
        add(PlannedStep("freelance", "İş ve Freelance Fırsatları", "freelance_research", "Fırsat araştırması",
                        "Uygun freelance ve iş fırsatlarını değerlendirme ölçütlerini hazırla."))
    if not steps:
        add(PlannedStep("research", "Satış", "lead_research", "Ön araştırma",
                        "Hedefin kapsamını ve gereken bilgileri belirleyen ön araştırma planı hazırla."))
    return steps
