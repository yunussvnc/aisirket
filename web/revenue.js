/* Gelir ekranı: /api/revenue verisini olduğu gibi gösterir; tahsilat ve olası
   gelir ayrımı korunur. Veri yoksa uydurulmaz, sıfır gösterilir. */
(() => {
  const money = new Intl.NumberFormat("tr-TR", {style: "currency", currency: "TRY", maximumFractionDigits: 0});
  const number = new Intl.NumberFormat("tr-TR");
  const STATES = {
    discovered: "Yeni aday", awaiting_approval: "Teklif onayında", qualified: "Nitelikli",
    hot: "Sıcak aday", opted_out: "İletişim kapalı", approved: "Onaylı", rejected: "Reddildi",
  };
  const $ = (selector) => document.querySelector(selector);
  const h = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  let days = 30;

  async function load() {
    const note = $("#gelir-note");
    if (!note) return;
    note.textContent = "Gelir verisi yükleniyor…";
    try {
      const response = await fetch(`/api/revenue?days=${days}`, {headers: {Accept: "application/json"}});
      if (response.status === 401) return;
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      render(data);
      const empty = data.leads.total === 0 && data.proposals.total === 0;
      note.textContent = empty
        ? "Henüz kayıtlı aday veya teklif yok. Rakamlar gerçek veriden gelir; örnek sayı üretilmez."
        : `Son güncelleme ${new Date().toLocaleTimeString("tr-TR", {hour: "2-digit", minute: "2-digit"})} · ${days} günlük görünüm · ${number.format(data.leads.recent)} yeni aday`;
    } catch (error) {
      note.textContent = `Gelir verisi alınamadı: ${error.message}`;
    }
  }

  function kpi(label, value, sub, accent) {
    const card = h("article", "rev-kpi glass");
    card.style.setProperty("--accent", accent);
    card.append(h("span", "kpi-label", label), h("strong", "rev-value", value), h("small", "", sub));
    return card;
  }

  function table(headers, rows) {
    const head = h("tr");
    headers.forEach((title) => head.append(h("th", "", title)));
    const body = h("table", "data-table");
    body.append(head);
    if (!rows.length) return h("p", "muted", "Kayıt yok.");
    rows.forEach((cells) => {
      const row = h("tr");
      cells.forEach((cell) => row.append(h("td", "", String(cell ?? "—"))));
      body.append(row);
    });
    const wrap = h("div", "table-wrap");
    wrap.append(body);
    return wrap;
  }

  function bars(rows, labels) {
    const root = h("div", "rev-bars");
    const max = Math.max(1, ...rows.map((row) => row.value));
    rows.forEach((row) => {
      const line = h("div", "rev-bar-row");
      const track = h("div", "rev-track");
      const fill = h("i");
      fill.style.width = `${(row.value / max) * 100}%`;
      track.append(fill);
      line.append(h("span", "", labels[row.key] || row.key), track, h("strong", "", number.format(row.value)));
      root.append(line);
    });
    return root;
  }

  function render(data) {
    const {leads, proposals, money: cash, labels} = data;
    $("#gelir-kpis").replaceChildren(
      kpi("Onaylı aylık", money.format(cash.approved_monthly_kurus / 100), "Tahsilat değil · taahhütsüz", "#5cf2a5"),
      kpi("Kapora tahsilatı", money.format(cash.deposits_kurus / 100), "Teklife bağlı banka referansı", "#3ee6ff"),
      kpi("Kapama oranı", `%${Math.round(proposals.close_rate * 100)}`, `${proposals.closed}/${proposals.total} teklif`, "#ffb547"),
      kpi("Açık teklif", number.format(proposals.awaiting), `Potansiyel ${money.format(cash.potential_kurus / 100)}`, "#9b7bff"),
      kpi("Sıcak aday", number.format(leads.hot), `${number.format(leads.total)} aday içinde`, "#ff5fa2"),
      kpi("Onay bekleyen iletişim", number.format(data.pending_drafts), "Taslaklar patron onayında", "#4d8dff"),
    );

    const funnel = h("div", "rev-bars");
    const stages = [
      ["Aday", leads.total], ["Sıcak aday", leads.hot], ["Teklif", proposals.total],
      ["Onaylanan", proposals.approved], ["Kapora yatırılan", proposals.closed],
    ];
    const max = Math.max(1, leads.total);
    stages.forEach(([label, value]) => {
      const row = h("div", "rev-bar-row");
      const track = h("div", "rev-track");
      const fill = h("i");
      fill.style.width = `${(value / max) * 100}%`;
      track.append(fill);
      row.append(h("span", "", label), track, h("strong", "", number.format(value)));
      funnel.append(row);
    });
    $("#gelir-funnel").replaceChildren(funnel);

    const sources = Object.entries(leads.by_source).map(([key, value]) => ({key, value}));
    $("#gelir-sources").replaceChildren(
      sources.length
        ? bars(sources, labels.sources)
        : h("p", "muted", "Kanal başına aday verisi yok."),
    );
    $("#gelir-proposals").replaceChildren(table(
      ["#", "İşletme", "Tutar", "Durum"],
      proposals.preview.map((row) => [
        row.id, row.name, money.format(row.price_kurus / 100), STATES[row.status] || row.status,
      ]),
    ));
    $("#gelir-leads").replaceChildren(table(
      ["İşletme", "Kanal", "Durum", "Tarih"],
      leads.preview.map((row) => [
        row.name, labels.sources[row.source] || row.source,
        STATES[row.status] || row.status, row.collected_at.slice(0, 10) || "—",
      ]),
    ));
    const items = Object.entries(data.definitions).map(([key, text]) =>
      h("li", "", `${key}: ${text}`));
    $("#gelir-definitions").replaceChildren(...items);
  }

  $("#gelir-refresh").addEventListener("click", load);
  $("#gelir-days").addEventListener("change", (event) => {
    days = Number(event.target.value) || 30;
    load();
  });
  document.addEventListener("hq:organization", load);
  document.addEventListener("hq:changed", () => {
    if (location.hash === "#gelir") load();
  });
  addEventListener("hashchange", () => {
    if (location.hash === "#gelir") load();
  });
})();
