"""Yönetici özeti ve iletişim taslağı metinleri (Faz 11).

Yalnız raporlara ve taslaklara girer; model metni ÜRETİLEN SİTEYE ASLA girmez. Varsayılan yol deterministiktir
(kaynak etiketi `MOCK`). Model katmanı isteğe bağlıdır: `provider(system, user)` ham JSON metni (ve sağlayıcı adı)
döndüren, enjekte edilebilir bir çağrıdır. Yanıt katı pydantic şemasıyla (extra=forbid, uzunluk sınırları) doğrulanır,
`format_summary` gibi tek satıra indirilip markdown işaretleri etkisizleştirilir ve girdide olmayan URL/e-posta/sayı
içeriyorsa reddedilip deterministik metne dönülür. Modele yalnız sabit bulgu başlıkları ve sayılar verilir (sayfadan
alınan kanıt metni verilmez; istem enjeksiyonu yüzeyi küçüktür).
"""

import json
import re
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.site_audit import clean

TextProvider = Callable[[str, str], tuple[str, str] | None]

OPT_OUT_LINE = ("Bu mesajı almak istemiyorsanız 'İSTEMİYORUM' yazarak yanıtlayın; iletişim bilgileriniz "
                "listemizden çıkarılacak ve size tekrar yazılmayacaktır.")
SENDER_PLACEHOLDER = "[Gönderen: ad soyad, şirket ve iletişim bilgisi gönderimden önce buraya eklenecek]"

SUMMARY_SYSTEM = (
    "Sen bir web sitesi denetim özeti yazarısın. YALNIZ verilen JSON'daki sayıları ve bulgu başlıklarını kullan. "
    "Fiyat, saat, yorum, müşteri sayısı veya veride olmayan hiçbir olgu yazma. Türkçe yaz. "
    'Yanıt yalnız şu JSON: {"summary": "<en çok 900 karakter>", "risks": ["<en çok 3 kısa madde>"]}'
)
OUTREACH_SYSTEM = (
    "Sen nazik bir iletişim taslağı yazarısın. YALNIZ verilen JSON'daki bulgu başlıklarını ve sayıları kullan; "
    "fiyat, indirim, garanti, tarih veya veride olmayan hiçbir iddia yazma; URL, e-posta veya telefon yazma. "
    'Türkçe yaz. Yanıt yalnız şu JSON: {"subject": "<en çok 120 karakter>", "body": "<en çok 900 karakter>"}'
)


class SummaryModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=1, max_length=900, pattern=r"\S")
    risks: list[str] = Field(default_factory=list, max_length=3)


class OutreachModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: str = Field(min_length=1, max_length=120, pattern=r"\S")
    body: str = Field(min_length=1, max_length=900, pattern=r"\S")


def neutralise(text: str, limit: int) -> str:
    """Model metnini tek satıra indirir; markdown/HTML işaretlerini etkisizleştirir (format_summary ile aynı yaklaşım)."""
    flat = " ".join(clean(text, limit * 2).split()).lstrip("#>-+= ").strip()
    flat = re.sub(r"([\\*_`~\[\]>|#<])", r"\\\1", flat)
    return flat[:limit]


def _grounded(text: str, payload: str) -> bool:
    """Modelin girdide olmayan URL, e-posta veya sayı eklemediğini denetler."""
    if re.search(r"https?://|www\.|@\S+\.\S+|\b\d{7,}\b", text, re.IGNORECASE):
        return False
    # Çıplak alan adları/yollar (evil.com/x, bit.ly/abc, site.com.tr/teklif) ve şema: biçimleri (javascript:, data:, mailto:)
    if re.search(r"\b[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.(?:[a-z]{2,24})(?:/\S*)?\b(?<!\d)", re.sub(r"\d+\.\d+", "", text), re.IGNORECASE):
        return False
    if re.search(r"\b[a-z][a-z0-9+.\-]{1,15}:(?=\S)", text, re.IGNORECASE) or re.search(r"[^\W\d_]/[^\W\d_]", text):
        return False
    allowed = set(re.findall(r"\d+", payload))
    return all(number in allowed for number in re.findall(r"\d+", text))


def _payload(name: str, score: int | None, findings: list[dict[str, object]]) -> dict[str, object]:
    counts = {level: sum(1 for item in findings if item.get("severity") == level) for level in ("high", "medium", "low")}
    return {"isletme": clean(name, 80), "kalite_puani_100": score, "bulgu_sayilari": counts,
            "bulgu_basliklari": [clean(item.get("title"), 100) for item in findings[:8]]}


def _call(provider: TextProvider | None, system: str, user: str) -> tuple[str, str] | None:
    if provider is None:
        return None
    try:
        return provider(system, user)
    except Exception:  # sağlayıcı hatası ayrıntısı loglanmaz; deterministik metne dönülür
        return None


def executive_summary(name: str, score: int | None, findings: list[dict[str, object]],
                      provider: TextProvider | None = None) -> tuple[str, str]:
    """(metin, kaynak). Kaynak: sağlayıcı adı (büyük harf) veya `MOCK` (deterministik şablon)."""
    payload = _payload(name, score, findings)
    user = json.dumps(payload, ensure_ascii=False)
    raw = _call(provider, SUMMARY_SYSTEM, user)
    if raw is not None:
        try:
            parsed = SummaryModel.model_validate_json(raw[0])
        except ValidationError:
            parsed = None
        if parsed is not None and _grounded(" ".join([parsed.summary, *parsed.risks]), user):
            lines = [neutralise(parsed.summary, 900)] + [f"Risk: {neutralise(item, 200)}" for item in parsed.risks]
            return " ".join(lines), re.sub(r"[^A-Z0-9_\-]", "", raw[1].upper())[:24] or "PROVIDER"
    counts = payload["bulgu_sayilari"]
    assert isinstance(counts, dict)
    top = "; ".join(str(title) for title in payload["bulgu_basliklari"][:3])  # type: ignore[index]
    text = (f"{payload['isletme']} web sitesi denetimi: kalite puanı {score if score is not None else '-'}/100. "
            f"{counts['high']} yüksek, {counts['medium']} orta, {counts['low']} düşük öncelikli bulgu."
            + (f" Öne çıkanlar: {top}." if top else "")
            + " Yenileme taslağı yalnız sayfada bulunan bilgilerle hazırlanmıştır; eksik bilgiler işaretlidir.")
    return text, "MOCK"


def outreach_text(name: str, score: int | None, findings: list[dict[str, object]], channel: Literal["email", "whatsapp"],
                  provider: TextProvider | None = None) -> tuple[str, str, str, str]:
    """(konu, gövde, kaynak, opt_out_satırı). Gövde her zaman gönderen yer tutucusu ve çıkış satırı içerir."""
    payload = _payload(name, score, findings)
    user = json.dumps({**payload, "kanal": channel}, ensure_ascii=False)
    subject = body = None
    source = "MOCK"
    raw = _call(provider, OUTREACH_SYSTEM, user)
    if raw is not None:
        try:
            parsed = OutreachModel.model_validate_json(raw[0])
        except ValidationError:
            parsed = None
        if parsed is not None and _grounded(parsed.subject + " " + parsed.body, user):
            subject, body = neutralise(parsed.subject, 120), neutralise(parsed.body, 900)
            source = re.sub(r"[^A-Z0-9_\-]", "", raw[1].upper())[:24] or "PROVIDER"
    if subject is None or body is None:
        shown = [str(title) for title in payload["bulgu_basliklari"][:2]]  # type: ignore[index]
        body = (f"Merhaba, {payload['isletme']} web sitesini herkese açık sayfası üzerinden inceledik"
                + (f"; öne çıkan gözlemler: {'; '.join(shown)}." if shown else ".")
                + " Sitenizdeki bilgilerle hazırladığımız bir yenileme taslağını isterseniz paylaşmaktan memnuniyet duyarız "
                  "(taslak henüz yayımlanmadı).")
        subject = f"{payload['isletme']} için web sitesi inceleme notları"
    sender = SENDER_PLACEHOLDER
    full = f"{body}\n\n{sender}\n\n{OPT_OUT_LINE}"
    return subject[:200], full[:4000], source, OPT_OUT_LINE
