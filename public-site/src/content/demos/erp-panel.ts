import type { ServiceDemoScenario } from "./types";

export const erpPanelDemo: ServiceDemoScenario = {
  slug: "erp-panel",
  serviceKey: "erp",
  pattern: "chat",
  brandName: "Ege Profil Atölyesi",
  brandSector: { tr: "Metal işleme atölyesi", en: "Metalworking shop" },
  title: {
    tr: "ERP ve Operasyon Paneli",
    en: "ERP and Operations Panel",
  },
  shortDescription: {
    tr: "Atölye yöneticisinin yazarak komut verdiği, siparişleri, stoğu ve iş emirlerini tek panelden gösteren ve görevleri ilgili kişilere dağıtan komut paneli simülasyonu. Veriler kurgusaldır.",
    en: "A command-panel simulation where a shop manager types instructions and sees orders, stock and work orders in one place while tasks are routed to the right people. All data is fictional.",
  },
  benefits: [
    {
      tr: "Sipariş, stok ve iş emri sorularını farklı tablolara girmeden, düz cümleyle sorarak yanıtlar.",
      en: "Answers order, stock and work-order questions in plain sentences without opening separate sheets.",
    },
    {
      tr: "Verilen komutu görevlere böler ve ilgili ekip üyesine dağıtır; yan panelde kim neyi yapıyor görünür.",
      en: "Splits a command into tasks and routes them to the right team member, with a live view of who does what.",
    },
    {
      tr: "Satın alma ve sevkiyat gibi geri dönüşü zor adımları taslak olarak hazırlar, yönetici onayı olmadan işlemez.",
      en: "Prepares hard-to-undo steps such as purchasing and shipping as drafts and never acts without manager approval.",
    },
  ],
  initialLead: {
    title: { tr: "Görev Panosu · Bugün", en: "Task Board · Today" },
    status: { tr: "Komut bekleniyor", en: "Awaiting command" },
    channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
    fields: [
      {
        label: { tr: "Açık sipariş", en: "Open orders" },
        value: { tr: "Henüz sorgulanmadı", en: "Not queried yet" },
      },
      {
        label: { tr: "Kritik stok", en: "Critical stock" },
        value: { tr: "Henüz sorgulanmadı", en: "Not queried yet" },
      },
      {
        label: { tr: "Dağıtılan görev", en: "Tasks routed" },
        value: { tr: "Yok", en: "None" },
      },
    ],
    note: {
      tr: "Bir komut yazdığınızda ya da hazır komutlardan birini seçtiğinizde bu pano canlı güncellenir.",
      en: "This board updates live when you type a command or pick one of the ready-made commands.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Panel durumu", en: "Panel status" },
    title: { tr: "Komut paneli hazır (simülasyon)", en: "Command panel ready (simulation)" },
    body: {
      tr: "Sipariş, stok, iş emri, bakım, sevkiyat ve haftalık özet gibi komutlar anlaşılır. Geri dönüşü zor işlemler taslak olarak yönetici onayına düşer.",
      en: "Commands such as orders, stock, work orders, maintenance, shipping and weekly summary are understood. Hard-to-undo actions land as drafts for manager approval.",
    },
    tags: [
      { tr: "Doğal dil komutu", en: "Natural-language commands" },
      { tr: "Görev dağıtımı", en: "Task routing" },
      { tr: "Onay kapılı", en: "Approval-gated" },
    ],
  },
  chat: {
    channelLabel: { tr: "Operasyon Paneli Simülasyonu", en: "Operations Panel Simulation" },
    assistantName: { tr: "Operasyon Asistanı", en: "Operations Assistant" },
    inputPlaceholder: {
      tr: "Örn: bugünkü siparişleri göster, kritik stok var mı…",
      en: "E.g. show today's orders, is any stock critical…",
    },
    initialMessages: [
      {
        id: "erp-init-1",
        sender: "assistant",
        text: {
          tr: "Günaydın. Ege Profil Atölyesi operasyon paneline hoş geldiniz. Sipariş, stok, iş emri, bakım ya da sevkiyat hakkında düz bir cümleyle komut verebilirsiniz. Buradaki tüm veriler kurgusaldır.",
          en: "Good morning. Welcome to the Ege Profil Atölyesi operations panel. You can give a plain-sentence command about orders, stock, work orders, maintenance or shipping. All data here is fictional.",
        },
        time: "08:00",
      },
    ],
    presets: [
      {
        id: "erp-orders",
        label: { tr: "Bugünkü siparişler", en: "Today's orders" },
        userText: {
          tr: "Bugün teslim edilmesi gereken siparişleri göster.",
          en: "Show the orders that are due today.",
        },
        replies: [
          {
            id: "erp-rep-orders-1",
            sender: "assistant",
            text: {
              tr: "Bugün teslim tarihi olan üç sipariş var: SP-2041 (profil kesim, sevkiyata hazır), SP-2043 (kaynak işi, son kontrolde), SP-2047 (boyama, kurutma bekliyor). SP-2047 için kurutma süresi teslim saatini zorluyor.",
              en: "Three orders are due today: SP-2041 (profile cutting, ready to ship), SP-2043 (welding job, in final inspection), SP-2047 (painting, waiting to dry). Drying time is tight against the delivery time for SP-2047.",
            },
            time: "08:02",
          },
          {
            id: "erp-rep-orders-2",
            sender: "system",
            text: {
              tr: "Öneri: SP-2047 için müşteriye teslim saati teyidi taslağı hazırlayayım mı? Gönderim yönetici onayına bağlıdır.",
              en: "Suggestion: shall I draft a delivery time confirmation to the customer for SP-2047? Sending requires manager approval.",
            },
            time: "08:02",
          },
        ],
        leadUpdate: {
          title: { tr: "Görev Panosu · Bugün", en: "Task Board · Today" },
          status: { tr: "Sipariş durumu gösterildi", en: "Order status shown" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Bugün teslim", en: "Due today" },
              value: { tr: "3 sipariş · 1'i riskli", en: "3 orders · 1 at risk" },
            },
            {
              label: { tr: "Riskli sipariş", en: "At-risk order" },
              value: { tr: "SP-2047 · boyama kuruması", en: "SP-2047 · paint drying" },
            },
            {
              label: { tr: "Bekleyen taslak", en: "Pending draft" },
              value: { tr: "Teslim saati teyidi (onay bekliyor)", en: "Delivery time confirmation (awaiting approval)" },
            },
          ],
          note: {
            tr: "Müşteriye hiçbir mesaj gönderilmedi; taslak yönetici onayını bekliyor.",
            en: "No message was sent to the customer; the draft awaits manager approval.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Sipariş özeti çıkarıldı", en: "Order summary produced" },
          body: {
            tr: "Üç teslimden biri zaman açısından riskli olarak işaretlendi ve bir müşteri teyit taslağı önerildi.",
            en: "One of three deliveries was flagged as time-risky and a customer confirmation draft was suggested.",
          },
          tags: [
            { tr: "Sipariş", en: "Orders" },
            { tr: "Risk işareti", en: "Risk flag" },
          ],
          nextAction: {
            tr: "Sonraki adım: Yönetici teyit taslağını onaylar ya da düzeltir.",
            en: "Next step: The manager approves or edits the confirmation draft.",
          },
        },
      },
      {
        id: "erp-stock",
        label: { tr: "Kritik stok ve satın alma", en: "Critical stock & purchasing" },
        userText: {
          tr: "Stokta azalan malzeme var mı? Gerekirse satın alma hazırla.",
          en: "Is any material running low? Prepare a purchase if needed.",
        },
        replies: [
          {
            id: "erp-rep-stock-1",
            sender: "assistant",
            text: {
              tr: "İki kalem asgari düzeyin altında: 40x40 kutu profil ve kaynak teli. Açık siparişlerin tüketim planına göre kutu profil bu hafta içinde yetmeyebilir.",
              en: "Two items are below their minimum level: 40x40 box profile and welding wire. Based on the open orders' consumption plan, box profile may run short this week.",
            },
            time: "08:05",
          },
          {
            id: "erp-rep-stock-2",
            sender: "assistant",
            text: {
              tr: "Satın alma taslağını hazırladım ve satın alma sorumlusuna onay görevi olarak ilettim. Tedarikçiye hiçbir sipariş gönderilmedi.",
              en: "I prepared the purchase draft and routed it to the purchasing lead as an approval task. No order was sent to any supplier.",
            },
            time: "08:05",
            handoff: {
              title: { tr: "Satın alma taslağı onaya gönderildi", en: "Purchase draft sent for approval" },
              department: { tr: "Satın Alma", en: "Purchasing" },
              reason: {
                tr: "Tedarikçiye sipariş vermek geri dönüşü zor bir adımdır ve yönetici onayı gerektirir.",
                en: "Placing a supplier order is hard to undo and requires manager approval.",
              },
              summary: {
                tr: "Kutu profil ve kaynak teli asgari düzeyin altında; miktar ve tedarikçi seçimi sorumlunun kararına bırakıldı.",
                en: "Box profile and welding wire are below minimum; quantity and supplier choice are left to the lead.",
              },
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Stok Uyarısı · 2 Kalem", en: "Stock Alert · 2 Items" },
          status: { tr: "Satın alma onayı bekliyor", en: "Awaiting purchase approval" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Kalem", en: "Items" },
              value: { tr: "Kutu profil, kaynak teli", en: "Box profile, welding wire" },
            },
            {
              label: { tr: "Sorumlu", en: "Owner" },
              value: { tr: "Satın alma sorumlusu", en: "Purchasing lead" },
            },
            {
              label: { tr: "Taslak durumu", en: "Draft state" },
              value: { tr: "Onay bekliyor · gönderilmedi", en: "Awaiting approval · not sent" },
            },
          ],
          note: {
            tr: "Miktar ve tedarikçi kararı insanda; asistan yalnızca taslağı hazırladı.",
            en: "Quantity and supplier decisions stay with people; the assistant only prepared the draft.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Satın alma taslağı onayda", en: "Purchase draft in approval" },
          body: {
            tr: "Asgari düzeyin altındaki iki kalem için taslak hazırlandı. Tedarikçiyle hiçbir iletişim kurulmadı.",
            en: "A draft was prepared for the two items below minimum. No contact was made with any supplier.",
          },
          tags: [
            { tr: "Stok", en: "Stock" },
            { tr: "Onay kapısı", en: "Approval gate" },
          ],
          nextAction: {
            tr: "Sonraki adım: Satın alma sorumlusu miktarı ve tedarikçiyi belirler.",
            en: "Next step: The purchasing lead sets quantity and supplier.",
          },
        },
      },
      {
        id: "erp-assign",
        label: { tr: "İş emri dağıt", en: "Distribute work orders" },
        userText: {
          tr: "Yarınki kesim ve kaynak işlerini ekibe dağıt.",
          en: "Distribute tomorrow's cutting and welding jobs to the team.",
        },
        replies: [
          {
            id: "erp-rep-assign-1",
            sender: "assistant",
            text: {
              tr: "Komutu üç göreve böldüm: kesim hazırlığı (kesim operatörü), kaynak işleri (kaynakçı ekibi), kalite kontrol (kalite sorumlusu). Görevler operatörlerin ekranına sıra ve öncelikle düştü.",
              en: "I split the command into three tasks: cutting prep (cutting operator), welding jobs (welding team), quality check (quality lead). Tasks reached each operator's screen with order and priority.",
            },
            time: "08:09",
          },
          {
            id: "erp-rep-assign-2",
            sender: "system",
            text: {
              tr: "Not: Kaynakçı ekibinde izinli personel görünüyor; iş yükü dağılımı yönetici tarafından gözden geçirilmeli.",
              en: "Note: A welding team member appears to be on leave; the manager should review the workload split.",
            },
            time: "08:09",
          },
        ],
        leadUpdate: {
          title: { tr: "Yarının İş Emirleri", en: "Tomorrow's Work Orders" },
          status: { tr: "3 görev dağıtıldı", en: "3 tasks routed" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Kesim hazırlığı", en: "Cutting prep" },
              value: { tr: "Kesim operatörü · 1. öncelik", en: "Cutting operator · priority 1" },
            },
            {
              label: { tr: "Kaynak işleri", en: "Welding jobs" },
              value: { tr: "Kaynakçı ekibi · 2. öncelik", en: "Welding team · priority 2" },
            },
            {
              label: { tr: "Kalite kontrol", en: "Quality check" },
              value: { tr: "Kalite sorumlusu · 3. öncelik", en: "Quality lead · priority 3" },
            },
          ],
          note: {
            tr: "İzinli personel uyarısı nedeniyle yönetici gözden geçirmesi önerildi.",
            en: "A manager review was suggested because of the staff-on-leave warning.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Görev dağıtımı tamamlandı", en: "Task routing complete" },
          body: {
            tr: "Tek komut üç göreve bölündü ve ilgili ekran sahiplerine sıralı öncelikle iletildi.",
            en: "A single command was split into three tasks and routed to the relevant screen owners in priority order.",
          },
          tags: [
            { tr: "Görev dağıtımı", en: "Task routing" },
            { tr: "İş yükü uyarısı", en: "Workload warning" },
          ],
          nextAction: {
            tr: "Sonraki adım: Yönetici izin durumuna göre dağılımı gözden geçirir.",
            en: "Next step: The manager reviews the split against leave status.",
          },
        },
      },
      {
        id: "erp-weekly",
        label: { tr: "Haftalık özet", en: "Weekly summary" },
        userText: {
          tr: "Bu haftanın operasyon özetini hazırla.",
          en: "Prepare this week's operations summary.",
        },
        replies: [
          {
            id: "erp-rep-weekly-1",
            sender: "assistant",
            text: {
              tr: "Haftalık özet taslağı hazır: tamamlanan iş emirleri, geciken siparişler, bakım kayıtları ve açık satın alma onayları ayrı başlıklarda. Rakamlar bu demoda gösterilmez; canlı sistemde panelin gerçek kayıtlarından derlenir.",
              en: "The weekly summary draft is ready: completed work orders, delayed orders, maintenance records and open purchase approvals under separate headings. No figures are shown in this demo; in a live system they are compiled from the panel's real records.",
            },
            time: "08:12",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Haftalık özet taslağı", en: "Weekly summary draft" },
          body: {
            tr: "Dört başlıklı bir özet iskeleti kuruldu. İçerik gerçek kayıtlardan derlenir, bu demoda örnek rakam yoktur.",
            en: "A four-heading summary skeleton was built. Content is compiled from real records; this demo shows no sample figures.",
          },
          tags: [
            { tr: "Özet", en: "Summary" },
            { tr: "Rakam yok", en: "No figures" },
          ],
          nextAction: {
            tr: "Sonraki adım: Yönetici taslağı inceler ve ekiple paylaşır.",
            en: "Next step: The manager reviews the draft and shares it with the team.",
          },
        },
      },
    ],
    keywordRules: [
      {
        id: "kw-erp-purchase",
        keywords: [
          "satın al",
          "satin al",
          "tedarik",
          "sipariş ver",
          "siparis ver",
          "purchase",
          "supplier",
          "reorder",
        ],
        replies: [
          {
            id: "kw-erp-rep-purchase",
            sender: "assistant",
            text: {
              tr: "Satın alma isteğinizi taslak olarak hazırlıyorum. Tedarikçiye sipariş vermek geri dönüşü zor bir adım olduğu için taslak satın alma sorumlusunun onayına düşer, kendiliğinden gönderilmez.",
              en: "I am preparing your purchase request as a draft. Because placing a supplier order is hard to undo, the draft goes to the purchasing lead for approval and is never sent on its own.",
            },
            time: "08:15",
            handoff: {
              title: { tr: "Satın alma isteği onaya gönderildi", en: "Purchase request sent for approval" },
              department: { tr: "Satın Alma", en: "Purchasing" },
              reason: {
                tr: "Dış tedarikçiye sipariş vermek yönetici onayı gerektirir.",
                en: "Ordering from an outside supplier requires manager approval.",
              },
              summary: {
                tr: "Kullanıcı panelden satın alma istedi; kalem ve miktar sorumlu tarafından netleştirilecek.",
                en: "The user requested a purchase from the panel; item and quantity will be finalised by the lead.",
              },
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Satın Alma İsteği", en: "Purchase Request" },
          status: { tr: "Onay bekliyor", en: "Awaiting approval" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Durum", en: "State" },
              value: { tr: "Taslak · gönderilmedi", en: "Draft · not sent" },
            },
            {
              label: { tr: "Onaylayan", en: "Approver" },
              value: { tr: "Satın alma sorumlusu", en: "Purchasing lead" },
            },
          ],
          note: {
            tr: "Kalem ve miktar belirtilmediği için sorumludan netleştirme istendi.",
            en: "Item and quantity were not specified, so clarification was requested from the lead.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Satın alma taslağı açıldı", en: "Purchase draft opened" },
          body: {
            tr: "İstek taslak olarak kaydedildi ve onay kuyruğuna alındı.",
            en: "The request was saved as a draft and placed in the approval queue.",
          },
          tags: [{ tr: "Onay kapısı", en: "Approval gate" }],
        },
      },
      {
        id: "kw-erp-shipping",
        keywords: [
          "sevkiyat",
          "kargo",
          "irsaliye",
          "teslimat",
          "gönder",
          "shipping",
          "shipment",
          "delivery",
          "dispatch",
        ],
        replies: [
          {
            id: "kw-erp-rep-shipping",
            sender: "assistant",
            text: {
              tr: "Sevkiyata hazır siparişleri listeledim ve irsaliye taslağını oluşturdum. Araç ve çıkış saati lojistik sorumlusunun onayına bırakıldı; müşteriye henüz bildirim gitmedi.",
              en: "I listed orders ready to ship and created the delivery note draft. Vehicle and departure time are left to the logistics lead's approval; no customer notification has gone out yet.",
            },
            time: "08:16",
          },
        ],
        leadUpdate: {
          title: { tr: "Sevkiyat Hazırlığı", en: "Shipping Preparation" },
          status: { tr: "İrsaliye taslağı hazır", en: "Delivery note drafted" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Hazır sipariş", en: "Ready order" },
              value: { tr: "SP-2041", en: "SP-2041" },
            },
            {
              label: { tr: "Onaylayan", en: "Approver" },
              value: { tr: "Lojistik sorumlusu", en: "Logistics lead" },
            },
            {
              label: { tr: "Müşteri bildirimi", en: "Customer notice" },
              value: { tr: "Gönderilmedi", en: "Not sent" },
            },
          ],
          note: {
            tr: "Araç ve çıkış saati onaylanmadan sevkiyat başlamaz.",
            en: "Shipping does not start until vehicle and departure time are approved.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Sevkiyat taslağı hazır", en: "Shipping draft ready" },
          body: {
            tr: "Sevkiyata hazır sipariş için irsaliye taslağı çıkarıldı ve lojistik onayına bırakıldı.",
            en: "A delivery note draft was produced for the order ready to ship and left for logistics approval.",
          },
          tags: [
            { tr: "Sevkiyat", en: "Shipping" },
            { tr: "Onay kapısı", en: "Approval gate" },
          ],
        },
      },
      {
        id: "kw-erp-stock",
        keywords: [
          "stok",
          "malzeme",
          "depo",
          "envanter",
          "azaldı",
          "stock",
          "inventory",
          "material",
          "warehouse",
        ],
        replies: [
          {
            id: "kw-erp-rep-stock",
            sender: "assistant",
            text: {
              tr: "Stok durumuna baktım: kutu profil ve kaynak teli asgari düzeyin altında görünüyor, diğer kalemler yeterli. İsterseniz 'satın alma hazırla' yazarak onaya gidecek bir taslak açabilirim.",
              en: "I checked stock: box profile and welding wire look below minimum, other items are sufficient. If you like, write 'prepare purchase' and I will open a draft that goes for approval.",
            },
            time: "08:17",
          },
        ],
        leadUpdate: {
          title: { tr: "Stok Kontrolü", en: "Stock Check" },
          status: { tr: "2 kalem asgari altı", en: "2 items below minimum" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Asgari altı", en: "Below minimum" },
              value: { tr: "Kutu profil, kaynak teli", en: "Box profile, welding wire" },
            },
            {
              label: { tr: "Diğer kalemler", en: "Other items" },
              value: { tr: "Yeterli", en: "Sufficient" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Stok durumu gösterildi", en: "Stock status shown" },
          body: {
            tr: "İki kalem asgari altı olarak işaretlendi; satın alma taslağı kullanıcı isterse açılır.",
            en: "Two items were flagged as below minimum; a purchase draft opens if the user asks.",
          },
          tags: [{ tr: "Stok", en: "Stock" }],
        },
      },
      {
        id: "kw-erp-maintenance",
        keywords: [
          "bakım",
          "bakim",
          "arıza",
          "ariza",
          "makine",
          "tezgah",
          "durdu",
          "maintenance",
          "machine",
          "breakdown",
          "repair",
        ],
        replies: [
          {
            id: "kw-erp-rep-maintenance",
            sender: "assistant",
            text: {
              tr: "Makine sorununu bakım görevi olarak kaydettim ve bakım sorumlusuna ilettim. Etkilenen iş emirleri 'bekliyor' olarak işaretlendi. Güvenlik gerektiren bir durum varsa makineyi durdurmak operatörün ve sorumlunun kararıdır.",
              en: "I logged the machine problem as a maintenance task and routed it to the maintenance lead. Affected work orders were marked 'on hold'. If a safety issue exists, stopping the machine is the operator's and lead's call.",
            },
            time: "08:18",
          },
        ],
        leadUpdate: {
          title: { tr: "Bakım Görevi", en: "Maintenance Task" },
          status: { tr: "Bakım sorumlusuna iletildi", en: "Routed to maintenance lead" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Durum", en: "State" },
              value: { tr: "Açık · inceleme bekliyor", en: "Open · awaiting inspection" },
            },
            {
              label: { tr: "Etkilenen işler", en: "Affected jobs" },
              value: { tr: "Bekliyor olarak işaretlendi", en: "Marked on hold" },
            },
          ],
          note: {
            tr: "Asistan neden belirlemez; arızanın nedenini bakım sorumlusu belirler.",
            en: "The assistant does not determine causes; the maintenance lead does.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Bakım görevi açıldı", en: "Maintenance task opened" },
          body: {
            tr: "Makine bildirimi göreve çevrildi, etkilenen iş emirleri beklemeye alındı.",
            en: "The machine report became a task and affected work orders were put on hold.",
          },
          tags: [
            { tr: "Bakım", en: "Maintenance" },
            { tr: "İnsan kararı", en: "Human decision" },
          ],
        },
      },
      {
        id: "kw-erp-assign",
        keywords: [
          "görev",
          "gorev",
          "dağıt",
          "dagit",
          "görev ata",
          "iş emri",
          "is emri",
          "vardiya",
          "ekip",
          "assign",
          "task",
          "work order",
          "shift",
          "team",
        ],
        replies: [
          {
            id: "kw-erp-rep-assign",
            sender: "assistant",
            text: {
              tr: "Komutu görevlere böldüm ve ilgili kişilere sıralı öncelikle ilettim. Kimin hangi işte olduğunu sağ paneldeki panodan izleyebilirsiniz. Tamamlanan görevler panoya otomatik düşer.",
              en: "I split the command into tasks and routed them to the relevant people in priority order. You can follow who is on which job in the board on the right. Completed tasks drop onto the board automatically.",
            },
            time: "08:19",
          },
        ],
        leadUpdate: {
          title: { tr: "Görev Dağıtımı", en: "Task Routing" },
          status: { tr: "Görevler iletildi", en: "Tasks routed" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Bölünen komut", en: "Split command" },
              value: { tr: "Hazırlık, uygulama, kontrol", en: "Preparation, execution, check" },
            },
            {
              label: { tr: "İzleme", en: "Tracking" },
              value: { tr: "Görev panosu", en: "Task board" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Görevler dağıtıldı", en: "Tasks distributed" },
          body: {
            tr: "Komut hazırlık, uygulama ve kontrol görevlerine bölündü.",
            en: "The command was split into preparation, execution and check tasks.",
          },
          tags: [{ tr: "Görev dağıtımı", en: "Task routing" }],
        },
      },
      {
        id: "kw-erp-orders",
        keywords: [
          "sipariş",
          "siparis",
          "teslim",
          "müşteri",
          "musteri",
          "geciken",
          "order",
          "orders",
          "late",
          "customer",
        ],
        replies: [
          {
            id: "kw-erp-rep-orders",
            sender: "assistant",
            text: {
              tr: "Açık siparişlere baktım: bugün teslim edilecek üç sipariş var, biri (SP-2047) kurutma süresi nedeniyle zaman açısından riskli. Detay için 'bugünkü siparişler' hazır komutunu seçebilirsiniz.",
              en: "I checked open orders: three are due today and one (SP-2047) is time-risky because of drying time. For detail, pick the 'Today's orders' ready-made command.",
            },
            time: "08:20",
          },
        ],
        leadUpdate: {
          title: { tr: "Sipariş Sorgusu", en: "Order Query" },
          status: { tr: "Özet gösterildi", en: "Summary shown" },
          channel: { tr: "Operasyon paneli (kurgusal)", en: "Operations panel (fictional)" },
          fields: [
            {
              label: { tr: "Bugün teslim", en: "Due today" },
              value: { tr: "3 sipariş", en: "3 orders" },
            },
            {
              label: { tr: "Riskli", en: "At risk" },
              value: { tr: "SP-2047", en: "SP-2047" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Sipariş özeti", en: "Order summary" },
          body: {
            tr: "Bugünkü teslimlerden biri riskli olarak işaretlendi.",
            en: "One of today's deliveries was flagged as at risk.",
          },
          tags: [{ tr: "Sipariş", en: "Orders" }],
        },
      },
      {
        id: "kw-erp-report",
        keywords: [
          "rapor",
          "özet",
          "ozet",
          "haftalık",
          "haftalik",
          "durum",
          "report",
          "summary",
          "weekly",
          "status",
        ],
        replies: [
          {
            id: "kw-erp-rep-report",
            sender: "assistant",
            text: {
              tr: "Özet taslağını dört başlıkta kurdum: tamamlanan işler, geciken siparişler, bakım kayıtları, açık onaylar. Bu demoda rakam gösterilmez; canlı sistemde başlıklar gerçek kayıtlarla dolar.",
              en: "I built the summary draft under four headings: completed jobs, delayed orders, maintenance records, open approvals. This demo shows no figures; in a live system the headings fill with real records.",
            },
            time: "08:21",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Komut sonucu", en: "Command result" },
          title: { tr: "Özet taslağı", en: "Summary draft" },
          body: {
            tr: "Dört başlıklı özet iskeleti hazırlandı.",
            en: "A four-heading summary skeleton was prepared.",
          },
          tags: [{ tr: "Özet", en: "Summary" }],
        },
      },
    ],
    fallbackReply: {
      tr: "Bu komutu tam anlayamadım. Şunları deneyebilirsiniz: 'bugünkü siparişler', 'stok durumu', 'yarınki işleri ekibe dağıt', 'makine bakım kaydı aç', 'sevkiyat hazırla' ya da 'haftalık özet'. Panel şu an kurgusal verilerle çalışıyor.",
      en: "I did not fully understand that command. You can try: 'today's orders', 'stock status', 'distribute tomorrow's jobs to the team', 'open a machine maintenance record', 'prepare shipping' or 'weekly summary'. The panel is running on fictional data.",
    },
  },
};
