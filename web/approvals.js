/* Onaylar sayfası: patron kararlarını kategorilere ayırır; her kart kime/neye ait
   olduğunu, metnini ve "onaylarsan ne olur" cümlesini açıkça gösterir. Tüm veriler
   textContent ile yazılır; eylemler mevcut onay uç noktalarını çağırır. */
(() => {
  const $ = (selector) => document.querySelector(selector);
  let active = false;
  let generation = 0;
  let data = null;
  let selected = null;
  let userPicked = false;
  let timer = null;
  let flashTimer = null;
  let selfChange = false;

  const APPROVE_LABELS = {
    email: "E-postayı onayla",
    whatsapp: "Mesajı onayla",
    report: "Raporu onayla",
    proposal: "Teklifi onayla",
    social: "Yayını onayla",
    tool: "Aracı onayla",
    decision: "Kararı onayla",
  };
  const REDUNDANT_META = new Set([
    "Onay bekliyor", "Atlas onayladı", "Gönderim sırasında", "Sen onayladın", "Gönderime hazır",
    "Yeniden onay gerekli", "Sonuç belirsiz", "Başarısız", "Onaylandı", "Gönderilmeyi bekliyor",
  ]);
  const KIND_NAMES = {
    email: "E-posta", whatsapp: "WhatsApp mesajı", report: "Rapor", proposal: "Teklif",
    social: "Instagram içeriği", tool: "Araç isteği", decision: "Toplantı kararı",
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function formatDate(value) {
    if (!value) return "";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString("tr-TR", {day: "numeric", month: "long", hour: "2-digit", minute: "2-digit"});
  }

  function recipientSource(value) {
    if (value === "kayıt") return "işletme kaydı";
    if (value === "site") return "işletmenin web sitesi";
    return "";
  }

  async function request(path, method = "GET", body) {
    const headers = {Accept: "application/json"};
    if (method !== "GET") headers["Content-Type"] = "application/json";
    const response = await fetch(path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = result.detail;
      throw new Error(typeof detail === "string" ? detail : "İşlem tamamlanamadı.");
    }
    return result;
  }

  function showFlash(text, tone) {
    const node = $("#appr-note");
    if (!node) return;
    node.textContent = text;
    node.dataset.tone = tone === "red" ? "red" : "green";
    node.hidden = false;
    clearTimeout(flashTimer);
    flashTimer = setTimeout(() => { node.hidden = true; }, tone === "red" ? 12000 : 8000);
  }

  function hideFlash() {
    const node = $("#appr-note");
    if (node) { node.hidden = true; node.textContent = ""; }
    clearTimeout(flashTimer);
  }

  // ---------------------------------------------------------------- veri yükleme
  function bestCategory(categories) {
    const withPending = categories.find((row) => row.pending > 0);
    const withQueued = categories.find((row) => row.queued.length > 0);
    return (withPending || withQueued || categories[0] || {}).key || "email";
  }

  function chooseCategory() {
    const categories = data?.categories || [];
    if (!categories.length) return;
    if (!selected || !categories.some((row) => row.key === selected)) {
      selected = bestCategory(categories);
      userPicked = false;
      return;
    }
    if (userPicked) return;
    const current = categories.find((row) => row.key === selected);
    if (current && !current.pending && !current.queued.length) selected = bestCategory(categories);
  }

  function loadingView() {
    $("#appr-summary").textContent = "Onaylar yükleniyor…";
    $("#appr-tabs").replaceChildren();
    $("#appr-body").replaceChildren(el("p", "appr-empty", "Onaylar yükleniyor…"));
  }

  async function load() {
    if (!active) return;
    const own = ++generation;
    if (!data) loadingView();
    try {
      const result = await request("/api/approvals");
      if (!active || own !== generation) return;
      data = result;
      chooseCategory();
      render();
    } catch (error) {
      if (!active || own !== generation) return;
      if (!data) {
        $("#appr-summary").textContent = "Onaylar yüklenemedi.";
        const retry = el("button", "ghost", "Tekrar dene");
        retry.type = "button";
        retry.addEventListener("click", () => load());
        $("#appr-body").replaceChildren(el("p", "appr-empty", error.message), retry);
      } else {
        showFlash("Yenilenemedi: " + error.message, "red");
      }
    }
  }

  // ---------------------------------------------------------------- çizim
  function render() {
    if (!data) return;
    const categories = data.categories || [];
    const current = categories.find((row) => row.key === selected) || categories[0];
    if (!current) return;
    const queuedTotal = categories.reduce((sum, row) => sum + row.queued.length, 0);
    const summary = $("#appr-summary");
    if (data.total) {
      summary.textContent = `Şu an ${data.total} karar seni bekliyor` +
        (queuedTotal ? ` · ayrıca ${queuedTotal} iletişim gönderim sırasında bekliyor.` : ".");
    } else if (queuedTotal) {
      summary.textContent = `Onay bekleyen karar yok · ${queuedTotal} iletişim gönderim sırasında bekliyor.`;
    } else {
      summary.textContent = "Onay bekleyen bir şey yok. Her şey temiz.";
    }
    renderTabs(categories, current.key);
    renderBody(current);
  }

  function selectCategory(key, byUser) {
    selected = key;
    userPicked = Boolean(byUser);
    if (!data) return;
    const categories = data.categories || [];
    const current = categories.find((row) => row.key === selected);
    if (!current) return;
    renderTabs(categories, current.key);
    renderBody(current);
  }

  function renderTabs(categories, current) {
    const tabs = $("#appr-tabs");
    tabs.replaceChildren(...categories.map((row) => {
      const button = el("button", "appr-tab");
      button.type = "button";
      button.id = `appr-tab-${row.key}`;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-selected", row.key === current ? "true" : "false");
      button.setAttribute("aria-controls", "appr-body");
      button.tabIndex = row.key === current ? 0 : -1;
      const count = el("span", "appr-tab-count", String(row.pending));
      count.dataset.tone = row.pending ? "amber" : "muted";
      button.append(el("span", "appr-tab-label", row.short_label), count);
      if (row.queued.length) button.append(el("span", "appr-tab-queued", `+${row.queued.length} sırada`));
      button.title = `${row.label}: ` + (row.pending ? `${row.pending} onay bekliyor` : "bekleyen yok") +
        (row.queued.length ? `, ${row.queued.length} gönderim sırasında` : "");
      button.addEventListener("click", () => selectCategory(row.key, true));
      button.addEventListener("keydown", (event) => {
        const keys = ["ArrowRight", "ArrowLeft", "Home", "End"];
        if (!keys.includes(event.key)) return;
        event.preventDefault();
        const index = categories.indexOf(row);
        let next = index;
        if (event.key === "ArrowRight") next = (index + 1) % categories.length;
        if (event.key === "ArrowLeft") next = (index - 1 + categories.length) % categories.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = categories.length - 1;
        selectCategory(categories[next].key, true);
        const target = document.getElementById(`appr-tab-${categories[next].key}`);
        if (target) target.focus();
      });
      return button;
    }));
  }

  function renderBody(category) {
    const body = $("#appr-body");
    body.setAttribute("aria-labelledby", `appr-tab-${category.key}`);
    body.replaceChildren();

    const head = el("div", "appr-cat-head");
    const text = el("div", "appr-cat-text");
    text.append(el("h2", "", category.label), el("p", "appr-cat-desc", category.description));
    const badge = el("span", "pill", category.pending ? `${category.pending} karar bekliyor` : "Bekleyen yok");
    badge.dataset.tone = category.pending ? "amber" : "muted";
    head.append(text, badge);
    body.append(head);

    if (category.items.length) {
      const list = el("div", "appr-cards");
      for (const item of category.items) list.append(card(item, false));
      body.append(list);
    } else {
      body.append(el("p", "appr-empty", "Bu kategoride onay bekleyen yok."));
    }

    if (category.queued.length) {
      const queue = el("section", "appr-queue");
      queue.setAttribute("aria-label", category.queued_label || "Gönderim sırasında");
      queue.append(el("h3", "appr-queue-title", category.queued_label || "Gönderim sırasında"));
      if (category.queued_note) queue.append(el("p", "appr-queue-note", category.queued_note));
      const list = el("div", "appr-cards");
      for (const item of category.queued) list.append(card(item, true));
      queue.append(list);
      body.append(queue);
    }
  }

  function statusPill(item, queued) {
    if (queued) {
      if (item.queued_kind === "auto") return ["Atlas onayladı · sırada", "cyan"];
      if (item.queued_kind === "manual") return ["Sen onayladın · gönderime hazır", "green"];
      return ["Onaylandı · gönderilmeyi bekliyor", "green"];
    }
    if (item.status === "unknown") return ["Sonuç belirsiz", "amber"];
    if (item.status === "failed") return ["Başarısız", "red"];
    if (item.needs_reconfirm) return ["Yeniden onay gerekli", "amber"];
    return ["Onay bekliyor", "amber"];
  }

  function contextRows(item) {
    const rows = [];
    const source = item.recipient_source ? ` · ${recipientSource(item.recipient_source)}` : "";
    if (item.kind === "email") {
      rows.push(["Kime", `${item.to || "Alıcı yok"}${source}`]);
      rows.push(["Konu", item.subject || "—"]);
    } else if (item.kind === "whatsapp") {
      rows.push(["Numara", `${item.to || "Numara yok"}${source}`]);
    } else if (item.kind === "report") {
      rows.push(["Hedef", `${item.reference || ""} ${item.instruction || ""}`.trim()]);
    } else if (item.kind === "proposal") {
      rows.push(["Fiyat", item.price_text || "—"]);
    } else if (item.kind === "social") {
      rows.push(["Planlanan saat", item.scheduled_at ? formatDate(item.scheduled_at) : "Planlanmadı"]);
    }
    return rows.filter(([, value]) => value);
  }

  function card(item, queued) {
    const node = el("article", "appr-card" + (queued ? " is-queued" : ""));
    node.dataset.kind = item.kind;
    node.dataset.id = item.id;

    const head = el("header", "appr-card-head");
    const titles = el("div", "appr-titles");
    titles.append(el("h3", "appr-title", item.title));
    const [pillText, pillTone] = statusPill(item, queued);
    const pill = el("span", "pill appr-pill", pillText);
    pill.dataset.tone = pillTone;
    titles.append(pill);
    head.append(titles);

    const metaItems = (item.meta || []).filter((text) => text && !REDUNDANT_META.has(text) &&
      !(item.kind === "proposal" && text === item.price_text));
    if (metaItems.length) {
      const meta = el("div", "appr-meta");
      for (const text of metaItems) meta.append(el("span", "appr-chip", text));
      head.append(meta);
    }
    node.append(head);

    const rows = contextRows(item);
    if (rows.length) {
      const dl = el("dl", "appr-facts");
      for (const [label, value] of rows) {
        const group = el("div", "appr-fact");
        group.append(el("dt", "", label), el("dd", "", value));
        dl.append(group);
      }
      node.append(dl);
    }

    if (item.kind === "social" && item.asset_id) {
      const media = el("div", "appr-media");
      if (item.media_type === "REELS") {
        const video = document.createElement("video");
        video.src = `/api/social/assets/${item.asset_id}`;
        video.controls = true;
        video.preload = "metadata";
        media.append(video);
      } else {
        const img = document.createElement("img");
        img.src = `/api/social/assets/${item.asset_id}`;
        img.alt = "Gönderi önizlemesi";
        img.loading = "lazy";
        media.append(img);
      }
      node.append(media);
    }

    const content = el("div", "appr-content");
    if (item.kind === "tool") {
      content.append(el("pre", "appr-code", item.body || item.summary || ""));
    } else if (item.kind === "decision") {
      content.append(el("p", "appr-lead", item.body || item.summary || ""));
    } else {
      const summary = item.summary || item.body || "";
      if (summary) content.append(el("p", "appr-preview", summary));
      if (item.body && item.body !== summary) {
        const details = document.createElement("details");
        details.className = "appr-full";
        const summaryNode = document.createElement("summary");
        summaryNode.textContent = {
          report: "Raporun tamamını oku",
          proposal: "Teklif kapsamının tamamını oku",
          social: "Açıklamanın tamamını oku",
        }[item.kind] || "Mesajın tamamını oku";
        const pre = el("pre", "appr-full-text" + (item.kind === "report" ? " is-report" : ""), item.body);
        details.append(summaryNode, pre);
        content.append(details);
      }
    }
    node.append(content);

    const effect = el("div", "appr-effect");
    effect.append(
      el("span", "appr-effect-label", queued ? "Ne oluyor?" : "Onaylarsan ne olur?"),
      el("p", "", item.effect || ""),
    );
    node.append(effect);

    if (item.note) node.append(el("p", "appr-warn", item.note));

    const actions = el("div", "appr-actions");
    for (const action of item.actions || []) actions.append(actionNode(item, action));
    if (actions.children.length) node.append(actions);
    return node;
  }

  // ---------------------------------------------------------------- eylemler
  function approveLabel(item) {
    if (item.needs_reconfirm) return "Yeniden onayla";
    return APPROVE_LABELS[item.kind] || "Onayla";
  }

  function actionNode(item, action) {
    if (action === "open_whatsapp") {
      if (!item.whatsapp_url || !String(item.whatsapp_url).startsWith("https://wa.me/")) {
        return el("span", "appr-missing", "WhatsApp bağlantısı hazır değil.");
      }
      const link = el("a", "appr-btn primary", "WhatsApp'ta aç");
      link.href = item.whatsapp_url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      return link;
    }
    const button = el("button", "appr-btn");
    button.type = "button";
    const labels = {
      send: "Gönder", reject: "Reddet", edit: "Düzenle", mark_sent: "Gönderdim",
      resolve_sent: "Gönderilmiş işaretle", resolve_not_sent: "Gönderilmemiş işaretle",
      retry: "Tekrar dene", cancel: "Yayını iptal et",
    };
    let label = action === "approve" ? approveLabel(item) : (labels[action] || action);
    if (action === "resolve_not_sent" && item.status === "failed") label = "Vazgeç";
    button.textContent = label;
    if (["approve", "send", "retry"].includes(action)) button.classList.add("primary");
    if (action === "mark_sent") button.classList.add("appr-btn-good");
    if (["reject", "cancel"].includes(action)) button.classList.add("appr-btn-danger");
    if (action === "edit") button.classList.add("ghost");
    button.addEventListener("click", () => {
      if (action === "edit") { openEdit(item); return; }
      runAction(item, action, button);
    });
    return button;
  }

  function confirmFor(item, action) {
    if (action === "send") {
      return {
        title: "E-posta şimdi gönderilsin mi?",
        text: `${item.to} adresine "${item.subject || "konusuz"}" konulu e-posta hemen gönderilecek. Gönderimden sonra geri alınamaz.`,
        okLabel: "Evet, gönder",
      };
    }
    if (action === "reject") {
      const what = KIND_NAMES[item.kind] || "Öğe";
      const extra = item.kind === "decision" ? " Karar bir kez verilir ve geri alınamaz." : "";
      return {
        title: `${what} reddedilsin mi?`,
        text: `Reddettiğin öğe onay listesinden kalkar.${extra}`,
        okLabel: "Evet, reddet",
        danger: true,
      };
    }
    if (action === "cancel") {
      return {
        title: "Yayın iptal edilsin mi?",
        text: "Bu içerik Instagram'da yayımlanmayacak; iptal edilmiş olarak kalır.",
        okLabel: "Evet, iptal et",
        danger: true,
      };
    }
    if (action === "approve" && item.kind === "decision") {
      return {
        title: "Karar onaylansın mı?",
        text: `"${item.body || item.summary}" kararı onaylanacak. Bu karar bir kez verilir ve geri alınamaz.`,
        okLabel: "Evet, onayla",
      };
    }
    if (action === "approve" && item.kind === "social") {
      const when = item.scheduled_at ? formatDate(item.scheduled_at) + " saatinde" : "onaydan sonra";
      return {
        title: "Yayın onaylansın mı?",
        text: `Bu içerik Instagram hesabında ${when} yayımlanacak. Yayından önce istediğin zaman iptal edebilirsin.`,
        okLabel: "Evet, yayınla",
      };
    }
    return null;
  }

  function confirmAction(spec) {
    return new Promise((resolve) => {
      const dialog = document.createElement("dialog");
      dialog.className = "wf-dialog";
      dialog.setAttribute("aria-labelledby", "appr-confirm-title");
      const form = document.createElement("form");
      const heading = el("h2", "", spec.title);
      heading.id = "appr-confirm-title";
      const row = el("div", "row");
      const cancel = el("button", "ghost", "Vazgeç");
      cancel.type = "button";
      const ok = el("button", spec.danger ? "danger" : "primary", spec.okLabel || "Onayla");
      ok.type = "submit";
      row.append(cancel, ok);
      form.append(heading, el("p", "", spec.text), row);
      dialog.append(form);
      cancel.onclick = () => dialog.close("cancel");
      form.addEventListener("submit", (event) => { event.preventDefault(); dialog.close("ok"); });
      dialog.addEventListener("close", () => { dialog.remove(); resolve(dialog.returnValue === "ok"); });
      document.body.append(dialog);
      dialog.showModal();
    });
  }

  async function perform(item, action) {
    if (item.kind === "email" || item.kind === "whatsapp") {
      const base = `/api/outreach/${item.outreach_id}`;
      if (action === "approve") {
        await request(`${base}/approve`, "POST", {});
        return item.channel === "email"
          ? "E-posta onaylandı. Şimdi 'Gönder' düğmesiyle yollayabilirsin."
          : "Mesaj onaylandı. 'WhatsApp'ta aç' ile kendi telefonundan gönder, sonra 'Gönderdim' işaretle.";
      }
      if (action === "reject") {
        await request(`${base}/reject`, "POST", {note: null});
        return item.kind === "email" ? "E-posta reddedildi." : "WhatsApp mesajı reddedildi.";
      }
      if (action === "send") {
        const result = await request(`${base}/send`, "POST", {});
        return result.status === "sent" ? "E-posta gönderildi." : "Gönderim tamamlandı; son durum listede güncellendi.";
      }
      if (action === "mark_sent") {
        await request(`${base}/mark-sent`, "POST", {});
        return "Mesaj 'gönderildi' olarak işaretlendi.";
      }
      if (action === "resolve_sent") {
        await request(`${base}/resolve`, "POST", {outcome: "sent"});
        return "Gönderilmiş olarak işaretlendi.";
      }
      if (action === "resolve_not_sent") {
        await request(`${base}/resolve`, "POST", {outcome: "not_sent"});
        return item.status === "failed" ? "Vazgeçildi." : "Gönderilmemiş olarak işaretlendi.";
      }
      if (action === "retry") {
        await request(`${base}/resolve`, "POST", {outcome: "retry"});
        return "Gönderim yeniden sıraya alındı.";
      }
    }
    if (item.kind === "report") {
      await request(`/api/workforce/goals/${item.goal_id}/decision`, "POST", {
        decision: action === "approve" ? "approved" : "rejected", note: null,
      });
      return action === "approve" ? "Rapor onaylandı." : "Rapor reddedildi.";
    }
    if (item.kind === "proposal") {
      await request(`/api/leads/${item.lead_id}/proposals/${item.proposal_id}/decision`, "POST", {
        status: action === "approve" ? "approved" : "rejected",
      });
      return action === "approve" ? "Teklif onaylandı; aday 'Nitelikli' aşamasına geçti." : "Teklif reddedildi.";
    }
    if (item.kind === "social") {
      if (action === "approve") {
        await request(`/api/social/posts/${item.post_id}/approve`, "POST", {});
        return "Yayın onaylandı. Planlanan saatte Instagram'da paylaşılacak.";
      }
      if (action === "cancel") {
        await request(`/api/social/posts/${item.post_id}/cancel`, "POST", {});
        return "Yayın iptal edildi.";
      }
    }
    if (item.kind === "tool") {
      await request(`/api/workforce/tool-calls/${item.tool_call_id}/decision`, "POST", {
        status: action === "approve" ? "approved" : "rejected",
      });
      return "Araç kararı kaydedildi. Dış işlem yapılmaz.";
    }
    if (item.kind === "decision") {
      await request(`/api/workforce/meetings/${item.meeting_id}/decisions/${item.decision_id}`, "POST", {
        status: action === "approve" ? "approved" : "rejected",
      });
      return action === "approve" ? "Karar onaylandı." : "Karar reddedildi.";
    }
    throw new Error("Bu işlem bu sayfada desteklenmiyor.");
  }

  async function runAction(item, action, button) {
    const spec = confirmFor(item, action);
    if (spec && !(await confirmAction(spec))) return;
    const original = button.textContent;
    button.disabled = true;
    button.textContent = "İşleniyor…";
    try {
      const message = await perform(item, action);
      userPicked = false;
      showFlash(message, "green");
      selfChange = true;
      document.dispatchEvent(new CustomEvent("hq:changed"));
      selfChange = false;
      await load();
    } catch (error) {
      showFlash(error.message, "red");
      button.disabled = false;
      button.textContent = original;
    }
  }

  function openEdit(item) {
    const dialog = document.createElement("dialog");
    dialog.className = "wf-dialog";
    dialog.setAttribute("aria-labelledby", "appr-edit-title");
    const form = document.createElement("form");
    const heading = el("h2", "", item.kind === "email" ? "E-postayı düzenle" : "WhatsApp mesajını düzenle");
    heading.id = "appr-edit-title";
    const who = el("p", "appr-edit-who",
      `${item.kind === "email" ? "Kime" : "Numara"}: ${item.to} · ${item.business_name || "İşletme"}`);
    form.append(heading, who);
    let subjectInput = null;
    if (item.kind === "email") {
      const wrap = el("label", "", "Konu");
      subjectInput = document.createElement("input");
      subjectInput.value = item.subject || "";
      subjectInput.maxLength = 200;
      subjectInput.required = true;
      wrap.append(subjectInput);
      form.append(wrap);
    }
    const bodyWrap = el("label", "", "Mesaj metni (çıkış satırı korunur)");
    const textarea = document.createElement("textarea");
    textarea.value = item.body || "";
    textarea.rows = 12;
    textarea.maxLength = 3600;
    textarea.required = true;
    bodyWrap.append(textarea);
    form.append(bodyWrap);
    const message = el("p", "appr-edit-error", "");
    message.setAttribute("role", "status");
    const row = el("div", "row");
    const cancel = el("button", "ghost", "Vazgeç");
    cancel.type = "button";
    const save = el("button", "primary", "Kaydet");
    save.type = "submit";
    row.append(cancel, save);
    form.append(message, row);
    dialog.append(form);
    cancel.onclick = () => dialog.close();
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      save.disabled = true;
      message.textContent = "";
      try {
        const payload = {body: textarea.value};
        if (subjectInput) payload.subject = subjectInput.value;
        await request(`/api/outreach/${item.outreach_id}`, "PATCH", payload);
        dialog.close();
        showFlash("Taslak güncellendi.", "green");
        userPicked = false;
        selfChange = true;
        document.dispatchEvent(new CustomEvent("hq:changed"));
        selfChange = false;
        await load();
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

  // ---------------------------------------------------------------- yaşam döngüsü
  function init() {
    const refresh = $("#appr-refresh");
    if (refresh) refresh.addEventListener("click", () => { if (active) load(); });
    document.addEventListener("hq:organization", () => {
      active = true;
      data = null;
      selected = null;
      userPicked = false;
      hideFlash();
      load();
      clearInterval(timer);
      timer = setInterval(() => {
        if (active && location.hash === "#onaylar" && document.visibilityState === "visible") load();
      }, 15000);
    });
    document.addEventListener("hq:logout", () => {
      active = false;
      generation++;
      clearInterval(timer);
      timer = null;
      data = null;
      selected = null;
      userPicked = false;
      hideFlash();
      loadingView();
    });
    window.addEventListener("hashchange", () => {
      if (location.hash === "#onaylar" && active) load();
    });
    document.addEventListener("hq:changed", () => {
      if (selfChange) return;
      if (active && location.hash === "#onaylar") load();
    });
  }

  window.Approvals = {
    open(category) {
      if (category) { selected = category; userPicked = true; }
      if (!active) return;
      if (data) { chooseCategory(); render(); }
      load();
    },
    refresh() { if (active) load(); },
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
