"""Ortaklık komisyonu ve vaka çalışması metin şablonları (P1).

Bu modül yalnız metin üretir: otomatik mesaj gönderimi yoktur, tüm taslaklar
patron onayına bekler. Vaka çalışmasında doğrulanmamış sayılar gerçek müşteri
verisi olarak gösterilmez; UGC görselleri gerçek yorum gibi sunulamaz.
"""

from __future__ import annotations

from typing import Any

COMMISSION_MIN_KURUS = 200_000
COMMISSION_MAX_KURUS = 500_000
OPT_OUT_LINE = "İlgilenmiyorsanız belirtmeniz yeterli; tekrar yazmayacağım."

PARTNER_TYPES: dict[str, dict[str, Any]] = {
    "muhasebe": {
        "label": "Muhasebe bürosu",
        "angle": "Müşterilerinin randevu ve iletişim akışını tamamlayan dijital hizmet",
        "default_kurus": 300_000,
    },
    "tedarikci": {
        "label": "Salon tedarikçisi",
        "angle": "Salonların kaçırılan mesajlarını geri kazandıran tamamlayıcı hizmet",
        "default_kurus": 300_000,
    },
    "matbaa": {
        "label": "Matbaa / tasarım ajansı",
        "angle": "Mevcut tasarım müşterilerine web sitesi ve otomasyon satışı",
        "default_kurus": 250_000,
    },
}

CASE_METRICS = (
    ("response_time", "İlk yanıt süresi"),
    ("missed_dm", "Kaçırılan DM / mesaj"),
    ("appointment_requests", "Gelen randevu talebi"),
)


def format_kurus(amount_kurus: int) -> str:
    return f"{amount_kurus // 100:,}".replace(",", ".") + " ₺"


def _clean(value: object, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def validate_commission(amount_kurus: int) -> int:
    if type(amount_kurus) is not int or not (
        COMMISSION_MIN_KURUS <= amount_kurus <= COMMISSION_MAX_KURUS
    ):
        raise ValueError(
            f"Komisyon {format_kurus(COMMISSION_MIN_KURUS)}–{format_kurus(COMMISSION_MAX_KURUS)} "
            "aralığında olmalı"
        )
    return amount_kurus


def build_partner_message(
    business_name: str, partner_type: str, commission_kurus: int,
) -> dict[str, Any]:
    """Kapatan müşteri başına komisyon öneren kısa, doğrulanabilir iş birliği metni."""
    partner = PARTNER_TYPES.get(partner_type)
    if partner is None:
        raise ValueError(f"bilinmeyen ortaklık türü: {partner_type}")
    amount = validate_commission(commission_kurus)
    name = _clean(business_name, 100) or "Merhaba"
    lines = [
        f"Merhaba {name},",
        "",
        f"ButikAI olarak {str(partner['angle'])} sunuyoruz: mobil site, "
        "WhatsApp ile randevu akışı ve gerekirse sosyal içerik otomasyonu.",
        "",
        f"Sizden gelen işletme paket satın aldığında kapatan müşteri başına "
        f"{format_kurus(amount)} komisyon ödüyoruz. Ödeme yalnızca satış "
        "tamamlandıktan sonra yapılır; taahhüt veya ön ödeme istenmez.",
        "",
        "İsterseniz birlikte hangi müşterilerinize uygun olduğunu konuşalım. "
        "ButikAI · butikai.online",
        "",
        OPT_OUT_LINE,
    ]
    return {
        "subject": f"{str(partner['label'])} iş birliği önerisi · ButikAI",
        "body": "\n".join(lines),
        "commission_kurus": amount,
    }


def case_study_skeleton() -> dict[str, Any]:
    return {
        "title": "Örnek vaka başlığı",
        "sector": "Örn. kuaför / pilates / diş kliniği",
        "metrics": {key: label for key, label in CASE_METRICS},
        "evidence_note": "Örn. randevu defteri ekran görüntüsü, tarih aralığı",
        "verified": False,
        "customer_permission": False,
    }


def build_case_study(
    title: str = "",
    sector: str = "",
    before: dict[str, str] | None = None,
    after: dict[str, str] | None = None,
    evidence_note: str = "",
    verified: bool = False,
    customer_permission: bool = False,
) -> dict[str, Any]:
    """Tek sayfalık vaka metni. Kanıt veya izin yoksa sayıları gizler ve örnek etiketler."""
    before = before or {}
    after = after or {}
    show_numbers = verified and customer_permission
    lines = [
        "BUTIKAI · VAKA ÇALIŞMASI",
        "",
        f"Başlık: {_clean(title, 120) or 'Vaka çalışması'}",
        f"Sektör: {_clean(sector, 80) or 'Belirtilmedi'}",
        "Durum: " + (
            "DOĞRULANMIŞ MÜŞTERİ VERİSİ"
            if show_numbers else "ÖRNEK ŞABLON — GERÇEK MÜŞTERİ VERİSİ DEĞİL"
        ),
        "",
        "Önce / Sonra",
    ]
    missing: list[str] = []
    for key, label in CASE_METRICS:
        first = _clean(before.get(key), 160)
        last = _clean(after.get(key), 160)
        if show_numbers:
            if not first or not last:
                missing.append(label)
            lines.append(f"- {label}: {first or '—'} → {last or '—'}")
        else:
            lines.append(f"- {label}: — → — (gerçek veri girilmedi)")
    lines.extend([
        "",
        f"Kanıt: {_clean(evidence_note, 300) or ('—' if show_numbers else 'belirtilmedi')}",
        f"Müşteri izni: {'var' if customer_permission else 'yok — isim ve logo kullanılamaz'}",
        "",
        "UGC görselleri yalnızca 'örnek tanıtım' etiketiyle kullanılır; gerçek müşteri "
        "yorumu veya deneyimi olarak sunulamaz. Doğrulanmamış sayı yayımlanmaz.",
        "",
        "ButikAI · butikai.online",
    ])
    return {
        "document": "\n".join(lines),
        "is_example": not show_numbers,
        "missing_metrics": missing,
    }
