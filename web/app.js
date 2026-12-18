const login = document.querySelector("#login");
const logout = document.querySelector("#logout");
const passwordButton = document.querySelector("#password");
const organization = document.querySelector("#organization");
const status = document.querySelector("#status");
const gate = document.querySelector("#gate");

function showLogin(visible) {
  login.hidden = !visible;
  gate.hidden = !visible;
  document.body.classList.toggle("is-gate", visible);
}

function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function person(employee) {
  const item = element("li", "");
  if (window.Avatars) item.append(window.Avatars.badge(employee.name, 40));
  item.append(
    element("strong", employee.name),
    element("span", employee.role),
    element("small", [employee.number, employee.active ? "Aktif" : "Pasif"].join(" · ")),
  );
  return item;
}

async function loadOrganization() {
  const response = await fetch("/api/organization");
  if (response.status === 401) {
    showLogin(true);
    logout.hidden = true;
    passwordButton.hidden = true;
    organization.hidden = true;
    document.dispatchEvent(new CustomEvent("hq:logout"));
    return;
  }
  if (!response.ok) throw new Error("Organizasyon bilgileri alınamadı.");
  const data = await response.json();
  const atlas = element("ul", "");
  atlas.append(...data.employees.filter((employee) => employee.department_id === null).map(person));
  document.querySelector("#atlas").replaceChildren(atlas);
  const departments = data.departments.map((department) => {
    const card = element("article", "");
    const roster = element("ul", "");
    roster.append(...data.employees.filter((employee) => employee.department_id === department.id).map(person));
    card.append(element("h2", department.name), roster);
    return card;
  });
  document.querySelector("#departments").replaceChildren(...departments);
  await Promise.all([loadGoals(), loadBusinesses(), loadCrm(), loadManagement()]);
  await loadOutreach().catch((error) => { document.querySelector("#outreach-note").textContent = `İletişim onayı yüklenemedi: ${error.message}`; });
  await loadPipeline().catch((error) => { document.querySelector("#pipeline").textContent = `Satış hattı yüklenemedi: ${error.message}`; });
  showLogin(false);
  logout.hidden = false;
  passwordButton.hidden = false;
  organization.hidden = false;
  document.dispatchEvent(new CustomEvent("hq:organization", {detail: data}));
}

login.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = login.querySelector("button");
  status.textContent = "";
  button.disabled = true;
  try {
    const response = await fetch("/api/session", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(Object.fromEntries(new FormData(login))),
    });
    if (!response.ok) throw new Error(response.status === 401 ? "Kullanıcı adı veya parola hatalı." : "Giriş yapılamadı.");
    login.reset();
    await loadOrganization();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

// Şifre değiştirme: yerel <dialog> (tarayıcı alert/confirm kullanılmaz); parolalar yalnız istek gövdesinde gider.
passwordButton.addEventListener("click", () => {
  const dialog = document.createElement("dialog");
  dialog.className = "wf-dialog";
  dialog.setAttribute("aria-labelledby", "pw-title");
  const form = document.createElement("form");
  form.method = "dialog";
  const heading = element("h2", "Şifre değiştir");
  heading.id = "pw-title";
  const field = (name, label) => {
    const wrap = element("label", label);
    const input = document.createElement("input");
    input.type = "password";
    input.name = name;
    input.required = true;
    input.minLength = name === "current_password" ? 1 : 16;
    input.maxLength = 256;
    input.autocomplete = name === "current_password" ? "current-password" : "new-password";
    wrap.append(input);
    return wrap;
  };
  const message = element("p", "");
  message.setAttribute("role", "status");
  const cancel = element("button", "Vazgeç");
  cancel.type = "button";
  cancel.className = "ghost";
  const save = element("button", "Kaydet");
  save.type = "submit";
  save.className = "primary";
  const row = element("div", "");
  row.className = "row";
  row.append(cancel, save);
  form.append(heading, element("p", "Yeni şifre en az 16 karakter olmalı."),
    field("current_password", "Mevcut şifre"), field("new_password", "Yeni şifre"), field("confirm", "Yeni şifre (tekrar)"),
    message, row);
  dialog.append(form);
  cancel.onclick = () => dialog.close();
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(form));
    if (values.new_password !== values.confirm) {
      message.textContent = "Yeni şifreler eşleşmiyor.";
      return;
    }
    save.disabled = true;
    message.textContent = "";
    try {
      const response = await fetch("/api/session/password", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({current_password: values.current_password, new_password: values.new_password}),
      });
      if (response.status === 401) { dialog.close(); await loadOrganization(); return; }
      if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(typeof detail.detail === "string" ? detail.detail : "Şifre değiştirilemedi.");
      }
      dialog.close();
      status.textContent = "Şifre değiştirildi; diğer oturumlar kapatıldı.";
    } catch (error) {
      message.textContent = error.message;
      save.disabled = false;
    }
  });
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
  form.querySelector("input").focus();
});

logout.addEventListener("click", async () => {
  try {
    const response = await fetch("/api/session", {method: "DELETE"});
    if (!response.ok) throw new Error("Çıkış yapılamadı.");
    await loadOrganization();
  } catch (error) {
    status.textContent = error.message;
  }
});

const evrenStatusLabels = {
  attempted: "Yanıt henüz kaydedilmedi",
  timeout: "Zaman aşımı",
  quota: "Kota veya erişim limiti",
  access_denied: "Erişim reddedildi",
  invalid_response: "Geçersiz sağlayıcı yanıtı",
  http_error: "Sağlayıcı HTTP hatası",
  transport_error: "Bağlantı hatası",
};

function evrenFailure(status) {
  return evrenStatusLabels[status] || "Bilinmeyen sağlayıcı durumu";
}

async function loadGoals() {
  const response = await fetch("/api/goals");
  if (!response.ok) throw new Error("Görevler alınamadı.");
  const goals = await response.json();
  const rows = goals.map((goal) => {
    const row = element("li", "");
    row.append(element("strong", goal.instruction));
    for (const task of goal.tasks) {
      if (task.kind === "mock_plan" && task.result?.startsWith("[EVREN] ")) {
        row.append(element("strong", "EVREN · gerçek çıkarım"));
      } else if (task.evren_status && task.evren_status !== "ok") {
        const fallback = task.result?.startsWith("[MOCK] ") ? " · MOCK plana geçildi"
          : task.result?.startsWith("[OLLAMA] ") ? " · Ollama planına geçildi" : "";
        row.append(element("strong", `EVREN · ${evrenFailure(task.evren_status)}${fallback}`));
      }
      row.append(element("span", `${task.kind} · ${task.status}${task.result ? " · " + task.result : ""}`));
    }
    const output = element("div", "");
    row.append(crmButton("Departman görevleri ve model kullanımı", () => loadAssignmentDetails(goal.id, output)), output);
    if (goal.tasks.some((task) => ["queued", "running"].includes(task.status))) {
      const cancel = element("button", "Bekleyen görevleri iptal et");
      cancel.onclick = () => displayErrors(async () => {
        const response = await fetch(`/api/goals/${goal.id}/tasks`, {method: "DELETE"});
        if (!response.ok) throw new Error("Görevler iptal edilemedi.");
        await loadGoals();
      });
      row.append(cancel);
    }
    return row;
  });
  document.querySelector("#goals").replaceChildren(...rows);
  document.dispatchEvent(new CustomEvent("hq:changed"));
}

async function displayErrors(action) {
  status.textContent = "";
  try { await action(); } catch (error) { status.textContent = error.message; }
}

const refreshGoals = document.querySelector("#refresh");
refreshGoals.onclick = () => displayErrors(async () => {
  refreshGoals.disabled = true;
  try {
    await loadGoals();
  } finally {
    refreshGoals.disabled = false;
  }
});

async function loadBusinesses() {
  const response = await fetch("/api/businesses");
  if (!response.ok) throw new Error("İşletmeler alınamadı.");
  const businesses = await response.json();
  document.querySelector("#businesses").replaceChildren(...businesses.map((business) => {
    const row = element("li", "");
    row.append(
      element("strong", business.name),
      element("span", [business.city, business.category, business.source].join(" · ")),
      element("span", `Fırsat puanı ${business.score}/100 · ${business.verification}`),
    );
    for (const finding of business.findings) {
      row.append(element("small", `${finding.evidence} · +${finding.points} puan`));
    }
    const demoControls = element("div", "");
    demoControls.className = "demo-controls";
    const select = element("select", "");
    select.setAttribute("aria-label", "Demo şablonu");
    for (const [value, label] of [["restaurant", "Restoran / kafe"], ["barber", "Berber"], ["beauty", "Güzellik merkezi"],
      ["dental", "Diş kliniği"], ["veterinary", "Veteriner"], ["wholesale", "Toptancı"], ["clinic", "Klinik"], ["generic", "Genel hizmet"]]) {
      const option = element("option", label);
      option.value = value;
      select.append(option);
    }
    const category = String(business.category || "").toLocaleLowerCase("tr-TR");
    select.value = /diş|dental/.test(category) ? "dental" : /veteriner|pet/.test(category) ? "veterinary"
      : /toptan/.test(category) ? "wholesale" : /berber/.test(category) ? "barber"
      : /güzellik|kuaför|salon|spa/.test(category) ? "beauty" : /klinik|doktor/.test(category) ? "clinic"
      : /kafe|cafe|restoran|lokanta|yemek/.test(category) ? "restaurant" : "generic";
    const preview = element("a", "Demo önizle");
    preview.target = "_blank";
    preview.rel = "noopener";
    const download = element("a", "ZIP indir");
    const automation = element("a", "WhatsApp randevu akışını dene");
    automation.target = "_blank";
    automation.rel = "noopener";
    const updateDemo = () => {
      const base = `/api/businesses/${business.id}/demo`;
      preview.href = `${base}?template=${select.value}`;
      download.href = `${base}.zip?template=${select.value}`;
      automation.href = `${base}?template=${select.value}#whatsapp`;
    };
    select.onchange = updateDemo;
    updateDemo();
    demoControls.append(select, preview, download, automation);
    row.append(demoControls);
    row.append(element("small", "Demodaki hizmet ve takvim örnektir. Gerçek WhatsApp mesajı gönderilmez."));
    const siteResult = element("div", "");
    siteResult.className = "demo-controls";
    siteResult.setAttribute("aria-live", "polite");
    const prepareSite = crmButton("Web sayfası hazırla", async () => {
      prepareSite.disabled = true;
      prepareSite.textContent = "Web sayfası hazırlanıyor…";
      siteResult.replaceChildren(element("small", "İşletmenin mevcut sitesi kontrol ediliyor."));
      try {
        const audit = await outreachRequest(`/api/businesses/${business.id}/site-audit`, "POST", {});
        if (audit.status !== "fetched") throw new Error("Mevcut site okunamadı. Yeni örnek demo için yukarıdaki önizlemeyi kullanın.");
        const draft = await outreachRequest(`/api/site-audits/${audit.id}/redesign`, "POST", {});
        const links = [["Web sayfasını önizle", "preview"], ["Kalite raporu", "report"], ["Web sitesi ZIP indir", "export.zip"]].map(([label, suffix]) => {
          const link = element("a", label);
          link.href = `/api/site-redesigns/${draft.id}/${suffix}`;
          link.target = "_blank";
          link.rel = "noopener";
          return link;
        });
        siteResult.replaceChildren(element("small", "Yeni taslak hazır. Bilgiler mevcut siteden alındı; yayımlanmadan önce kontrol edin."), ...links);
      } catch (error) {
        siteResult.replaceChildren(element("small", error.message));
      } finally {
        prepareSite.disabled = !business.website;
        prepareSite.textContent = "Web sayfası hazırla";
      }
    });
    prepareSite.disabled = !business.website;
    if (!business.website) prepareSite.title = "Mevcut siteden hazırlamak için işletmenin web adresi gerekli. Örnek demo kullanılabilir.";
    row.append(prepareSite, siteResult);
    if (business.source !== "mock") {
      row.append(crmButton("CRM’e ekle", async () => {
        await crmPost(`/api/leads/${business.id}`);
        await loadCrm();
      }));
    }
    return row;
  }));
}

async function submitBusiness(path, payload) {
  const response = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error("İşletme aktarımı başarısız.");
  const outcome = await response.json();
  document.querySelector("#business-import-result").textContent =
    `${outcome.imported} eklendi, ${outcome.duplicates} mükerrer kayıt.`;
  await loadBusinesses();
}

const discovery = document.querySelector("#mock-discovery");
discovery.onsubmit = (event) => {
  event.preventDefault();
  displayErrors(() => submitBusiness("/api/businesses/mock", Object.fromEntries(new FormData(discovery))));
};
document.querySelector("#import-business").onclick = () => displayErrors(async () => {
  const file = document.querySelector("#business-csv").files[0];
  if (!file || file.size > 250000) throw new Error("250 KB veya daha küçük bir CSV seçin.");
  await submitBusiness("/api/businesses/csv", {content: await file.text()});
});
function crmButton(label, action) {
  const button = element("button", label);
  button.onclick = () => displayErrors(action);
  return button;
}

async function crmPost(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: body && JSON.stringify(body),
  });
  if (!response.ok) throw new Error("CRM işlemi tamamlanamadı.");
}

async function loadCrm() {
  const response = await fetch("/api/leads");
  if (!response.ok) throw new Error("CRM kayıtları alınamadı.");
  const leads = await response.json();
  const columns = {
    discovered: "Yeni aday", awaiting_approval: "Onay bekliyor",
    qualified: "Nitelikli", opted_out: "İletişim kapalı", hot: "Sıcak aday",
  };
  const board = await Promise.all(Object.entries(columns).map(async ([status, name]) => {
    const column = element("section", "");
    column.append(element("h3", name));
    for (const lead of leads.filter((item) => item.status === status)) {
      const card = element("article", "");
      card.append(element("strong", lead.business_name));
      const path = `/api/leads/${lead.id}`;
      if (["discovered", "qualified"].includes(status)) {
        card.append(crmButton("Teklif taslağı oluştur", async () => {
          await crmPost(path + "/suggested-proposal");
          await loadCrm();
        }));
      }
      if (status === "awaiting_approval") {
        const drafts = await fetch(path + "/proposals");
        if (!drafts.ok) throw new Error("Teklifler alınamadı.");
        for (const draft of (await drafts.json()).filter((item) => item.status === status)) {
          card.append(element("p", draft.scope), element("p", new Intl.NumberFormat("tr-TR", {
            style: "currency", currency: "TRY",
          }).format(draft.price_kurus / 100)));
          for (const [decision, label] of [["approved", "Onayla"], ["rejected", "Reddet"]]) {
            card.append(crmButton(label, async () => {
              await crmPost(`${path}/proposals/${draft.id}/decision`, {status: decision});
              await loadCrm();
            }));
          }
        }
      }
      if (status !== "opted_out") {
        card.append(crmButton("İletişimi kapat", async () => {
          await crmPost(path + "/opt-out");
          await loadCrm();
        }));
      }
      const conversation = element("div", "");
      card.append(crmButton("Mock görüşmeyi aç", () => loadConversation(path, conversation)), conversation);
      column.append(card);
    }
    return column;
  }));
  document.querySelector("#crm").replaceChildren(...board);
}

const OUTREACH_STATUS = {
  draft: "Taslak", awaiting_approval: "Onay bekliyor", approved: "Onaylandı", sending: "Gönderiliyor",
  sent: "Gönderildi", sent_manual: "Elle gönderildi", failed: "Başarısız", unknown: "Belirsiz", rejected: "Reddedildi",
};
const OUTREACH_CHANNEL = {email: "E-posta", whatsapp: "WhatsApp"};

async function outreachRequest(path, method = "POST", data) {
  const response = await fetch(path, {
    method, headers: {"Content-Type": "application/json"}, body: data && JSON.stringify(data),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "İletişim işlemi tamamlanamadı.");
  return result;
}

// Düzenleme penceresi: yerel <dialog> + textarea (satır sonları korunur; tarayıcı prompt kullanılmaz).
function editOutreach(row) {
  const dialog = document.createElement("dialog");
  dialog.className = "wf-dialog";
  dialog.setAttribute("aria-labelledby", "out-edit-title");
  const form = document.createElement("form");
  form.method = "dialog";
  const heading = element("h2", "İletişim taslağını düzenle");
  heading.id = "out-edit-title";
  form.append(heading);
  let subject = null;
  if (row.channel === "email") {
    const wrap = element("label", "Konu");
    subject = document.createElement("input");
    subject.value = row.subject;
    subject.maxLength = 200;
    subject.required = true;
    wrap.append(subject);
    form.append(wrap);
  }
  const bodyWrap = element("label", "Gövde (çıkış satırı korunur)");
  const body = document.createElement("textarea");
  body.value = row.body;
  body.rows = 12;
  body.maxLength = 3600;
  body.required = true;
  bodyWrap.append(body);
  const message = element("p", "");
  message.setAttribute("role", "status");
  const cancel = element("button", "Vazgeç");
  cancel.type = "button";
  cancel.className = "ghost";
  const save = element("button", "Kaydet");
  save.type = "submit";
  save.className = "primary";
  const buttons = element("div", "");
  buttons.className = "row";
  buttons.append(cancel, save);
  form.append(bodyWrap, message, buttons);
  dialog.append(form);
  cancel.onclick = () => dialog.close();
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    save.disabled = true;
    try {
      const data = {body: body.value};
      if (subject) data.subject = subject.value;
      await outreachRequest(`/api/outreach/${row.id}`, "PATCH", data);
      dialog.close();
      await loadOutreach();
    } catch (error) {
      message.textContent = error.message;
    } finally {
      save.disabled = false;
    }
  });
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}

const RETRYABLE = ["smtp_auth", "smtp_connect"];

function outreachCard(row, channels) {
  const card = element("article", "");
  const channel = channels[row.channel] || {};
  const source = row.recipient_source ? ` (${row.recipient_source})` : "";
  card.append(
    element("strong", `${row.business_name || "İşletme"} · ${OUTREACH_CHANNEL[row.channel] || row.channel}`),
    element("small", `${OUTREACH_STATUS[row.status] || row.status} · alıcı: ${row.recipient || "-"}${source} · ${row.created_by || ""}`),
  );
  if (row.legacy_no_recipient) card.append(element("small", "Eski taslak – alıcı yok; onaylanamaz."));
  if (row.channel === "email") card.append(element("p", `Konu: ${row.subject}`));
  const text = element("p", row.body);
  text.className = "outreach-body";
  card.append(text);
  if (row.error_code) card.append(element("small", `Hata kodu: ${row.error_code}`));
  const actions = element("div", "");
  actions.className = "outreach-actions";
  const act = (label, path, method, data) => {
    actions.append(crmButton(label, async () => { await outreachRequest(path, method, data); await loadOutreach(); }));
  };
  const base = `/api/outreach/${row.id}`;
  if (row.status === "awaiting_approval" || row.status === "draft") {
    if (!row.legacy_no_recipient) act("Onayla", `${base}/approve`);
    act("Reddet", `${base}/reject`, "POST", {note: null});
    actions.append(crmButton("Düzenle", async () => editOutreach(row)));
  }
  if (row.status === "approved" && row.needs_reconfirm) {
    card.append(element("small", "Eski akışla, alıcı gösterilmeden onaylanmış. Alıcıyı kontrol edip yeniden onaylayın."));
    if (!row.legacy_no_recipient) act("Yeniden onayla", `${base}/approve`);
    act("Reddet", `${base}/reject`, "POST", {note: null});
  } else if (row.status === "approved") {
    if (row.channel === "email") {
      if (!channel.configured) card.append(element("small", "E-posta kanalı yapılandırılmadı; gönderim kapalı."));
      else if (!channel.sender_ready) card.append(element("small", "Gönderen kimliği eksik (OUTREACH_SENDER_NAME, OUTREACH_COMPANY)."));
      else act("Gönder", `${base}/send`);
    } else if (row.whatsapp_url && row.whatsapp_url.startsWith("https://wa.me/")) {
      const link = element("a", "WhatsApp'ta aç");
      link.href = row.whatsapp_url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      actions.append(link);
      act("Gönderdim", `${base}/mark-sent`);
    }
    act("Reddet", `${base}/reject`, "POST", {note: null});
  }
  if (row.status === "unknown") {
    card.append(element("small", "Gönderim sonucu belirsiz; otomatik tekrar edilmez. Gönderilmiş klasörünüzü kontrol edip seçin."));
    act("Gönderilmiş", `${base}/resolve`, "POST", {outcome: "sent"});
    act("Gönderilmemiş", `${base}/resolve`, "POST", {outcome: "not_sent"});
  }
  if (row.status === "failed") {
    if (RETRYABLE.includes(row.error_code)) act("Tekrar dene", `${base}/resolve`, "POST", {outcome: "retry"});
    act("Vazgeç", `${base}/resolve`, "POST", {outcome: "not_sent"});
  }
  if (actions.children.length) card.append(actions);
  return card;
}

async function loadOutreach() {
  const data = await outreachRequest("/api/outreach", "GET");
  const email = data.channels.email;
  const limitText = email.daily_limit == null ? "günlük sınır yok" : `günlük ${email.daily_limit}`;
  document.querySelector("#outreach-note").textContent = email.configured
    ? `E-posta hazır; bugün ${data.sent_today} gönderim (${limitText}). Satış hattı mesajları Atlas kural kapısından geçince otomatik gider; elle hazırlananlar onayınızla.`
    : "E-posta kanalı yapılandırılmadı (GMAIL_ADDRESS, GMAIL_APP_PASSWORD); WhatsApp bağlantısı kullanılabilir. Satış hattı mesajları Atlas kural kapısından geçince otomatik gider; elle hazırlananlar onayınızla.";
  const cards = data.items.map((row) => outreachCard(row, data.channels));
  document.querySelector("#outreach").replaceChildren(...(cards.length ? cards : [element("p", "Onay bekleyen iletişim yok.")]));
}

const PIPELINE_STATE = {running: "Çalışıyor", paused: "Duraklatıldı", disabled: "Kapalı (SALES_PIPELINE_ENABLED=1 değil)"};

async function loadPipeline() {
  const data = await outreachRequest("/api/sales-pipeline", "GET");
  const today = data.today;
  const lines = [
    element("strong", `Durum: ${PIPELINE_STATE[data.state] || data.state}`),
    element("p", `Bugün: ${today.sent}${data.daily_limit == null ? "" : "/" + data.daily_limit} gönderildi · ${today.approved} Atlas onayı · ${today.rejected} ret · ${today.queued} sırada · ${today.replies} yanıt`),
    element("small", data.in_send_window ? "Gönderim penceresi açık (hafta içi 11:30-17:00)." : "Gönderim penceresi kapalı (hafta içi 11:30-17:00)."),
  ];
  if (data.pause_reason) lines.push(element("p", `Duraklatma nedeni: ${data.pause_reason}`));
  if (data.last_error) lines.push(element("small", `Son gönderim hatası: ${data.last_error}`));
  const paused = data.kill_switch || data.auto_paused;
  lines.push(crmButton(paused ? "Hattı devam ettir" : "Acil durdur", async () => {
    await outreachRequest("/api/sales-pipeline/switch", "POST", {paused: !paused});
    await loadPipeline();
  }));
  lines.push(element("small", data.auto_send
    ? "Otomatik gönderim AÇIK: Atlas onaylı taslaklar pencerede kendiliğinden gider."
    : `Otomatik gönderim KAPALI: ${today.queued} onaylı taslak gönderime hazır bekliyor.`));
  if (!data.auto_send_env || !data.auto_send) {
    lines.push(crmButton(data.auto_send ? "Otomatik gönderimi kapat" : "Otomatik gönderimi aç", async () => {
      await outreachRequest("/api/sales-pipeline/auto-send", "POST", {enabled: !data.auto_send});
      await loadPipeline();
    }));
  }
  const report = data.last_report;
  lines.push(element("h3", report ? `Son gün sonu raporu (${report.day})` : "Son gün sonu raporu"));
  const text = element("p", report ? report.text : "Henüz rapor yok.");
  text.className = "outreach-body";
  lines.push(text);
  document.querySelector("#pipeline").replaceChildren(...lines);
}

async function managementRequest(path, method = "GET", data) {
  const response = await fetch(path, {
    method, headers: {"Content-Type": "application/json"}, body: data && JSON.stringify(data),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : "İşlem tamamlanamadı.");
  }
  return response.status === 204 ? null : response.json();
}

function managementForm(fields, label, action) {
  const form = element("form", "");
  for (const [name, text, type] of fields) {
    const title = element("label", text);
    const input = document.createElement("input");
    input.name = name;
    input.type = type;
    input.required = true;
    if (type === "number") input.min = "0";
    title.append(input);
    form.append(title);
  }
  const submit = element("button", label);
  form.append(submit);
  form.onsubmit = (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(form));
    submit.disabled = true;
    displayErrors(async () => {
      try { await action(values); }
      finally { submit.disabled = false; }
    });
  };
  return form;
}

async function loadOpportunities() {
  const root = document.querySelector("#opportunities");
  const rows = await managementRequest("/api/opportunities");
  const list = element("ul", "");
  for (const row of rows) {
    const item = element("li", "");
    const link = element("a", row.title);
    link.href = row.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    const output = element("p", "");
    output.setAttribute("role", "status");
    item.append(link, managementForm([["skills", "CV becerileri, virgülle ayırın", "text"]],
      "Becerileri eşleştir", async (values) => {
        const result = await managementRequest(`/api/opportunities/${row.id}/match`, "POST", {
          skills: values.skills.split(",").map((skill) => skill.trim()).filter(Boolean),
        });
        output.textContent = `${result.score}/100 · ${result.draft}`;
      }), output);
    list.append(item);
  }
  root.replaceChildren(managementForm([
    ["title", "İlan başlığı", "text"], ["source_url", "Kaynak bağlantısı", "url"],
    ["skills", "Gerekli beceriler, virgülle ayırın", "text"],
  ], "Fırsatı kaydet", async (values) => {
    await managementRequest("/api/opportunities", "POST", {
      ...values, skills: values.skills.split(",").map((skill) => skill.trim()).filter(Boolean),
    });
    await loadOpportunities();
  }), rows.length ? list : element("p", "Henüz kayıtlı fırsat yok."));
}

async function loadFinance() {
  const root = document.querySelector("#finance");
  const totals = await managementRequest("/api/finance");
  const money = new Intl.NumberFormat("tr-TR", {style: "currency", currency: "TRY"});
  const report = element("ul", "");
  const labels = {
    limit_kurus: "Bütçe limiti", available_kurus: "Kullanılabilir bütçe", reserved_kurus: "Rezerve",
    spent_kurus: "Gider", received_kurus: "Tahsilat", potential_kurus: "Teklif potansiyeli", net_cash_kurus: "Net nakit",
  };
  for (const [key, label] of Object.entries(labels)) {
    report.append(element("li", label + " · " + money.format(totals[key] / 100)));
  }
  const tokens = await managementRequest("/api/token-budgets");
  const tokenSummary = element("ul", "");
  for (const scope of [{id: 0, name: "Şirket", ...tokens.company}, ...tokens.departments]) {
    const item = element("li", `${scope.name} · ${scope.reported_tokens}/${scope.limit_tokens} token · ${scope.reserved_tokens} ayrılmış`);
    item.append(managementForm([["limit", scope.name + " günlük token limiti", "number"]],
      "Token limitini kaydet", async ({limit}) => {
        await managementRequest(`/api/token-budgets/${scope.id}`, "PUT", {limit_tokens: Number(limit)});
        await loadFinance();
      }));
    tokenSummary.append(item);
  }
  root.replaceChildren(report, element("h3", "Günlük token bütçeleri (UTC)"), tokenSummary,
    managementForm([["limit_kurus", "Bütçe limiti (kuruş)", "number"]], "Bütçeyi kaydet", async (values) => {
      await managementRequest("/api/finance/budget", "PUT", {limit_kurus: Number(values.limit_kurus)});
      await loadFinance();
    }),
    managementForm([["reference", "Tahsilat referansı", "text"], ["amount_kurus", "Tutar (kuruş)", "number"]],
      "Tahsilatı kaydet", async (values) => {
        await managementRequest("/api/finance/entries?kind=payment", "POST", {
          reference: values.reference, amount_kurus: Number(values.amount_kurus),
        });
        await loadFinance();
      }));
}

async function loadOperations() {
  const root = document.querySelector("#operations");
  const state = await managementRequest("/api/operations");
  root.replaceChildren(
    element("p", state.stopped ? "Operasyon durduruldu." : "Operasyon etkin."),
    element("p", state.due_at ? "Sonraki görev · " + new Date(state.due_at).toLocaleString("tr-TR") : "Zamanlanmış görev yok."),
    ...(state.legacy_suppressed ? [element("p", "Bu tek talimatlı zamanlayıcı şu an çalışmaz: planlı operasyonlar etkin (" +
      state.suppressed_by.join(", ") + "). Eski zamanlayıcıyı kullanmak için önce planlı operasyonları (Zamanlamalar bölümü) kapatın.")] : []),
    crmButton(state.stopped ? "Operasyonu sürdür" : "Acil durdur", async () => {
      await managementRequest("/api/operations/stop", "PUT", {stopped: !state.stopped});
      await loadOperations();
    }),
    managementForm([["instruction", "Zamanlanacak görev", "text"], ["interval_seconds", "Aralık (saniye)", "number"]],
      "Zamanlamayı kaydet", async (values) => {
        await managementRequest("/api/operations/schedule", "PUT", {
          instruction: values.instruction, interval_seconds: Number(values.interval_seconds),
        });
        await loadOperations();
      }));
  if (state.due_at) root.append(crmButton("Zamanlamayı kaldır", async () => {
    await managementRequest("/api/operations/schedule", "DELETE");
    await loadOperations();
  }));
}

async function loadConversation(leadPath, root) {
  const path = leadPath + "/conversation";
  const rows = await managementRequest(path);
  const messages = element("ul", "");
  const states = {received: "Gelen", awaiting_approval: "Onay bekliyor", mock_sent: "Mock gönderim"};
  for (const row of rows) {
    const message = element("li", states[row.state] + " · " + row.body);
    if (row.state === "awaiting_approval") {
      const approval = element("label", "İletişim iznini doğruladım");
      const checkbox = element("input", "");
      checkbox.type = "checkbox";
      approval.prepend(checkbox);
      message.append(approval, crmButton("Mock gönderimi onayla", async () => {
        if (!checkbox.checked) throw new Error("Önce iletişim iznini doğrulayın.");
        await managementRequest(`${path}/${row.id}/approve`, "POST", {consent_confirmed: true});
        await loadConversation(leadPath, root);
      }));
    }
    messages.append(message);
  }
  const form = (direction, label, field) => managementForm([["body", field, "text"]], label, async ({body}) => {
    await managementRequest(path, "POST", {direction, body});
    await loadConversation(leadPath, root);
  });
  root.replaceChildren(messages, form("inbound", "Gelen mesajı kaydet", "Gelen mock mesaj"),
    form("outbound", "Giden taslak hazırla", "Giden mock mesaj"));
}

async function loadAssignmentDetails(goalId, root) {
  const [assignments, usage] = await Promise.all([
    managementRequest(`/api/goals/${goalId}/assignments`),
    managementRequest(`/api/goals/${goalId}/provider-usage`),
  ]);
  const records = element("ul", "");
  const states = {assigned: "Atandı", completed: "Tamamlandı", failed: "Başarısız", cancelled: "İptal edildi"};
  for (const assignment of assignments) {
    const item = element("li", `${assignment.department} · ${states[assignment.status]} · ${assignment.instruction}`);
    if (assignment.output) item.append(element("p", assignment.output));
    if (assignment.status === "assigned" && !assignment.execution_task_id) {
      item.append(crmButton("EVREN incelemesini sıraya al", async () => {
        await managementRequest(`/api/assignments/${assignment.id}/run`, "POST");
        await loadAssignmentDetails(goalId, root);
      }));
      for (const [status, label] of [["completed", "Sonucu kaydet"], ["failed", "Başarısızlığı kaydet"]]) {
        item.append(managementForm([["output", label === "Sonucu kaydet" ? "Departman çıktısı" : "Hata açıklaması", "text"]],
          label, async ({output}) => {
            await managementRequest(`/api/assignments/${assignment.id}/result`, "PUT", {status, output});
            await loadAssignmentDetails(goalId, root);
          }));
      }
    }
    records.append(item);
  }
  const model = element("p", usage.length ? usage.map((item) =>
    `EVREN · ${item.model} · ${item.status === "ok" ? "Gerçek yanıt" : evrenFailure(item.status)} · ${item.total_tokens ?? "Token bilgisi yok"} token`
  ).join(" | ") : "Bu hedef için EVREN çağrısı kaydedilmedi.");
  root.replaceChildren(model, assignments.length ? records : element("p", "Departman görevi yok."));
}

async function loadManagement() {
  await Promise.all([loadOpportunities(), loadFinance(), loadOperations(),
    typeof loadStudio === "function" ? loadStudio() : null]);
}

const theme = document.querySelector("#theme");
function setTheme(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  theme.textContent = dark ? "Açık tema" : "Koyu tema";
  theme.setAttribute("aria-pressed", String(dark));
}
function storedTheme() {
  try { return localStorage.getItem("company-theme"); } catch { return null; }
}
setTheme(storedTheme() !== "light");
theme.onclick = () => {
  const dark = document.documentElement.dataset.theme !== "dark";
  try { localStorage.setItem("company-theme", dark ? "dark" : "light"); } catch { /* tercih kaydedilemedi */ }
  setTheme(dark);
};

displayErrors(loadOrganization);
