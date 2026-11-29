from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Service:
    code: str
    name: str
    scope: str
    minimum_kurus: int


SERVICES = (
    Service("menu", "Dijital menü", "Mobil menü, QR kod ve tek içerik revizyonu", 500_000),
    Service("site", "Kurumsal web sitesi", "Mobil tanıtım sayfası, iletişim bilgileri ve tek tasarım revizyonu", 900_000),
    Service("seo", "Teknik SEO iyileştirmesi", "Sayfa başlığı, açıklama ve mobil görünüm kontrolleri", 350_000),
)


def catalog() -> list[dict[str, object]]:
    return [asdict(service) for service in SERVICES]


def recommend(business: dict[str, object]) -> Service:
    category = str(business.get("category", "")).lower()
    if any(word in category for word in ("kafe", "restoran", "restaurant")):
        return SERVICES[0]
    return SERVICES[2] if business.get("website") else SERVICES[1]


def suggestion(business: dict[str, object], source: str) -> tuple[str, int]:
    """Mevcut hizmet kataloğundan teklif kapsamı ve asgari fiyat (kuruş) üretir; patron incelemesine tabidir."""
    service = recommend(business)
    scope = (
        f"{business['name']} için {service.name}. Kapsam: {service.scope}. "
        f"Kaynak: {source}. Fırsat puanı: {business['score']}/100. "
        "Kapsam ve fiyat patron incelemesine tabidir."
    )
    return scope, service.minimum_kurus
