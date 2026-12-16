#!/usr/bin/env node
/**
 * Yorum Asistanı SEO sayfa üreticisi.
 *
 * `src/config/review-seo.json` içindeki 10 sektör × 4 şablon = 40 statik HTML sayfası
 * `public/seo/yorum-asistani/` altına yazılır. Sayfalar Next.js `public/` klasöründen
 * doğrudan sunulur ve ana siteye CTA verir.
 *
 * NOT: Bu sayfalar içerik iskeletidir. Örnek yorum ve cevaplar kurgudur; gerçek müşteri
 * yorumu değildir. Yayına almadan önce her sayfa gerçek sektör içeriğiyle değiştirilmeli
 * veya genişletilmelidir (bkz. README).
 *
 * Kullanım: node scripts/generate-seo.js
 */

"use strict";

const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.resolve(__dirname, "..");
const DATA = JSON.parse(fs.readFileSync(path.join(ROOT, "src/config/review-seo.json"), "utf8"));
const OUT_DIR = path.join(ROOT, "public/seo/yorum-asistani");
const SITE = (process.env.PUBLIC_SITE_URL || "https://butikai.online").replace(/\/$/, "");

function esc(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function stars(rating) {
  const n = Math.max(0, Math.min(5, Number(rating) || 0));
  return "★".repeat(n) + "☆".repeat(5 - n);
}

function pageTitle(sector, template) {
  return `${sector.name} ${template.name} Cevapları — Örnek Taslaklar | ButikAI Yorum Asistanı`;
}

function pageDescription(sector, template) {
  const text =
    `${sector.name} için ${template.channel} yorumlarına marka sesinizle 40–90 kelimelik nazik cevap taslakları. ` +
    `Örnek yorum, hazır cevap ve ipuçları. Yorumlarınız saklanmaz. Ücretsiz deneyin.`;
  return text.length > 158 ? `${text.slice(0, 155).trimEnd()}…` : text;
}

const CSS = `
:root{--bg:#0d0b0a;--panel:#15110f;--ink:#f4efe8;--soft:rgba(244,239,232,.74);--faint:rgba(244,239,232,.56);--line:rgba(244,239,232,.14);--accent:#f0a57a}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,"Figtree",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:860px;margin:0 auto;padding:0 20px}
header.site{border-bottom:1px solid var(--line);padding:16px 0}
header.site .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{font-weight:700;font-size:18px;color:var(--ink);letter-spacing:.01em}
.brand span{color:var(--accent)}
.crumb{font-size:13px;color:var(--faint)}
.crumb a{color:var(--soft)}
main{padding:36px 0 48px}
.eyebrow{font-size:11px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--accent);margin:0 0 12px}
h1{font-size:clamp(1.9rem,4.6vw,2.9rem);line-height:1.1;margin:0 0 14px;font-weight:650}
h2{font-size:1.35rem;margin:34px 0 12px;font-weight:600}
p.lead{color:var(--soft);max-width:66ch;margin:0 0 10px}
.card{background:rgba(255,255,255,.035);border:1px solid var(--line);border-radius:14px;padding:20px;margin:14px 0}
.card .meta{display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:12px;color:var(--faint);margin-bottom:8px}
.stars{color:var(--accent);letter-spacing:.08em}
.card p{margin:0;color:var(--ink)}
.card.reply{background:rgba(240,165,122,.07);border-color:rgba(240,165,122,.32)}
.card.reply .label{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin-bottom:8px}
ul.tips{margin:10px 0 0;padding:0;list-style:none}
ul.tips li{position:relative;padding-left:18px;margin:8px 0;color:var(--soft);font-size:15px}
ul.tips li:before{content:"";position:absolute;left:2px;top:.62em;width:6px;height:6px;border-radius:50%;background:var(--accent)}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin:26px 0 8px}
.btn{display:inline-block;padding:12px 18px;border-radius:14px;font-weight:650;font-size:14px;border:1px solid transparent}
.btn.primary{background:var(--accent);color:#1a120c}
.btn.primary:hover{text-decoration:none;background:#f6bf9c}
.btn.ghost{border-color:var(--line);color:var(--ink)}
.btn.ghost:hover{text-decoration:none;border-color:var(--accent)}
.links{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.links a{font-size:13px;border:1px solid var(--line);border-radius:14px;padding:6px 12px;color:var(--soft)}
.links a:hover{border-color:var(--accent);color:var(--ink);text-decoration:none}
.note{font-size:12px;color:var(--faint);border-top:1px solid var(--line);margin-top:36px;padding-top:18px}
footer.site{border-top:1px solid var(--line);padding:22px 0;font-size:12px;color:var(--faint)}
footer.site .wrap{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between}
@media (max-width:900px){.wrap{padding:0 16px}main{padding:28px 0 40px}.card{padding:16px}}
@media (max-width:600px){h1{font-size:1.7rem}.cta{flex-direction:column}.btn{text-align:center}.card{padding:14px}}
`;

function renderPage(sector, template, siblings) {
  const slug = `${sector.slug}-${template.slug}`;
  const canonical = `${SITE}/seo/yorum-asistani/${slug}.html`;
  const title = pageTitle(sector, template);
  const description = pageDescription(sector, template);
  const sampleReply = `${sector.sampleReply} ${template.replyTail}`;
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "WebPage",
    name: title,
    description,
    url: canonical,
    inLanguage: "tr-TR",
    isPartOf: { "@type": "WebSite", name: "ButikAI", url: SITE },
    about: { "@type": "SoftwareApplication", name: "ButikAI Yorum Asistanı", url: `${SITE}/yorum-asistani` },
    publisher: { "@type": "Organization", name: "ButikAI", url: SITE },
  };
  const breadcrumb = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Ana Sayfa", item: `${SITE}/` },
      { "@type": "ListItem", position: 2, name: "Yorum Asistanı", item: `${SITE}/yorum-asistani` },
      { "@type": "ListItem", position: 3, name: `${sector.name} · ${template.name}`, item: canonical },
    ],
  };
  const otherTemplates = DATA.templates
    .filter((item) => item.slug !== template.slug)
    .map(
      (item) =>
        `<a href="/seo/yorum-asistani/${esc(sector.slug)}-${esc(item.slug)}.html">${esc(sector.name)} · ${esc(item.name)}</a>`,
    )
    .join("");
  const otherSectors = siblings
    .filter((item) => item.slug !== sector.slug)
    .slice(0, 5)
    .map(
      (item) =>
        `<a href="/seo/yorum-asistani/${esc(item.slug)}-${esc(template.slug)}.html">${esc(item.name)} · ${esc(template.name)}</a>`,
    )
    .join("");

  return `<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${esc(canonical)}">
<meta name="robots" content="index,follow">
<meta property="og:type" content="article">
<meta property="og:locale" content="tr_TR">
<meta property="og:site_name" content="ButikAI">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${esc(canonical)}">
<style>${CSS}</style>
<script type="application/ld+json">${JSON.stringify(jsonLd).replace(/</g, "\\u003c")}</script>
<script type="application/ld+json">${JSON.stringify(breadcrumb).replace(/</g, "\\u003c")}</script>
</head>
<body>
<header class="site"><div class="wrap"><a class="brand" href="/">Butik<span>AI</span></a><nav class="crumb" aria-label="Sayfa yolu"><a href="/">Ana Sayfa</a> / <a href="/yorum-asistani">Yorum Asistanı</a> / ${esc(sector.name)}</nav></div></header>
<main><div class="wrap">
<p class="eyebrow">ButikAI Yorum Asistanı · ${esc(template.name)}</p>
<h1>${esc(sector.name)} için ${esc(template.name.toLowerCase())} cevabı nasıl yazılır?</h1>
<p class="lead">${esc(template.intro)}</p>
<p class="lead">Aşağıdaki örnek, ${esc(sector.plural)} için ${esc(template.channel)} üzerinden gelen bir yorumu ve marka sesiyle yazılmış örnek cevabı gösterir.</p>

<h2>Örnek yorum ve cevap</h2>
<div class="card">
<div class="meta"><span>${esc(template.channel)} · örnek yorum</span><span class="stars" aria-label="${esc(template.rating)} yıldız">${stars(template.rating)}</span></div>
<p>${esc(sector.sampleReview)}</p>
</div>
<div class="card reply">
<div class="label">Örnek cevap taslağı</div>
<p>${esc(sampleReply)}</p>
</div>

<h2>${esc(sector.name)} yorumlarına cevap verirken dikkat edilecekler</h2>
<ul class="tips">
${template.tips.map((tip) => `<li>${esc(tip)}</li>`).join("\n")}
<li>Yanıtı her zaman yorumun diliyle aynı dilde yazın; 40–90 kelime çoğu durumda yeterlidir.</li>
<li>Yorum metinlerini saklamayın; yalnız taslak üretimi sırasında işleyin.</li>
</ul>

<div class="cta">
<a class="btn primary" href="/yorum-asistani#demo">Kendi yorumlarınızla ücretsiz deneyin</a>
<a class="btn ghost" href="/yorum-asistani#erken-erisim">Erken erişime katıl</a>
</div>

<h2>Aynı sektörde diğer kanallar</h2>
<div class="links">${otherTemplates}</div>
<h2>Diğer sektörlerde ${esc(template.name.toLowerCase())}</h2>
<div class="links">${otherSectors}<a href="/yorum-asistani">Tümünü görün</a></div>

<p class="note">Bu sayfa içerik iskeletidir; örnek yorum ve cevap kurgudur, gerçek bir müşteri yorumu değildir. Yayına almadan önce gerçek sektör içeriğiyle değiştirilmeli veya genişletilmelidir. Yorum metinleri Yorum Asistanı&apos;nda saklanmaz, loglanmaz ve analitiğe gönderilmez.</p>
</div></main>
<footer class="site"><div class="wrap"><span>© 2026 ButikAI</span><span><a href="/yorum-asistani">Yorum Asistanı</a> · <a href="/fiyatlar">Fiyatlar</a> · <a href="/contact">İletişim</a></span></div></footer>
</body>
</html>
`;
}

function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const manifest = [];
  for (const sector of DATA.sectors) {
    for (const template of DATA.templates) {
      const slug = `${sector.slug}-${template.slug}`;
      const html = renderPage(sector, template, DATA.sectors);
      fs.writeFileSync(path.join(OUT_DIR, `${slug}.html`), html, "utf8");
      manifest.push({
        slug,
        sector: sector.slug,
        template: template.slug,
        title: pageTitle(sector, template),
        url: `${SITE}/seo/yorum-asistani/${slug}.html`,
      });
    }
  }
  fs.writeFileSync(
    path.join(OUT_DIR, "index.json"),
    `${JSON.stringify({ generatedAt: new Date().toISOString(), count: manifest.length, pages: manifest }, null, 2)}\n`,
    "utf8",
  );
  console.log(`Yorum Asistanı SEO sayfaları üretildi: ${manifest.length} sayfa → public/seo/yorum-asistani/`);
}

if (require.main === module) {
  main();
}

module.exports = { pageTitle, pageDescription, renderPage, main };
