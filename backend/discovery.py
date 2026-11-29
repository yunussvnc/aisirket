import csv
import io
import re
import unicodedata
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Literal

import httpx
from pydantic import BaseModel, Field, HttpUrl, ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.models import Business



class Listing(BaseModel):
    name: str = Field(min_length=1, max_length=200, pattern=r"\S")
    category: str = Field(max_length=120)
    city: str = Field(min_length=1, max_length=120, pattern=r"\S")
    district: str = Field(default="", max_length=120)
    address: str = Field(default="", max_length=300)
    phone: str = Field(default="", max_length=40)
    website: HttpUrl | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    reviews_count: int | None = Field(default=None, ge=0)
    external_id: str | None = Field(default=None, max_length=200)
    source_url: HttpUrl | None = None


def normalized(value: str) -> str:
    folded = unicodedata.normalize("NFKC", value).casefold().replace("ı", "i").replace("\u0307", "")
    return " ".join(re.findall(r"\w+", folded))


def phone_key(value: str) -> str | None:
    digits = "".join(re.findall(r"[0-9]", value))
    if len(digits) == 12 and digits.startswith("90"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if len(digits) == 10 else None


def findings(listing: Listing) -> tuple[list[dict[str, object]], int]:
    items: list[dict[str, object]] = []
    if listing.website is None:
        items.append({"code": "website_unverified", "evidence": "Kaynakta web adresi yok", "points": 20,
                      "verification": "unverified", "confidence": "low"})
    elif listing.website.scheme == "http":
        items.append({"code": "http_listed", "evidence": str(listing.website), "points": 15,
                      "verification": "source_only", "confidence": "medium"})
    if listing.reviews_count is not None and listing.reviews_count >= 20:
        items.append({"code": "review_activity", "evidence": listing.reviews_count, "points": 15,
                      "verification": "source_only", "confidence": "medium"})
    return items, min(100, sum(int(str(item["points"])) for item in items))


def save_listings(
    db: Session, company_id: int, source: Literal["manual", "csv", "mock", "serpapi"],
    listings: list[Listing],
) -> dict[str, int]:
    db.execute(text("SELECT pg_advisory_xact_lock(731523, :company_id)"), {"company_id": company_id})
    current = db.scalars(select(Business).where(Business.company_id == company_id)).all()
    ids = {(row.source, row.external_id) for row in current if row.external_id}
    phones = {(row.source == "mock", row.phone_key) for row in current if row.phone_key}
    addresses = {(row.source == "mock", row.address_key) for row in current if row.address_key}
    count = 0
    mock = source == "mock"
    for listing in listings:
        external = source, listing.external_id
        phone = phone_key(listing.phone)
        address = normalized(f"{listing.city} {listing.name} {listing.address}") if normalized(listing.address) else None
        if external in ids or (mock, phone) in phones or (mock, address) in addresses:
            continue
        if listing.external_id:
            ids.add((source, listing.external_id))
        if phone:
            phones.add((mock, phone))
        if address:
            addresses.add((mock, address))
        evidence, score = findings(listing)
        now = datetime.now(UTC)
        for item in evidence:
            item.update(source_url=str(listing.source_url) if listing.source_url else None,
                        observed_at=now.isoformat())
        data = listing.model_dump(mode="json")
        data.update(findings=evidence, score=score, verification="unverified",
                    lawful_processing="unreviewed", contact_permission="unknown")
        db.add(Business(company_id=company_id, source=source, external_id=listing.external_id,
                        phone_key=phone, address_key=address, data=data, collected_at=now))
        count += 1
    return {"imported": count, "duplicates": len(listings) - count}


def parse_csv(content: str) -> list[Listing]:
    reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")), strict=True)
    if not reader.fieldnames or not {"name", "category", "city"} <= set(reader.fieldnames):
        raise ValueError("CSV sütunları name, category ve city içermeli")
    listings: list[Listing] = []
    for row in reader:
        if len(listings) >= 200 or None in row:
            raise ValueError("CSV en fazla 200 geçerli satır içermeli")
        listings.append(Listing.model_validate({key: value for key, value in row.items() if value}))
    return listings


def mock_listing(city: str, category: str) -> Listing:
    return Listing(name="[MOCK] Örnek İşletme", city=city, category=category,
                   external_id=f"{normalized(city)}:{normalized(category)}"[:200], reviews_count=23)


def search_serpapi(client: httpx.Client, api_key: str, city: str, category: str) -> list[Listing]:
    response = client.get("https://serpapi.com/search.json", params={
        "engine": "google_maps", "type": "search", "q": f"{category} {city}, Türkiye",
        "hl": "tr", "api_key": api_key,
    })
    response.raise_for_status()
    return parse_serpapi_maps(response.json(), city, category)


def parse_serpapi_maps(payload: object, city: str, category: str) -> list[Listing]:
    """SerpAPI google_maps yanıtını doğrular; geçersiz kayıtları atar, hiçbir alanı uydurmaz."""
    if not isinstance(payload, dict) or payload.get("error"):
        raise ValueError("SerpAPI yanıtı geçersiz")
    records = payload.get("local_results", [])
    if not isinstance(records, list):
        raise ValueError("SerpAPI işletme listesi geçersiz")
    listings: list[Listing] = []
    for record in records[:50]:
        if not isinstance(record, dict) or not record.get("title"):
            continue
        try:
            listings.append(Listing(
                name=record["title"], category=record.get("type") or category, city=city,
                address=record.get("address") or "", phone=record.get("phone") or "",
                website=record.get("website"), rating=record.get("rating"),
                reviews_count=record.get("reviews"), external_id=record.get("place_id") or record.get("data_id"),
                source_url=HttpUrl("https://serpapi.com/google-maps-api"),
            ))
        except ValidationError:
            continue
    return listings


class PageSignals(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = False
        self.viewport = False
        self.description = False
        self.images_without_alt = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "title":
            self.title = True
        if tag == "meta" and attributes.get("content"):
            name = (attributes.get("name") or "").lower()
            self.viewport |= name == "viewport"
            self.description |= name == "description"
        if tag == "img" and "alt" not in attributes:
            self.images_without_alt += 1


def inspect_html(html: str) -> list[dict[str, object]]:
    parser = PageSignals()
    parser.feed(html)
    parser.close()
    signals = [
        ("page_title_missing", "HTML anlık görüntüsünde title etiketi yok", not parser.title, 10),
        ("viewport_missing", "HTML anlık görüntüsünde viewport tanımı yok", not parser.viewport, 15),
        ("description_missing", "HTML anlık görüntüsünde meta description yok", not parser.description, 10),
        ("alt_missing", f"Alt metin alanı eksik görsel sayısı: {parser.images_without_alt}",
         parser.images_without_alt > 0, 10),
    ]
    return [
        {"code": code, "evidence": evidence, "points": points,
         "verification": "provided_snapshot", "confidence": "medium"}
        for code, evidence, present, points in signals if present
    ]
