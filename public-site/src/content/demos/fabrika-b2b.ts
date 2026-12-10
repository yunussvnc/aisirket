import type { ServiceDemoScenario } from "./types";

export const fabrikaB2bDemo: ServiceDemoScenario = {
  slug: "fabrika-b2b",
  serviceKey: "factory",
  pattern: "chat",
  brandName: "Pamukova Tekstil",
  brandSector: {
    tr: "Denizli Havlu & Otel Tekstili Üreticisi",
    en: "Denizli Towel & Hotel Textile Manufacturer",
  },
  title: {
    tr: "Fabrika & Toptan 7/24 WhatsApp Satış Asistanı",
    en: "24/7 Factory & Wholesale WhatsApp Sales Assistant",
  },
  shortDescription: {
    tr: "Fabrika kapalıyken saat farkıyla gelen İngilizce, Arapça ve Türkçe toptan talepleri anında karşılayın; gramaj, ebat ve MOQ bilgilerini toplayıp sabah 08:30'da tek kişinin onayına hazır Proforma taslağı olarak sunun.",
    en: "Capture after-hours wholesale enquiries across time zones in English, Arabic and Turkish; collect GSM, size and MOQ details automatically and queue a ready-to-approve Proforma draft for one morning reviewer.",
  },
  benefits: [
    {
      tr: "Saat farkıyla gece gelen yabancı/yurtiçi toptan taleplere 5 saniyede ilk yanıt",
      en: "5-second first response to after-hours export and domestic wholesale enquiries",
    },
    {
      tr: "TBK uyumlu 'icaba davet / ön teklif' koruması: kesin birim teklif ve termin sabah tek tıkla yetkili onayından geçer",
      en: "Human-in-the-loop approval: binding quotes and lead times are confirmed by one reviewer at 08:30",
    },
    {
      tr: "Patronun WhatsApp sesli mesajıyla ürün ve minimum adet listesini saniyeler içinde güncelleme",
      en: "Update catalog and minimum order quantities in seconds via an authorized WhatsApp voice note",
    },
    {
      tr: "Mevcut Excel/PDF listenizle 48 saatte kurulum; karmaşık ERP değişimi gerektirmez",
      en: "Live in 48 hours from your existing Excel/PDF price sheet without replacing your ERP",
    },
  ],
  initialLead: {
    title: { tr: "Gece B2B Talep Kuyruğu", en: "Overnight B2B Queue" },
    status: { tr: "Beklemede · 02:14", en: "Listening · 02:14" },
    channel: { tr: "WhatsApp Business · Çok Dilli", en: "WhatsApp Business · Multilingual" },
    fields: [
      { label: { tr: "Mod", en: "Mode" }, value: { tr: "Mesai dışı ön teklif", en: "After-hours pre-quote" } },
      { label: { tr: "Onay kuralı", en: "Approval rule" }, value: { tr: "Sabah 08:30 · 1 yetkili", en: "08:30 · 1 reviewer" } },
    ],
  },
  initialSummary: {
    eyebrow: { tr: "Sabah Onay Panosu", en: "Morning Approval Queue" },
    title: { tr: "Gece biriken taslaklar burada toplanır", en: "Overnight drafts land here" },
    body: {
      tr: "Aşağıdaki örnek adımlardan birini seçerek gece talebinin nasıl Proforma taslağına dönüştüğünü ve patronun tek mesajla listeyi nasıl güncellediğini görün.",
      en: "Pick a sample prompt below to watch an overnight enquiry turn into a morning Proforma draft and see how the owner updates the catalog via voice note.",
    },
  },
  chat: {
    channelLabel: {
      tr: "WhatsApp · 7/24 Toptan & İhracat",
      en: "WhatsApp · 24/7 Wholesale & Export",
    },
    assistantName: {
      tr: "Pamukova B2B Asistanı",
      en: "Pamukova B2B Assistant",
    },
    initialMessages: [
      {
        id: "init-1",
        sender: "assistant",
        time: "02:14",
        text: {
          tr: "Merhaba, Pamukova Tekstil (Denizli) 7/24 toptan ve ihracat hattına hoş geldiniz. Ürün, gramaj (GSM), adet veya numune talebinizi Türkçe, İngilizce ya da Arapça yazabilirsiniz.",
          en: "Welcome to Pamukova Textile (Denizli) 24/7 wholesale & export desk. Share your product, GSM, quantity or sample request in English, Arabic or Turkish.",
        },
      },
    ],
    presets: [
      {
        id: "de-hotel",
        label: {
          tr: "02:14 · Almanya 2.000 adet otel havlusu",
          en: "02:14 · Germany 2,000 hotel towels",
        },
        userText: {
          tr: "Hello, we need 2,000 pcs 70x140 cm 550 GSM white hotel bath towels, double stitch, FOB Izmir. Can you share MOQ and lead time?",
          en: "Hello, we need 2,000 pcs 70x140 cm 550 GSM white hotel bath towels, double stitch, FOB Izmir. Can you share MOQ and lead time?",
        },
        replies: [
          {
            id: "de-1",
            sender: "assistant",
            time: "02:14",
            text: {
              tr: "Thank you for your enquiry! We received your request for 2,000 pcs 70x140 cm, 550 GSM, optic white, double-stitch hotel bath towels (FOB Izmir). Our MOQ is 500 pcs, so your volume qualifies for wholesale terms.\n\n[TR Özet: 2.000 adet 70x140, 550 GSM, çift dikiş otel havlusu (FOB İzmir) alındı; MOQ (500 adet) uygun.]",
              en: "Thank you for your enquiry! We received your request for 2,000 pcs 70x140 cm, 550 GSM, optic white, double-stitch hotel bath towels (FOB Izmir). Our MOQ is 500 pcs, so your volume qualifies for wholesale terms.",
            },
          },
          {
            id: "de-2",
            sender: "assistant",
            time: "02:14",
            text: {
              tr: "Your pre-quote draft (#412) is queued. Please note this reply is a non-binding invitation to treat; our export desk will send the signed Proforma PDF with final unit terms and lead time at 08:30.\n\n[TR Özet: Ön teklif taslağı #412 oluşturuldu; kesin Proforma PDF sabah 08:30 yetkili onayıyla gidecek.]",
              en: "Your pre-quote draft (#412) is queued. Please note this reply is a non-binding invitation to treat; our export desk will send the signed Proforma PDF with final unit terms and lead time at 08:30.",
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Taslak #412 · Almanya Otel Alıcısı", en: "Draft #412 · Germany Hotel Buyer" },
          status: { tr: "Sabah 08:30 onayı bekliyor", en: "Awaiting 08:30 approval" },
          channel: { tr: "WhatsApp · EN → TR Özet", en: "WhatsApp · EN → TR Summary" },
          fields: [
            { label: { tr: "Ürün", en: "SKU" }, value: { tr: "70x140 Banyo Havlusu · 550 GSM", en: "70x140 Bath Towel · 550 GSM" } },
            { label: { tr: "Adet & Teslim", en: "Qty & Incoterm" }, value: { tr: "2.000 adet · FOB İzmir", en: "2,000 pcs · FOB Izmir" } },
            { label: { tr: "Dikiş / Renk", en: "Spec" }, value: { tr: "Çift dikiş · Optik beyaz", en: "Double stitch · Optic white" } },
          ],
          note: {
            tr: "Deterministik katalog motoru MOQ (500 adet) kontrolünü geçti; Proforma PDF taslağı hazır.",
            en: "Deterministic catalog engine verified MOQ (500 pcs); Proforma PDF draft ready.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Gece Yakalanan Fırsat", en: "Overnight Lead Captured" },
          title: { tr: "Saat farkı kaybı önlendi (5 sn yanıt)", en: "Time-zone drop-off prevented (5s reply)" },
          body: {
            tr: "Alıcı sabahı beklemeden tüm teknik özellikleri (70x140, 550 GSM, çift dikiş, FOB İzmir) yapısal kayıt olarak bıraktı.",
            en: "Buyer submitted structured specs (70x140, 550 GSM, double stitch, FOB Izmir) immediately without waiting for morning.",
          },
          tags: [
            { tr: "FOB İzmir", en: "FOB Izmir" },
            { tr: "MOQ Uygun", en: "MOQ Met" },
            { tr: "Proforma Taslağı", en: "Proforma Draft" },
          ],
          nextAction: {
            tr: "Sabah 08:30 onay kuyruğunda 1 tıkla Proforma PDF gönder",
            en: "Send Proforma PDF with 1 click in 08:30 queue",
          },
        },
      },
      {
        id: "ae-spa",
        label: {
          tr: "03:40 · Dubai logolu bornoz & numune",
          en: "03:40 · Dubai logo bathrobe & sample",
        },
        userText: {
          tr: "Dubai'deki spa otelimiz için 600 adet logolu nakışlı bornoz ve önce 2 adet numune istiyoruz.",
          en: "We need 600 embroidered logo bathrobes for our Dubai spa hotel, plus 2 samples first.",
        },
        replies: [
          {
            id: "ae-1",
            sender: "assistant",
            time: "03:40",
            text: {
              tr: "Logolu nakışlı bornoz üretiminde minimum adet renk başı 300 adettir; 600 adet talebiniz uygundur. Nakış hazırlığı için logonuzu vektörel (.AI veya .PDF) olarak bu sohbetten paylaşabilirsiniz.",
              en: "Our MOQ for custom logo embroidered bathrobes is 300 pcs per colour; 600 pcs qualifies. You can share your vector logo (.AI or .PDF) directly in this chat.",
            },
          },
          {
            id: "ae-2",
            sender: "assistant",
            time: "03:40",
            text: {
              tr: "Numune gönderimi ve kurumsal teklif taslağınız ihracat sorumlumuza öncelikli olarak iletildi; sabah mesai başlangıcında kargo ve Proforma detayları paylaşılacaktır.",
              en: "Your sample dispatch and wholesale quote draft have been prioritized for our export specialist; courier and Proforma details will follow at morning opening.",
            },
            handoff: {
              title: { tr: "İhracat & Numune Masasına Aktarıldı", en: "Queued for Export & Sample Desk" },
              department: { tr: "İhracat Satış", en: "Export Sales" },
              reason: { tr: "Özel logo nakışı + yurtdışı numune gönderimi", en: "Custom embroidery + international sample" },
              summary: { tr: "Dubai spa · 600 bornoz + 2 numune · Vektörel logo bekleniyor", en: "Dubai spa · 600 bathrobes + 2 samples · Awaiting vector logo" },
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Taslak #413 · Dubai Spa Oteli", en: "Draft #413 · Dubai Spa Hotel" },
          status: { tr: "Numune + Nakış Onayı", en: "Sample + Embroidery Review" },
          channel: { tr: "WhatsApp · Çok Dilli", en: "WhatsApp · Multilingual" },
          fields: [
            { label: { tr: "Ürün", en: "SKU" }, value: { tr: "Logolu Nakışlı Bornoz · 400 GSM", en: "Logo Bathrobe · 400 GSM" } },
            { label: { tr: "Adet", en: "Volume" }, value: { tr: "600 adet + 2 numune", en: "600 pcs + 2 samples" } },
            { label: { tr: "Eksik belge", en: "Pending file" }, value: { tr: "Vektörel logo (.AI/.PDF)", en: "Vector logo (.AI/.PDF)" } },
          ],
        },
      },
      {
        id: "owner-voice",
        label: {
          tr: "08:15 · Patron sesli liste güncellemesi",
          en: "08:15 · Owner voice catalog update",
        },
        userText: {
          tr: "[Yetkili Patron · Sesli Mesaj] 550 gr 70x140 banyo havlusunda minimum siparişi 600 adede çek, yeni haftalık listeyi güncelle.",
          en: "[Authorized Owner · Voice Note] Update 550 GSM 70x140 bath towel minimum order to 600 pcs for this week's sheet.",
        },
        replies: [
          {
            id: "ov-1",
            sender: "assistant",
            time: "08:15",
            text: {
              tr: "Sesli güncelleme çözümlendi: 70x140 Banyo Havlusu (550 GSM) minimum sipariş adedi 500 → 600 adet olarak güncellenecek. Onaylıyor musunuz? (EVET / İPTAL)",
              en: "Voice update parsed: 70x140 Bath Towel (550 GSM) MOQ will change from 500 → 600 pcs. Confirm? (YES / CANCEL)",
            },
          },
          {
            id: "ov-2",
            sender: "system",
            time: "08:15",
            text: {
              tr: "Patron onayı alındı (EVET). Katalog sürümü v14 yayınlandı; sonraki tüm WhatsApp yanıtları yeni kuralı kullanır.",
              en: "Owner confirmed (YES). Catalog version v14 published; all subsequent WhatsApp replies use the updated rule.",
            },
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Excel Zahmeti Yok", en: "Zero Excel Friction" },
          title: { tr: "15 saniyede güncel katalog (v14)", en: "Catalog updated in 15 seconds (v14)" },
          body: {
            tr: "Yetkili patron numarası dışında kimse liste değiştiremez; her değişiklik onaylı sürüm kaydıyla saklanır.",
            en: "Only authorized owner numbers can modify rules; every update is versioned and confirmed.",
          },
          tags: [
            { tr: "Sesli Güncelleme", en: "Voice Update" },
            { tr: "Onaylı Sürüm", en: "Versioned" },
          ],
        },
      },
      {
        id: "morning-approve",
        label: {
          tr: "08:30 · Sabah 1 kişi tek tık onay",
          en: "08:30 · Morning 1-click approval",
        },
        userText: {
          tr: "Sabah onay kuyruğunu göster ve Taslak #412 için Proforma PDF gönder.",
          en: "Show the morning approval queue and send Proforma PDF for Draft #412.",
        },
        replies: [
          {
            id: "ma-1",
            sender: "assistant",
            time: "08:30",
            text: {
              tr: "Sabah kuyruğunda 2 gece talebi hazır (#412 Almanya 2.000 havlu, #413 Dubai 600 bornoz). Yetkili tek tık onayıyla Taslak #412 için markalı Proforma PDF + şirket IBAN/SWIFT bilgileri müşteriye gönderildi ve muhasebe için CSV çıktısı hazırlandı.",
              en: "2 overnight drafts ready (#412 Germany 2,000 towels, #413 Dubai 600 bathrobes). With 1-click approval, branded Proforma PDF + company IBAN/SWIFT details were sent for Draft #412 and a CSV export was generated for accounting.",
            },
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "1 Kişi Kontrol Modeli", en: "1-Person Control Model" },
          title: { tr: "Gece topla, sabah 10 dakikada onayla", en: "Collect overnight, approve in 10 mins" },
          body: {
            tr: "Yapay zekâ asla tek başına bağlayıcı söz vermez. Tüm gece trafiğini süzüp sabah tek yetkilinin onayına hazır dosya olarak bırakır.",
            en: "AI never makes unauthorized binding commitments. It filters overnight traffic and hands clean drafts to one reviewer every morning.",
          },
          tags: [
            { tr: "Proforma PDF", en: "Proforma PDF" },
            { tr: "IBAN / SWIFT / FAST", en: "IBAN / SWIFT / FAST" },
            { tr: "CSV Aktarım", en: "CSV Export" },
          ],
          nextAction: {
            tr: "Kendi Excel ürün listenizle 48 saatte canlı pilot kurulumu",
            en: "48-hour live pilot using your own Excel catalog",
          },
        },
      },
    ],
    keywordRules: [
      {
        id: "kw-de",
        keywords: ["hallo", "guten", "handtuch", "handtücher", "bademantel", "angebot", "preis", "muster", "deutschland", "stück", "brauchen"],
        replies: [
          {
            id: "kwde-1",
            sender: "assistant",
            text: {
              tr: "Guten Tag! Vielen Dank für Ihre Anfrage. Bitte teilen Sie uns Größe (z. B. 70x140 cm), Grammatur (GSM), Stückzahl und Lieferort (EXW/FOB) mit. Unser Export-Team sendet Ihnen um 08:30 Uhr das geprüfte Proforma-PDF.\n\n[TR Özet: Almanca yanıt verildi; ebat, GSM, adet ve EXW/FOB bilgisi istenip sabah 08:30 Proforma onayına yönlendirildi.]",
              en: "Guten Tag! Vielen Dank für Ihre Anfrage. Bitte teilen Sie uns Größe (z. B. 70x140 cm), Grammatur (GSM), Stückzahl und Lieferort (EXW/FOB) mit. Unser Export-Team sendet Ihnen um 08:30 Uhr das geprüfte Proforma-PDF.",
            },
          },
        ],
      },
      {
        id: "kw-en",
        keywords: ["hello", "towel", "bathrobe", "sample", "quote", "price", "lead time", "pcs", "hotel"],
        replies: [
          {
            id: "kwen-1",
            sender: "assistant",
            text: {
              tr: "Hello! Thank you for contacting Pamukova Textile. Please share size (50x90 / 70x140 cm), GSM, quantity and destination (EXW/FOB); we will queue your pre-quote draft for our 08:30 export desk approval.\n\n[TR Özet: İngilizce yanıt verildi; ölçü, GSM, adet ve teslimat bilgisi istenip sabah 08:30 onay sırasına alındı.]",
              en: "Hello! Thank you for contacting Pamukova Textile. Please share size (50x90 / 70x140 cm), GSM, quantity and destination (EXW/FOB); we will queue your pre-quote draft for our 08:30 export desk approval.",
            },
          },
        ],
      },
      {
        id: "kw-towel",
        keywords: ["havlu", "gsm", "fob", "otel", "550"],
        replies: [
          {
            id: "kwt-1",
            sender: "assistant",
            text: {
              tr: "Otel ve toptan havlu talebiniz için ebat (50x90 / 70x140), gramaj (GSM), tahmini adet ve teslimat şehrini/ülkesini yazın; sabah 08:30 yetkili onayına hazır ön teklif taslağınızı hemen oluşturalım.",
              en: "Please share size (50x90 / 70x140), GSM, estimated quantity and destination; we will prepare a pre-quote draft for our 08:30 export desk approval right away.",
            },
          },
        ],
      },
      {
        id: "kw-sample",
        keywords: ["numune", "logo", "nakış", "bornoz"],
        replies: [
          {
            id: "kws-1",
            sender: "assistant",
            text: {
              tr: "Numune ve logolu üretim talebinizi not aldım. Vektörel logonuzu (.AI/.PDF) ve tahmini adet bilginizi yazarsanız sabah ihracat sorumlumuz kargo ve Proforma detaylarıyla dönüş yapacaktır.",
              en: "Noted your sample and custom logo request. Share your vector logo (.AI/.PDF) and estimated volume so our export specialist can follow up in the morning with courier and Proforma details.",
            },
          },
        ],
      },
      {
        id: "kw-price",
        keywords: ["fiyat", "teklif", "proforma", "moq"],
        replies: [
          {
            id: "kwp-1",
            sender: "assistant",
            text: {
              tr: "Kesin birim teklif ve termin, adet ve teslim şekline göre sabah yetkili onayıyla Proforma PDF olarak paylaşılır. Ürün, adet ve teslimat yerini yazarsanız taslağınızı hemen sıraya alalım.",
              en: "Final unit quotes and lead times are issued as an approved Proforma PDF each morning based on volume and Incoterms. Share your product, quantity and destination to queue your draft.",
            },
          },
        ],
      },
    ],
    fallbackReply: {
      tr: "Bu demoda örnek adımlardan birini seçin veya havlu, bornoz, numune ya da teklif hakkında kısa bir mesaj yazın.",
      en: "Pick one of the sample prompts above or type a short question about towels, bathrobes, samples or quotes.",
    },
    inputPlaceholder: {
      tr: "Örn: 2000 adet 550 gsm otel havlusu FOB…",
      en: "e.g. 2,000 pcs 550 GSM hotel towels FOB…",
    },
  },
};
