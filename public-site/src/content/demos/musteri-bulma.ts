import type {
  BoardCard,
  LeadCardData,
  LocalizedText,
  ServiceDemoScenario,
} from "./types";

const t = (tr: string, en: string): LocalizedText => ({ tr, en });

interface ProspectSeed {
  id: string;
  stageId: "bulundu" | "incelendi" | "taslak" | "onay";
  name: string;
  city: LocalizedText;
  source: LocalizedText;
  status: LocalizedText;
  observation: LocalizedText;
  angle: LocalizedText;
  nextStep: LocalizedText;
  note: LocalizedText;
}

function makeCard(p: ProspectSeed): BoardCard {
  const lead: LeadCardData = {
    title: t(p.name, p.name),
    status: p.status,
    channel: p.source,
    fields: [
      { label: t("Konum", "Location"), value: p.city },
      { label: t("Sitede görülen", "Seen on the site"), value: p.observation },
      { label: t("Önerilen yaklaşım", "Suggested angle"), value: p.angle },
      { label: t("Sonraki adım", "Next step"), value: p.nextStep },
    ],
    note: p.note,
  };
  return {
    id: p.id,
    stageId: p.stageId,
    title: t(p.name, p.name),
    subtitle: p.city,
    channel: p.source,
    lead,
  };
}

const cards: BoardCard[] = [
  makeCard({
    id: "lead-dogu-yapi",
    stageId: "bulundu",
    name: "Doğu Yapı Market",
    city: t("Bursa · Nilüfer", "Bursa · Nilüfer"),
    source: t("Kaynak: herkese açık işletme rehberi", "Source: public business directory"),
    status: t("Aday bulundu", "Prospect found"),
    observation: t("Sitesi var, çevrim içi sipariş formu yok", "Has a site, no online order form"),
    angle: t("Henüz belirlenmedi, site incelemesi bekliyor", "Not set yet, waiting for site review"),
    nextStep: t("Siteyi incele", "Review the site"),
    note: t(
      "Yalnızca herkese açık bilgiler toplanır. İletişim kurulmadı.",
      "Only publicly available details are collected. No contact has been made.",
    ),
  }),
  makeCard({
    id: "lead-sefkat-optik",
    stageId: "bulundu",
    name: "Şefkat Optik",
    city: t("Ankara · Çankaya", "Ankara · Çankaya"),
    source: t("Kaynak: harita listesi", "Source: map listing"),
    status: t("Aday bulundu", "Prospect found"),
    observation: t("Harita kaydında telefon var, web sitesi yok", "Phone listed on the map, no website"),
    angle: t("Henüz belirlenmedi", "Not set yet"),
    nextStep: t("Sosyal profilini kontrol et", "Check the social profile"),
    note: t(
      "Web sitesi olmayan adaylar için görsel kimlik taslağı önerilir.",
      "For prospects without a site, a visual identity draft is suggested.",
    ),
  }),
  makeCard({
    id: "lead-akdeniz-mobilya",
    stageId: "incelendi",
    name: "Akdeniz Mobilya Atölyesi",
    city: t("Mersin · Yenişehir", "Mersin · Yenişehir"),
    source: t("Kaynak: sektör dizini", "Source: industry directory"),
    status: t("Site incelendi", "Site reviewed"),
    observation: t(
      "Ürün fotoğrafları iyi, mobilde menü taşıyor, iletişim formu sayfa sonunda",
      "Good product photos, menu overflows on mobile, contact form is at the bottom",
    ),
    angle: t("Mobil düzen düzeltmesi ve görünür iletişim butonu", "Mobile layout fix and a visible contact button"),
    nextStep: t("İlk mesaj taslağını yaz", "Write the first message draft"),
    note: t(
      "İnceleme notları ajan tarafından çıkarıldı, insan gözden geçirecek.",
      "Review notes were drafted by the agent; a person will check them.",
    ),
  }),
  makeCard({
    id: "lead-lale-cicek",
    stageId: "incelendi",
    name: "Lale Çiçekçilik",
    city: t("İzmir · Karşıyaka", "İzmir · Karşıyaka"),
    source: t("Kaynak: herkese açık işletme rehberi", "Source: public business directory"),
    status: t("Site incelendi", "Site reviewed"),
    observation: t(
      "Sipariş sadece telefonla alınıyor, çalışma saatleri iki ayrı yerde farklı yazılmış",
      "Orders by phone only, opening hours differ in two places",
    ),
    angle: t("Basit sipariş formu ve tutarlı çalışma saatleri", "A simple order form and consistent opening hours"),
    nextStep: t("İlk mesaj taslağını yaz", "Write the first message draft"),
    note: t(
      "Küçük işletme: kısa, sade ve baskısız bir dil seçilir.",
      "Small business: a short, plain, no-pressure tone is chosen.",
    ),
  }),
  makeCard({
    id: "lead-bosfor-lojistik",
    stageId: "taslak",
    name: "Boğaz Lojistik",
    city: t("İstanbul · Tuzla", "Istanbul · Tuzla"),
    source: t("Kaynak: sektör fuarı katılımcı listesi", "Source: trade fair exhibitor list"),
    status: t("Taslak hazır", "Draft ready"),
    observation: t(
      "Teklif isteme akışı e-postaya dayanıyor, İngilizce sayfa eksik",
      "Quote requests rely on e-mail, English page is missing",
    ),
    angle: t("Teklif formu ve iki dilli hizmet sayfası", "A quote form and a bilingual services page"),
    nextStep: t("Taslağı gözden geçir ve onaya gönder", "Review the draft and send it for approval"),
    note: t(
      "Taslak: \"Merhaba, sitenizde teklif isteme adımının e-postaya bağlı olduğunu fark ettik. Küçük bir form örneği hazırladık, isterseniz paylaşalım.\" Henüz gönderilmedi.",
      "Draft: \"Hello, we noticed quote requests on your site depend on e-mail. We prepared a small form example and can share it if you like.\" Not sent yet.",
    ),
  }),
  makeCard({
    id: "lead-ege-seramik",
    stageId: "onay",
    name: "Ege Seramik Stüdyo",
    city: t("Muğla · Bodrum", "Muğla · Bodrum"),
    source: t("Kaynak: sosyal medya profili", "Source: social media profile"),
    status: t("Onay bekliyor", "Awaiting approval"),
    observation: t(
      "Atölye takvimi görsel olarak paylaşılıyor, kayıt DM ile alınıyor",
      "Workshop calendar shared as an image, sign-ups handled by DM",
    ),
    angle: t("Atölye takvimi ve kayıt sayfası", "A workshop calendar and sign-up page"),
    nextStep: t("Patron onaylarsa elle gönderilir", "If the owner approves, it is sent by hand"),
    note: t(
      "Hiçbir mesaj onaysız gitmez. Gönderim, onay sonrası insan tarafından elle yapılır.",
      "No message goes out without approval. After approval, a person sends it by hand.",
    ),
  }),
];

export const musteriBulmaDemo: ServiceDemoScenario = {
  slug: "musteri-bulma",
  serviceKey: "leadfinder",
  pattern: "board",
  brandName: "Vadi Dijital Atölye",
  brandSector: {
    tr: "Küçük işletmelere web hizmeti sunan kurgusal ajans",
    en: "Fictional agency offering web services to small businesses",
  },
  title: { tr: "Müşteri Bulma Ajanı", en: "Lead Finding Agent" },
  shortDescription: {
    tr: "Herkese açık kaynaklardan aday bulan, sitelerini inceleyen ve kişiye özel mesaj taslağı hazırlayan bir hattın simülasyonu. Kurgusal markadır; hiçbir mesaj onaysız gitmez.",
    en: "A simulation of a pipeline that finds prospects from public sources, reviews their sites and drafts a tailored message. Fictional brand; no message is ever sent without approval.",
  },
  benefits: [
    {
      tr: "Aday arama ve site inceleme işini sıraya koyar, ekibin zamanını görüşmelere ayırır.",
      en: "Queues prospect search and site review so your team can focus on conversations.",
    },
    {
      tr: "Her taslak, sitede gerçekten görülen bir eksiğe dayanır; kalıp mesaj yerine kişiye özel metin üretir.",
      en: "Each draft rests on something actually seen on the site, giving tailored text instead of templates.",
    },
    {
      tr: "Mesajlar yalnızca insan onayından sonra, elle gönderilir; kontrol her zaman sizdedir.",
      en: "Messages go out only after human approval and are sent by hand, so control stays with you.",
    },
  ],
  initialSummary: {
    eyebrow: {
      tr: "Simülasyon · Vadi Dijital Atölye",
      en: "Simulation · Vadi Dijital Atölye",
    },
    title: {
      tr: "6 kurgusal aday, 4 aşamalı onaylı hat",
      en: "6 fictional prospects on a 4-stage approval pipeline",
    },
    body: {
      tr: "Kartlar sırayla şu aşamalardan geçer: aday bulundu, site incelendi, taslak hazır, onay bekliyor. Bir karta tıklayın, incelemeyi görün; sürükleyin veya ok düğmeleriyle ilerletin. Tüm adlar ve notlar kurgusaldır, gerçek bir işletmeyi göstermez.",
      en: "Cards move through four stages: prospect found, site reviewed, draft ready, awaiting approval. Select a card to read the review, then drag it or use the arrows. All names and notes are fictional and do not describe real businesses.",
    },
    tags: [
      { tr: "Simülasyon", en: "Simulation" },
      { tr: "Herkese açık kaynak", en: "Public sources" },
      { tr: "Elle gönderim", en: "Manual send" },
      { tr: "Onay zorunlu", en: "Approval required" },
    ],
    nextAction: {
      tr: "Kartı \"Onay bekliyor\" aşamasına taşıyın; gerçek akışta gönderim bu noktada insana bırakılır.",
      en: "Move a card to \"Awaiting approval\"; in a real flow, sending is left to a person at this point.",
    },
  },
  board: {
    stages: [
      { id: "bulundu", title: t("Aday bulundu", "Prospect found") },
      { id: "incelendi", title: t("Site incelendi", "Site reviewed") },
      { id: "taslak", title: t("Taslak hazır", "Draft ready") },
      { id: "onay", title: t("Onay bekliyor", "Awaiting approval") },
    ],
    cards,
  },
};
