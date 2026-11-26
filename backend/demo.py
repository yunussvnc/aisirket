from html import escape
from io import BytesIO
from typing import Literal
from zipfile import ZIP_DEFLATED, ZipFile

DemoTemplate = Literal["restaurant", "barber", "beauty"]
TEMPLATES: dict[DemoTemplate, tuple[str, str, str]] = {
    "restaurant": ("Dijital menü", "Örnek menü başlıkları", "#9b3b28"),
    "barber": ("Berber hizmetleri", "Örnek bakım seçenekleri", "#254b6a"),
    "beauty": ("Güzellik hizmetleri", "Örnek uygulama seçenekleri", "#783f61"),
}


def render_demo(name: str, city: str, template: DemoTemplate) -> str:
    heading, detail, accent = TEMPLATES[template]
    return f"""<!doctype html>
<html lang="tr">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(name)} | {heading}</title>
<style>
body{{margin:0;background:#f7f5f1;color:#242520;font:1rem system-ui,sans-serif}}
header{{background:{accent};color:white;padding:3rem max(1rem,calc((100% - 52rem)/2))}}
main{{max-width:52rem;margin:auto;padding:1.25rem}}
h1{{font-size:clamp(2rem,8vw,4rem);overflow-wrap:anywhere}}
section{{background:white;border-radius:1rem;padding:1.25rem}}
</style>
<header><p>İşletme demo taslağı · {escape(city)}</p><h1>{escape(name)}</h1></header>
<main><section><h2>{heading}</h2><p>{detail}</p>
<p>Hizmet, fiyat ve iletişim içeriği işletme onayından sonra eklenir.</p>
</section></main>
</html>"""


def zip_demo(html: str) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("index.html", html)
    return buffer.getvalue()
