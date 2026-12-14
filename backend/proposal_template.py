"""Tek sayfalık teklif şablonu ve kapora tutarı (SITE-LEADS-01 / P0-4).

Fiyatlar `public-site/src/config/pricing.ts` ile aynı kaynaktır; test bu eşitliği
korur. Belge yalnız metin üretir; ödeme kaydı yalnızca doğrulanmış referansla yazılır.
"""

from __future__ import annotations

from typing import Any

PLANS: dict[str, dict[str, Any]] = {
    "vitrin": {
        "name": "Vitrin",
        "setup_kurus": 1_490_000,
        "monthly_kurus": 99_000,
        "delivery": "7 iş günü",
        "scope": "5 sayfalık mobil uyumlu site, sektöre özel tasarım, iletişim formu ve WhatsApp butonu, temel SEO ve Google Haritalar, alan adı ve barındırma bakımda dahil, 1 revizyon turu.",
    },
    "randevu": {
        "name": "Randevu",
        "setup_kurus": 2_990_000,
        "monthly_kurus": 240_000,
        "delivery": "10 iş günü",
        "scope": "Vitrin paketindeki her şey, 7/24 WhatsApp temsilcisi, randevu defteri ve otomatik hatırlatma, kaçırılan mesajı geri kazanma, Google yorum daveti, aylık performans özeti, 2 revizyon turu.",
    },
    "otomasyon": {
        "name": "Otomasyon",
        "setup_kurus": 4_990_000,
        "monthly_kurus": 490_000,
        "delivery": "15 iş günü",
        "scope": "Randevu paketindeki her şey, Instagram DM otomasyonu, CRM ve tek müşteri kaydı, ayda 4 içerik (Reels / kart), aylık rapor ve strateji görüşmesi, öncelikli destek, 3 revizyon turu.",
    },
}

AUDIT_FEE_KURUS = 390_000


def format_kurus(amount_kurus: int) -> str:
    """Kuruşu Türkçe gösterimde ₺ tutarına çevirir (1.490.000 → 14.900)."""
    return f"{amount_kurus // 100:,}".replace(",", ".") + " ₺"


def build_proposal(
    plan_id: str,
    company_name: str = "İşletmeniz",
    scope: str = "",
    audit_paid: bool = False,
) -> dict[str, Any]:
    """Tek sayfalık teklif metnini, kapsamı ve kapora tutarını üretir."""
    plan = PLANS.get(plan_id)
    if plan is None:
        raise ValueError(f"bilinmeyen paket: {plan_id}")
    price = plan["setup_kurus"] - AUDIT_FEE_KURUS if audit_paid else plan["setup_kurus"]
    if price <= 0:
        raise ValueError("teklif tutarı sıfır olamaz")
    clean_name = " ".join(str(company_name).split())[:120] or "İşletmeniz"
    clean_scope = " ".join(str(scope).split())[:2000] if scope else plan["scope"]
    audit_line = (
        f"AI Hazırlık Denetimi ({format_kurus(AUDIT_FEE_KURUS)}) kurulum tutarından düşüldü.\n"
        if audit_paid else ""
    )
    usage_line = ""
    if plan_id in {"randevu", "otomasyon"}:
        usage_line = (
            "WhatsApp: numara başına ayda 1.000 servis mesajı dahildir (Meta, 1 Ekim 2026);\n"
            "üstü kullanım gerçek maliyet + %15 operasyon tamponuyla aylık tek satır faturalanır."
        )
    document = "\n".join([
        "BUTIKAI · TEKLİF",
        "",
        f"İşletme: {clean_name}",
        f"Paket: {plan['name']}",
        f"Kapsam: {clean_scope}",
        f"Teslim: {plan['delivery']} (içerik ve onay bizdeyse)",
        "",
        f"Kurulum (KDV hariç): {format_kurus(price)}",
        f"Aylık bakım (KDV hariç, taahhütsüz): {format_kurus(plan['monthly_kurus'])}/ay",
        *([usage_line] if usage_line else []),
        f"Başlangıç kapora (%50): {format_kurus(price // 2)}",
        f"Teslimde kalan (%50): {format_kurus(price - price // 2)}",
        audit_line.rstrip(),
        "",
        "Koşullar: Kurulumun %50'si başlangıçta, %50'si teslimde ödenir. Aylık bakımda",
        "taahhüt yoktur; istenen ay bırakılabilir. Teslimden sonra 14 gün boyunca hata",
        "düzeltmeleri ücretsizdir. Alan adı ve kaynak kod işletmeye aittir.",
        "KVKK: Form ve konuşma verileri yalnızca hizmet için kullanılır, açık rıza olmadan",
        "üçüncü taraflarla paylaşılmaz; veri silme talebi butikai.online/data-deletion",
        "adresinden iletilir.",
        "",
        "ButikAI · butikai.online",
    ])
    return {
        "plan": plan_id,
        "scope": clean_scope,
        "setup_kurus": price,
        "monthly_kurus": plan["monthly_kurus"],
        "deposit_kurus": price // 2,
        "document": document,
    }
