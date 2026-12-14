/* Otonom iş gücü arayüzü (Faz 10): kişiye özel çalışan çekmecesi, otonom hedefler, toplantılar,
   planlı işler ve araç onayları. Yalnız gerçek /api/workforce/* verisi gösterilir; tüm API verisi
   textContent ile yazılır (innerHTML yok). Hiçbir şey kendiliğinden etkinleştirilmez: her patron
   işlemi açık bir onay penceresinden geçer. */
(() => {
  const HQ = window.HQ;
  if (!HQ) return;
  const hq = HQ.state;
  const {h} = HQ;
  const $ = (selector) => document.querySelector(selector);
  const number = new Intl.NumberFormat("tr-TR");

  // ---------------------------------------------------------------- yardımcılar
  function detailText(data, status) {
    const detail = data && data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((row) => row.msg || JSON.stringify(row)).join("; ");
    return `İstek başarısız (${status}).`;
  }
  async function wf(path, method = "GET", body) {
    const response = await fetch(path, {
      method,
      headers: body === undefined ? {Accept: "application/json"} : {Accept: "application/json", "Content-Type": "application/json"},
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (response.status === 401) { location.reload(); throw new Error("Oturum süresi doldu."); }
    let data = null;
    try { data = await response.json(); } catch { /* gövde yok */ }
    if (!response.ok) { const error = new Error(detailText(data, response.status)); error.status = response.status; throw error; }
    return data;
  }

  let errorTimer = null, okTimer = null;
  function showError(message) {
    const node = $("#status");
    node.textContent = message;
    clearTimeout(errorTimer);
    errorTimer = setTimeout(() => { if (node.textContent === message) node.textContent = ""; }, 9000);
  }
  function toast(message) {
    let node = $("#wf-toast");
    if (!node) {
      node = h("p");
      node.id = "wf-toast";
      node.setAttribute("role", "status");
      document.body.append(node);
    }
    node.textContent = message;
    clearTimeout(okTimer);
    okTimer = setTimeout(() => { if (node.textContent === message) node.textContent = ""; }, 6000);
  }
  // Bir patron işlemini çalıştırır; hata mesajı (API detail) durum çubuğunda gösterilir.
  async function act(button, task, okMessage) {
    if (button) button.disabled = true;
    $("#status").textContent = "";
    try {
      const result = await task();
      if (okMessage) toast(okMessage);
      return result === undefined ? true : result;
    } catch (error) {
      showError(error.message);
      return null;
    } finally {
      if (button) button.disabled = false;
    }
  }

  const fmt = (value) => value ? new Date(value).toLocaleString("tr-TR", {day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"}) : "—";
  const clip = (text, max) => (text && text.length > max ? text.slice(0, max - 1) + "…" : text || "");
  function pill(text, tone) {
    const node = h("span", "pill", text);
    node.dataset.tone = tone;
    node.prepend(h("i"));
    return node;
  }
  function badge(text, tone) {
    const node = h("span", "badge", text);
    node.dataset.tone = tone;
    return node;
  }
  // Kaynak etiketi: MOCK içerik her yerde açıkça doğrulanmamış diye işaretlenir.
  function sourceBadge(source, verified) {
    if (!source) return null;
    if (source === "MOCK") return badge("MOCK · doğrulanmamış", "amber");
    if (source === "SISTEM") return badge("SİSTEM", "muted");
    return badge(`${source} · ${verified ? "doğrulandı" : "doğrulanmamış"}`, verified ? "green" : "muted");
  }
  function textBlock(text, className = "") {
    return h("div", "pre " + className, text || "");
  }
  // Rapor: satırlar textContent ile yazılır; '#' ile başlayanlar başlık gibi vurgulanır.
  // **kalın** aralıkları DOM ile <strong> olur (innerHTML yok).
  function inlineBold(node, text) {
    text.split(/(\*\*[^*\n]+\*\*)/).forEach((part) => {
      if (/^\*\*[^*\n]+\*\*$/.test(part)) node.append(h("strong", "", part.slice(2, -2)));
      else if (part) node.append(document.createTextNode(part));
    });
    return node;
  }
  function reportBlock(text) {
    const box = h("div", "pre report");
    for (const line of String(text || "").split("\n")) {
      if (/^\s*#+\s/.test(line)) box.append(inlineBold(h("div", "rep-h"), line.replace(/^\s*#+\s*/, "")));
      else box.append(inlineBold(h("div", "rep-l"), line));
    }
    return box;
  }
  const section = (title, ...nodes) => { const wrap = h("div", "wf-section"); wrap.append(h("h3", "", title), ...nodes); return wrap; };
  const activeView = () => (location.hash.slice(1) || "merkez");

  // Aynı veri değişmediyse yeniden çizme (odak ve açık <details> durumu korunur).
  const lastRender = new Map();
  function renderIfChanged(key, data, draw) {
    const signature = JSON.stringify(data);
    if (lastRender.get(key) === signature) return false;
    lastRender.set(key, signature);
    draw();
    return true;
  }
  const typing = (root) => root && root.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);

  // Onay penceresi: odak yönetimi için yerel <dialog> (showModal) kullanılır.
  function confirmDialog({title, body, confirm, danger = false, noteLabel = null}) {
    return new Promise((resolve) => {
      const dialog = document.createElement("dialog");
      dialog.className = "wf-dialog";
      const heading = h("h2", "", title);
      heading.id = "wf-dialog-title";
      dialog.setAttribute("aria-labelledby", heading.id);
      const note = noteLabel ? document.createElement("textarea") : null;
      const form = h("form");
      form.method = "dialog";
      form.append(heading, h("p", "muted", body));
      if (note) {
        note.maxLength = 500;
        note.rows = 3;
        const label = h("label", "", noteLabel);
        label.append(note);
        form.append(label);
      }
      const cancel = h("button", "ghost", "Vazgeç");
      cancel.type = "button";
      const ok = h("button", danger ? "danger" : "primary", confirm);
      ok.type = "submit";
      const row = h("div", "row");
      row.append(cancel, ok);
      form.append(row);
      dialog.append(form);
      let result = {ok: false, note: ""};
      cancel.onclick = () => dialog.close();
      form.onsubmit = () => { result = {ok: true, note: note ? note.value.trim() : ""}; };
      dialog.addEventListener("close", () => { dialog.remove(); resolve(result); });
      document.body.append(dialog);
      dialog.showModal();
      cancel.focus();
    });
  }

  const GOAL_STATUS = {
    planning: ["Planlanıyor", "cyan"], running: ["Yürütülüyor", "cyan"], needs_staffing: ["Personel gerekli", "amber"],
    synthesizing: ["Rapor hazırlanıyor", "violet"], awaiting_approval: ["Onay bekliyor", "gold"], approved: ["Onaylandı", "green"],
    rejected: ["Reddedildi", "red"], failed: ["Başarısız", "red"], stopped: ["Durduruldu", "muted"],
  };
  const ITEM_STATUS = {
    blocked: ["Bağımlılık bekliyor", "muted"], unstaffed: ["Personel yok", "amber"], queued: ["Sırada", "amber"],
    running: ["Çalışıyor", "cyan"], done: ["Tamamlandı", "green"], failed: ["Başarısız", "red"], cancelled: ["İptal", "muted"],
  };
  const OPEN_GOAL = ["planning", "running", "needs_staffing", "synthesizing", "awaiting_approval"];
  const goalPill = (status) => pill(...(GOAL_STATUS[status] || [status, "muted"]));
  const itemPill = (status) => pill(...(ITEM_STATUS[status] || [status, "muted"]));

  // ---------------------------------------------------------------- otonom hedefler (Komuta)
  const S = {goal: null, goalSeq: 0, goalOpen: new Set(), reportOpen: null, meeting: null, meetingSeq: 0, participants: new Set(), runsOpen: new Set(), schedDirty: false, schedRuns: new Map()};

  function renderGoalList() {
    const goals = hq.wfGoals;
    if (S.goal === null && goals.length) S.goal = goals[0].id;
    const list = $("#wf-goals");
    if (typing(list)) return;
    renderIfChanged("goal-list", [goals, S.goal], () => {
      const focusKey = document.activeElement?.closest?.("#wf-goals") ? document.activeElement.dataset.key : null;
      if (!goals.length) { list.replaceChildren(h("li", "empty", "Henüz otonom hedef yok. Yukarıdan bir hedef verin.")); return; }
      list.replaceChildren(...goals.map((goal) => {
        const row = h("li");
        const button = h("button", "wf-row");
        button.type = "button";
        button.dataset.key = "goal-" + goal.id;
        button.setAttribute("aria-pressed", String(goal.id === S.goal));
        const top = h("span", "wf-row-top");
        top.append(h("strong", "", "#" + goal.id), goalPill(goal.status), h("small", "", `${goal.items} iş`));
        button.append(top, h("span", "wf-row-text", clip(goal.instruction, 140)));
        button.onclick = () => { S.goal = goal.id; S.reportOpen = null; lastRender.delete("goal-list"); renderGoalList(); loadGoalDetail(true); };
        row.append(button);
        return row;
      }));
      if (focusKey) list.querySelector(`[data-key="${focusKey}"]`)?.focus();
    });
  }

  async function loadGoalDetail(force = false) {
    const box = $("#wf-goal-detail");
    if (S.goal === null) { box.replaceChildren(h("p", "muted", "Ayrıntı için bir hedef seçin.")); return; }
    const seq = ++S.goalSeq;
    const id = S.goal;
    try {
      const [detail, messages] = await Promise.all([wf(`/api/workforce/goals/${id}`), wf(`/api/workforce/goals/${id}/messages`).catch(() => [])]);
      if (seq !== S.goalSeq) return;
      if (force) lastRender.delete("goal-detail");
      renderIfChanged("goal-detail", [detail, messages], () => renderGoalDetail(box, detail, messages));
    } catch (error) {
      if (seq === S.goalSeq) { box.replaceChildren(h("p", "muted", "Hedef ayrıntısı alınamadı: " + error.message)); lastRender.delete("goal-detail"); }
    }
  }

  function metric(title, value, tone) {
    const card = h("div", "perf");
    card.dataset.tone = tone;
    card.append(h("strong", "", String(value)), h("span", "", title));
    return card;
  }

  function renderGoalDetail(box, detail, messages) {
    const byId = new Map(detail.items.map((item) => [item.id, item]));
    const head = h("div", "wf-detail-head");
    const title = h("h3", "", `#${detail.id} · ${detail.instruction}`);
    const meta = h("div", "wf-meta");
    meta.append(goalPill(detail.status), badge("Plan kaynağı: " + (detail.plan_source || "bilinmiyor"), detail.plan_source === "MOCK" ? "amber" : "cyan"));
    head.append(title, meta);
    const out = [head];
    if (detail.plan_note) out.push(h("p", "muted", detail.plan_note));

    const usage = detail.usage, limits = detail.limits;
    const grid = h("div", "perf-grid");
    grid.append(
      metric("Ajan çağrısı", `${usage.agent_calls} / ${limits.max_agent_calls}`, "cyan"),
      metric("Mesaj", `${usage.messages} / ${limits.max_messages}`, "violet"),
      metric("Token", `${number.format(usage.tokens_used)} / ${number.format(limits.token_budget)}`, "amber"));
    out.push(grid);
    if (usage.tokens_reserved) out.push(h("p", "source", `Ayrılmış token: ${number.format(usage.tokens_reserved)}`));

    const actions = h("div", "row wf-actions");
    if (detail.status === "awaiting_approval") {
      const approve = h("button", "primary", "Onayla");
      approve.type = "button";
      approve.onclick = () => decideGoal(detail, "approved", approve);
      const reject = h("button", "ghost", "Reddet");
      reject.type = "button";
      reject.onclick = () => decideGoal(detail, "rejected", reject);
      actions.append(approve, reject);
    }
    if (OPEN_GOAL.includes(detail.status)) {
      const cancel = h("button", "ghost", "İptal et");
      cancel.type = "button";
      cancel.onclick = () => cancelGoal(detail, cancel);
      actions.append(cancel);
    }
    if (actions.childElementCount) out.push(actions);
    if (detail.decision_note) out.push(h("p", "source", `Patron notu (${fmt(detail.decided_at)}): ${detail.decision_note}`));

    const items = h("ul", "wf-items");
    for (const item of detail.items) items.append(itemRow(item, byId, detail));
    out.push(section("İş öğeleri", detail.items.length ? items : h("p", "muted", "Atlas henüz iş öğesi üretmedi.")));

    if (detail.final_report) {
      const open = S.reportOpen === null ? detail.status === "awaiting_approval" : S.reportOpen;
      const report = h("details", "wf-report");
      report.open = open;
      report.addEventListener("toggle", () => { S.reportOpen = report.open; });
      report.append(h("summary", "", "Nihai rapor (Atlas sentezi)"), reportBlock(detail.final_report));
      out.push(report);
    }

    const timeline = h("ol", "wf-timeline");
    for (const message of messages) {
      const row = h("li");
      row.append(h("strong", "", `${message.sender} → ${message.recipient}`), h("em", "", `${MESSAGE_KIND[message.kind] || message.kind} · ${fmt(message.created_at)}`), textBlock(clip(message.body, 600)));
      timeline.append(row);
    }
    out.push(section(`Mesajlar (${messages.length})`, messages.length ? timeline : h("p", "muted", "Henüz mesaj yok.")));
    box.replaceChildren(...out);
  }

  const MESSAGE_KIND = {assignment: "Atama", result: "Sonuç", report: "Rapor", help_request: "Yardım talebi", escalation: "Yükseltme", review: "İnceleme", meeting: "Toplantı", request: "İstek"};

  function itemRow(item, byId, goal) {
    const row = h("li", "wf-item");
    row.dataset.tone = (ITEM_STATUS[item.status] || [0, "muted"])[1];
    const top = h("div", "wf-item-top");
    top.append(h("strong", "", item.title), itemPill(item.status));
    const bits = [`Departman: ${item.department || "—"}`, `Çalışan: ${item.employee || "Personel bekliyor"}`];
    const deps = item.depends_on.map((id) => byId.get(id)?.key || "#" + id);
    if (deps.length) bits.push("Bağımlılık: " + deps.join(", "));
    const meta = h("div", "wf-meta");
    meta.append(h("small", "", bits.join(" · ")));
    const src = sourceBadge(item.output_source, item.verified);
    if (src) meta.append(src);
    row.append(top, meta);
    if (item.status === "unstaffed") {
      const button = h("button", "ghost", "Çalışanı etkinleştir");
      button.type = "button";
      button.setAttribute("aria-label", `Çalışanı etkinleştir: ${item.department} departmanı`);
      button.onclick = () => activateShortcut(item, button);
      row.append(button);
    }
    if (item.output) {
      const details = h("details", "wf-output");
      details.open = S.goalOpen.has(goal.id + ":" + item.id);
      details.addEventListener("toggle", () => { S.goalOpen[details.open ? "add" : "delete"](goal.id + ":" + item.id); });
      details.append(h("summary", "", "Çıktı"), textBlock(item.output));
      row.append(details);
    }
    if (item.review_note) row.append(h("small", "dim", `İnceleme (${item.review_status || "—"}): ${item.review_note}`));
    return row;
  }

  // Personeli olmayan iş için aynı departmanda pasif bir çalışanın çekmecesini açar (onay çekmecede verilir).
  async function activateShortcut(item, button) {
    await act(button, async () => {
      const agents = await wf("/api/workforce/agents");
      const inactive = agents.filter((agent) => agent.department === item.department && !agent.active);
      if (!inactive.length) throw new Error(`${item.department} departmanında pasif çalışan yok.`);
      const pick = inactive.find((agent) => (agent.skills || []).includes(item.skill))
        || inactive.find((agent) => agent.role !== "Departman Müdürü") || inactive[0];
      HQ.openEmployee(pick.employee_id, "profil");
    });
  }

  async function decideGoal(detail, decision, button) {
    const approving = decision === "approved";
    const choice = await confirmDialog({
      title: approving ? `#${detail.id} raporu onaylansın mı?` : `#${detail.id} reddedilsin mi?`,
      body: approving
        ? "Onay yalnız bu hedefin raporunu kabul eder. Dış iletişim, ücretli işlem veya canlı dağıtım başlatmaz; bunlar ayrıca patron onayı ister."
        : "Hedef reddedilir. İsterseniz gerekçenizi not olarak yazın.",
      confirm: approving ? "Evet, onayı ver" : "Evet, reddet", danger: !approving, noteLabel: "Not (isteğe bağlı)",
    });
    if (!choice.ok) return;
    const done = await act(button, () => wf(`/api/workforce/goals/${detail.id}/decision`, "POST", {decision, note: choice.note || null}),
      approving ? "Hedef onaylandı." : "Hedef reddedildi.");
    if (done) await HQ.refresh();
  }

  async function cancelGoal(detail, button) {
    const choice = await confirmDialog({
      title: `#${detail.id} iptal edilsin mi?`,
      body: "Kuyruktaki ve çalışan iş öğeleri iptal edilir, hedef durdurulur. Bu işlem geri alınamaz.",
      confirm: "Evet, iptal et", danger: true,
    });
    if (!choice.ok) return;
    const done = await act(button, () => wf(`/api/workforce/goals/${detail.id}/cancel`, "POST"), "Hedef iptal edildi.");
    if (done) await HQ.refresh();
  }

  function initGoals() {
    $("#wf-goal-form").onsubmit = async (event) => {
      event.preventDefault();
      const input = $("#wf-instruction");
      const button = $("#wf-goal-submit");
      const instruction = input.value.trim();
      if (!instruction) { showError("Bir otonom hedef talimatı yazın."); return; }
      const created = await act(button, () => wf("/api/workforce/goals", "POST", {instruction}), "Otonom hedef oluşturuldu; Atlas planlıyor.");
      if (created && created.id) {
        input.value = "";
        S.goal = created.id;
        S.reportOpen = null;
        await HQ.refresh();
      }
    };
    $("#wf-refresh").onclick = async () => { await HQ.refresh(); };
  }

  // ---------------------------------------------------------------- araç onayları (isteğe bağlı)
  function renderTools() {
    const panel = $("#wf-tools-panel");
    const rows = hq.toolCalls;
    panel.hidden = rows === null;
    if (rows === null) return;
    renderIfChanged("tools", rows, () => {
      $("#wf-tools").replaceChildren(...(rows.length ? rows.map((row) => {
        const li = h("li", "wf-item");
        const title = row.tool || row.tool_name || row.name || "Araç çağrısı";
        const summary = row.summary || row.description || row.reason || (row.arguments ? JSON.stringify(row.arguments) : "");
        const top = h("div", "wf-item-top");
        top.append(h("strong", "", `#${row.id} · ${title}`), pill("Onay bekliyor", "gold"));
        li.append(top, h("small", "", [row.employee || row.agent, row.goal_id ? "hedef #" + row.goal_id : "", fmt(row.created_at)].filter(Boolean).join(" · ")));
        if (summary) li.append(textBlock(clip(String(summary), 600)));
        const actions = h("div", "row");
        for (const [decision, label, cls] of [["approved", "Aracı onayla", "primary"], ["rejected", "Aracı reddet", "ghost"]]) {
          const button = h("button", cls, label);
          button.type = "button";
          button.setAttribute("aria-label", `${label}: #${row.id} ${title}`);
          button.onclick = async () => {
            const choice = await confirmDialog({
              title: `${title} ${decision === "approved" ? "onaylansın" : "reddedilsin"} mi?`,
              body: "Onay yalnız kararınızı kaydeder. Dış işlem entegrasyonları henüz bağlı olmadığı için hiçbir mesaj, satın alma veya yayın yapılmaz.",
              confirm: decision === "approved" ? "Evet, onayla" : "Evet, reddet", danger: decision === "rejected",
            });
            if (!choice.ok) return;
            if (await act(button, () => wf(`/api/workforce/tool-calls/${row.id}/decision`, "POST", {status: decision}), "Karar kaydedildi.")) await HQ.refresh();
          };
          actions.append(button);
        }
        li.append(actions);
        return li;
      }) : [h("li", "empty", "Onay bekleyen araç çağrısı yok.")]));
    });
  }

  // ---------------------------------------------------------------- planlı işler (Komuta)
  const WEEKDAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];
  const RUN_STATUS = {created: ["Oluşturuldu", "green"], skipped: ["Atlandı", "muted"], failed: ["Başarısız", "red"]};
  const pad = (value) => String(value).padStart(2, "0");

  async function loadSchedules(force = false) {
    const list = $("#wf-schedules");
    if (!force && (S.schedDirty || list.contains(document.activeElement))) return;
    try {
      const rows = await wf("/api/workforce/schedules");
      renderIfChanged("schedules", [rows, [...S.runsOpen], [...S.schedRuns.entries()]], () => renderSchedules(rows));
    } catch (error) {
      list.replaceChildren(h("li", "empty", "Zamanlamalar alınamadı: " + error.message));
      lastRender.delete("schedules");
    }
  }

  function renderSchedules(rows) {
    const list = $("#wf-schedules");
    S.schedDirty = false;
    list.replaceChildren(...rows.map((row) => {
      const weekly = row.kind.startsWith("weekly_");
      const li = h("li", "wf-item wf-sched");
      li.dataset.kind = row.kind;
      li.dataset.tone = row.enabled ? "green" : "muted";
      const top = h("div", "wf-item-top");
      top.append(h("strong", "", row.label), pill(row.enabled ? "Açık" : "Kapalı", row.enabled ? "green" : "muted"));
      const form = h("form", "wf-sched-form");
      const enabled = document.createElement("input");
      enabled.type = "checkbox";
      enabled.checked = row.enabled;
      enabled.id = "sched-en-" + row.kind;
      const enabledLabel = h("label", "check");
      enabledLabel.append(enabled, document.createTextNode("Etkin"));
      const hour = document.createElement("input");
      hour.type = "number"; hour.min = "0"; hour.max = "23"; hour.step = "1"; hour.required = true;
      hour.value = String(row.hour);
      hour.setAttribute("aria-label", `${row.label} saati (0-23)`);
      const minute = document.createElement("input");
      minute.type = "number"; minute.min = "0"; minute.max = "59"; minute.step = "1"; minute.required = true;
      minute.value = pad(row.minute);
      minute.setAttribute("aria-label", `${row.label} dakikası (0-59)`);
      const hourLabel = h("label", "", "Saat");
      hourLabel.append(hour);
      const minuteLabel = h("label", "", "Dakika");
      minuteLabel.append(minute);
      form.append(enabledLabel, hourLabel, minuteLabel);
      let day = null;
      if (weekly) {
        day = document.createElement("select");
        day.setAttribute("aria-label", `${row.label} günü`);
        WEEKDAYS.forEach((name, index) => { const option = new Option(name, String(index)); day.append(option); });
        day.value = String(row.weekday ?? 0);
        const dayLabel = h("label", "", "Gün");
        dayLabel.append(day);
        form.append(dayLabel);
      }
      const save = h("button", "primary", "Kaydet");
      save.type = "submit";
      save.setAttribute("aria-label", `${row.label} ayarını kaydet`);
      form.append(save);
      form.addEventListener("input", () => { S.schedDirty = true; });
      form.addEventListener("change", () => { S.schedDirty = true; });
      form.onsubmit = (event) => { event.preventDefault(); saveSchedule(row, enabled, hour, minute, day, save); };

      const info = h("small", "dim", `Son çalışma: ${fmt(row.last_run_at)} · Sonraki: ${row.enabled ? fmt(row.next_run_at) : "kapalı"} · ${row.timezone} · en çok ${row.max_agent_calls} ajan çağrısı, ${number.format(row.token_budget)} token`);
      const tools = h("div", "row");
      const run = h("button", "ghost", "Şimdi çalıştır");
      run.type = "button";
      run.setAttribute("aria-label", `${row.label}: şimdi çalıştır`);
      run.onclick = () => runNow(row, run);
      const runsButton = h("button", "ghost", S.runsOpen.has(row.kind) ? "Çalışmaları gizle" : "Çalışmalar");
      runsButton.type = "button";
      runsButton.setAttribute("aria-label", `${row.label}: çalışma kayıtları`);
      runsButton.onclick = async () => {
        if (S.runsOpen.has(row.kind)) { S.runsOpen.delete(row.kind); lastRender.delete("schedules"); loadSchedules(true); return; }
        await loadRuns(row.kind);
      };
      tools.append(run, runsButton);
      li.append(top, form, info, tools);
      if (S.runsOpen.has(row.kind)) li.append(runsList(S.schedRuns.get(row.kind) || []));
      return li;
    }));
  }

  async function loadRuns(kind) {
    try {
      S.schedRuns.set(kind, await wf(`/api/workforce/schedules/${kind}/runs`));
      S.runsOpen.add(kind);
      lastRender.delete("schedules");
      await loadSchedules(true);
    } catch (error) { showError(error.message); }
  }

  function runsList(runs) {
    const list = h("ul", "wf-runs");
    if (!runs.length) { list.append(h("li", "empty", "Henüz çalışma kaydı yok.")); return list; }
    for (const run of runs) {
      const li = h("li");
      const [label, tone] = RUN_STATUS[run.status] || [run.status, "muted"];
      const top = h("div", "wf-item-top");
      top.append(h("strong", "", `${run.period_key} · ${fmt(run.created_at)}`), pill(label, tone));
      li.append(top);
      const refs = [run.goal_id ? "hedef #" + run.goal_id : "", run.meeting_id ? "toplantı #" + run.meeting_id : "", run.note || ""].filter(Boolean);
      if (refs.length) li.append(h("small", "", refs.join(" · ")));
      if (run.report) {
        const details = h("details", "wf-output");
        details.append(h("summary", "", "Rapor"), textBlock(run.report));
        li.append(details);
      }
      list.append(li);
    }
    return list;
  }

  async function saveSchedule(row, enabled, hourInput, minuteInput, day, button) {
    const hour = Number(hourInput.value), minute = Number(minuteInput.value);
    if (!Number.isInteger(hour) || !Number.isInteger(minute) || hour < 0 || hour > 23 || minute < 0 || minute > 59) { showError("Saat 0-23, dakika 0-59 arasında tam sayı olmalı."); return; }
    if (enabled.checked && !row.enabled) {
      const choice = await confirmDialog({
        title: `${row.label} açılsın mı?`,
        body: "Zamanlama yalnız bu onayla açılır. Vadesi geldiğinde bütçe, acil durdurma ve patron onayı sınırları içinde rapor, hedef veya toplantı oluşturur; dışarıya hiçbir şey göndermez.",
        confirm: "Evet, zamanlamayı aç",
      });
      if (!choice.ok) return;
    }
    const body = {enabled: enabled.checked, hour, minute};
    if (enabled.checked && !row.enabled) {
      // Eski tek talimatlı zamanlayıcı tanımlıysa sessizce bastırılmaz: patron açıkça kaldırmayı onaylar.
      const ops = await act(button, () => wf("/api/operations"));
      if (ops && ops.legacy_configured) {
        const replace = await confirmDialog({
          title: "Eski zamanlayıcı kaldırılsın mı?",
          body: "Tanımlı eski tek talimatlı zamanlayıcı, planlı operasyonlar açıkken çalışmaz. Devam ederseniz eski zamanlayıcı kaldırılır.",
          confirm: "Evet, eskiyi kaldır ve aç", danger: true,
        });
        if (!replace.ok) return;
        body.replace_legacy = true;
      }
    }
    if (day) body.weekday = Number(day.value);
    const done = await act(button, () => wf(`/api/workforce/schedules/${row.kind}`, "PUT", body), "Zamanlama kaydedildi.");
    if (done) { S.schedDirty = false; await loadSchedules(true); await HQ.refresh(); }
  }

  async function runNow(row, button) {
    const choice = await confirmDialog({
      title: `${row.label} şimdi çalıştırılsın mı?`,
      body: "Zamanlama kapalı olsa bile bir kez çalışır ve zamanlamayı etkinleştirmez. Rapor, hedef veya toplantı oluşabilir; dışarıya hiçbir şey gönderilmez.",
      confirm: "Evet, şimdi çalıştır",
    });
    if (!choice.ok) return;
    const run = await act(button, () => wf(`/api/workforce/schedules/${row.kind}/run-now`, "POST"), "Zamanlama çalıştırıldı.");
    if (run) { await loadRuns(row.kind); await HQ.refresh(); }
  }

  // ---------------------------------------------------------------- toplantılar
  const MEETING_STATUS = {
    scheduled: ["Planlandı", "violet"], running: ["Sürüyor", "cyan"], concluded: ["Tamamlandı", "green"],
    cancelled: ["İptal", "muted"], failed: ["Başarısız", "red"],
  };
  const meetingPill = (status) => pill(...(MEETING_STATUS[status] || [status, "muted"]));
  const DECISION_STATUS = {open: ["Açık", "amber"], approved: ["Onaylandı", "green"], rejected: ["Reddedildi", "red"]};

  function renderParticipantChoices() {
    if (!hq.org) return;
    const active = hq.org.employees.filter((employee) => employee.active);
    const box = $("#meeting-participants");
    renderIfChanged("participants", active.map((employee) => employee.id), () => {
      const legend = box.querySelector("legend");
      const items = active.map((employee) => {
        const label = h("label", "check");
        const input = document.createElement("input");
        input.type = "checkbox";
        input.value = String(employee.id);
        input.checked = S.participants.has(employee.id);
        input.onchange = () => S.participants[input.checked ? "add" : "delete"](employee.id);
        label.append(input, document.createTextNode(`${employee.name} · ${employee.role}`));
        return label;
      });
      const hint = h("small", "dim", active.length ? "Hiç seçmezseniz Atlas ve etkin departman müdürleri katılır." : "Etkin çalışan yok.");
      box.replaceChildren(legend, h("div", "check-grid"), hint);
      box.querySelector(".check-grid").append(...items);
    });
  }

  function renderMeetingList() {
    const list = $("#meeting-list");
    renderIfChanged("meeting-list", [hq.meetings, S.meeting], () => {
      if (!hq.meetings.length) { list.replaceChildren(h("li", "empty", "Henüz toplantı yok.")); return; }
      list.replaceChildren(...hq.meetings.map((meeting) => {
        const li = h("li");
        const button = h("button", "wf-row");
        button.type = "button";
        button.setAttribute("aria-pressed", String(meeting.id === S.meeting));
        const top = h("span", "wf-row-top");
        top.append(h("strong", "", "#" + meeting.id), meetingPill(meeting.status), h("small", "", `Tur ${meeting.status === "concluded" ? meeting.rounds_done : meeting.round}/${meeting.max_rounds}`));
        button.append(top, h("span", "wf-row-text", clip(meeting.topic, 120)));
        button.onclick = () => { S.meeting = meeting.id; lastRender.delete("meeting-list"); renderMeetingList(); loadMeetingDetail(true); };
        li.append(button);
        return li;
      }));
    });
  }

  async function loadMeetingDetail(force = false) {
    const box = $("#meeting-detail");
    if (S.meeting === null) return;
    const seq = ++S.meetingSeq;
    try {
      const detail = await wf(`/api/workforce/meetings/${S.meeting}`);
      if (seq !== S.meetingSeq) return;
      if (force) lastRender.delete("meeting-detail");
      renderIfChanged("meeting-detail", detail, () => renderMeetingDetail(box, detail));
    } catch (error) {
      if (seq === S.meetingSeq) { box.replaceChildren(h("p", "muted", "Toplantı ayrıntısı alınamadı: " + error.message)); lastRender.delete("meeting-detail"); }
    }
  }

  function renderMeetingDetail(box, detail) {
    const out = [];
    const head = h("div", "wf-detail-head");
    const meta = h("div", "wf-meta");
    meta.append(meetingPill(detail.status), badge(`Tur ${detail.status === "concluded" ? detail.rounds_done : detail.round}/${detail.max_rounds}`, "cyan"));
    const src = sourceBadge(detail.source);
    if (src) meta.append(src);
    head.append(h("h2", "", `#${detail.id} · ${detail.topic}`), meta);
    out.push(head);
    if (["scheduled", "running"].includes(detail.status)) {
      const cancel = h("button", "ghost", "Toplantıyı iptal et");
      cancel.type = "button";
      cancel.onclick = () => cancelMeeting(detail, cancel);
      out.push(cancel);
    }
    if (detail.agenda.length) {
      const agenda = h("ol", "wf-agenda");
      agenda.append(...detail.agenda.map((line) => h("li", "", line)));
      out.push(section("Gündem", agenda));
    }
    const members = h("div", "team");
    members.append(...detail.participants.map((row) => badge(`${row.name} · ${row.role}`, "muted")));
    out.push(section("Katılımcılar", members));
    if (detail.summary) out.push(section("Özet", textBlock(detail.summary)));
    if (detail.note) out.push(h("p", "source", detail.note));
    const usage = detail.usage;
    const grid = h("div", "perf-grid");
    grid.append(metric("Ajan çağrısı", `${usage.agent_calls} / ${usage.max_agent_calls}`, "cyan"),
      metric("Token", `${number.format(usage.tokens_used)} / ${number.format(usage.token_budget)}`, "amber"));
    out.push(grid);

    const rounds = h("div", "wf-rounds");
    for (const round of detail.turns) {
      const group = h("div", "wf-round");
      group.append(h("h4", "", `Tur ${round.round}`));
      for (const turn of round.turns) {
        const row = h("div", "wf-turn");
        const top = h("div", "wf-meta");
        top.append(h("strong", "", turn.employee || "—"));
        const source = sourceBadge(turn.source);
        if (source) top.append(source);
        top.append(h("small", "dim", fmt(turn.created_at)));
        row.append(top, textBlock(turn.content));
        group.append(row);
      }
      rounds.append(group);
    }
    out.push(section("Görüşmeler", detail.turns.length ? rounds : h("p", "muted", "Henüz görüşme turu yok.")));

    const decisions = h("ul", "wf-items");
    for (const decision of detail.decisions) {
      const li = h("li", "wf-item");
      const [label, tone] = DECISION_STATUS[decision.status] || [decision.status, "muted"];
      li.dataset.tone = tone;
      const top = h("div", "wf-item-top");
      top.append(h("strong", "", decision.kind), pill(label, tone));
      const bits = [decision.owner ? "Sorumlu: " + decision.owner : "", decision.due_hint ? "Süre: " + decision.due_hint : ""].filter(Boolean);
      li.append(top, textBlock(decision.content));
      if (bits.length) li.append(h("small", "", bits.join(" · ")));
      if (decision.requires_patron) li.append(badge("Patron kararı gerekli", "gold"));
      if (decision.status === "open" && (decision.requires_patron || decision.kind === "approval_required")) {
        const actions = h("div", "row");
        for (const [status, text, cls] of [["approved", "Kararı onayla", "primary"], ["rejected", "Kararı reddet", "ghost"]]) {
          const button = h("button", cls, text);
          button.type = "button";
          button.setAttribute("aria-label", `${text}: ${clip(decision.content, 40)}`);
          button.onclick = () => decideMeeting(detail, decision, status, button);
          actions.append(button);
        }
        li.append(actions);
      }
      decisions.append(li);
    }
    out.push(section("Kararlar", detail.decisions.length ? decisions : h("p", "muted", "Henüz karar maddesi yok.")));
    box.replaceChildren(...out);
  }

  async function decideMeeting(meeting, decision, status, button) {
    const approving = status === "approved";
    const choice = await confirmDialog({
      title: approving ? "Karar onaylansın mı?" : "Karar reddedilsin mi?",
      body: "Karar bir kez verilir ve geri alınamaz. Onaylanan karar hiçbir iş öğesi, mesaj veya dış işlem oluşturmaz.",
      confirm: approving ? "Evet, onayla" : "Evet, reddet", danger: !approving,
    });
    if (!choice.ok) return;
    if (await act(button, () => wf(`/api/workforce/meetings/${meeting.id}/decisions/${decision.id}`, "POST", {status}), "Karar kaydedildi.")) {
      await HQ.refresh();
      await loadMeetingDetail(true);
    }
  }

  async function cancelMeeting(meeting, button) {
    const choice = await confirmDialog({
      title: `#${meeting.id} toplantısı iptal edilsin mi?`,
      body: "Bekleyen ve çalışan toplantı görevleri iptal edilir. Bu işlem geri alınamaz.",
      confirm: "Evet, iptal et", danger: true,
    });
    if (!choice.ok) return;
    if (await act(button, () => wf(`/api/workforce/meetings/${meeting.id}/cancel`, "POST"), "Toplantı iptal edildi.")) {
      await HQ.refresh();
      await loadMeetingDetail(true);
    }
  }

  function initMeetings() {
    $("#meeting-refresh").onclick = async () => { await HQ.refresh(); await loadMeetingDetail(true); };
    $("#meeting-form").onsubmit = async (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      const data = new FormData(form);
      const topic = String(data.get("topic")).trim();
      const agenda = String(data.get("agenda")).split("\n").map((line) => line.trim()).filter(Boolean);
      if (!topic) { showError("Toplantı konusu gerekli."); return; }
      if (agenda.length > 8) { showError("Gündem en çok 8 madde olabilir."); return; }
      if (agenda.some((line) => line.length > 200)) { showError("Her gündem maddesi en çok 200 karakter olabilir."); return; }
      const body = {topic, agenda, max_rounds: Number(data.get("rounds"))};
      if (S.participants.size) body.participant_ids = [...S.participants];
      const button = form.querySelector("button[type=submit]");
      const created = await act(button, () => wf("/api/workforce/meetings", "POST", body), "Toplantı oluşturuldu.");
      if (created && created.id) {
        form.reset();
        S.participants.clear();
        lastRender.delete("participants");
        S.meeting = created.id;
        await HQ.refresh();
        await loadMeetingDetail(true);
      }
    };
  }

  // ---------------------------------------------------------------- çalışan çekmecesi
  const STATE_MAP = {working: "work", queued: "queue", waiting_dependency: "assigned", idle: "idle", inactive: "off", emergency_stop: "halt"};
  const MEMORY_KIND = {business_rule: "İş kuralı", company_fact: "Şirket bilgisi", customer_fact: "Müşteri bilgisi", task_summary: "Görev özeti"};
  let drawerSeq = 0;
  let drawerDirty = false;
  const drawerBusy = () => {
    const drawer = $("#hq-drawer");
    return drawerDirty || Boolean(document.querySelector("dialog[open]")) || typing(drawer);
  };

  // Patron çekmeceyle uğraşırken arka plan yoklaması DOM'u değiştirmemeli: sekme
  // tıklaması, form doldurma veya kaydırma sırasında yeniden çizim tıklamayı düşürür
  // (CI'da "element was detached from the DOM" hatası). Sekme düğmeleri odaklanınca
  // ve çekmece gövdesine dokunulunca kısa bir süre, sekme sonrası da 1,5 sn koruma
  // uygulanır. Force (kayıt sonrası kendi reload'u) bundan etkilenmez.
  let drawerUntil = 0;
  const drawerProtected = () => Date.now() < drawerUntil;
  const protectDrawer = (ms = 2500) => { drawerUntil = Math.max(drawerUntil, Date.now() + ms); };
  document.addEventListener("pointerdown", (event) => {
    if (event.target.closest?.("#hq-drawer-body")) protectDrawer(4000);
  }, true);
  document.addEventListener("focusin", (event) => {
    const tab = event.target.closest?.("#hq-drawer-body .tab, #hq-drawer-body button, #hq-drawer-body a, #hq-drawer-body summary");
    if (tab) protectDrawer(1500);
  }, true);

  function formRow(labelText, input, button) {
    const form = h("form", "wf-form");
    const label = h("label", "", labelText);
    label.append(input);
    form.append(label, button);
    return form;
  }
  const list = (items, empty) => {
    const rows = (Array.isArray(items) ? items : items ? [String(items)] : []);
    if (!rows.length) return h("p", "muted", empty);
    const ul = h("ul", "bullets");
    ul.append(...rows.map((text) => h("li", "", text)));
    return ul;
  };
  const chips = (items, tone, empty) => {
    if (!items || !items.length) return h("p", "muted", empty);
    const box = h("div", "team");
    box.append(...items.map((text) => badge(text, tone)));
    return box;
  };

  async function openEmployee(id, tab = "profil", silent = false, force = false) {
    const employee = hq.org?.employees.find((row) => row.id === id);
    if (!employee) return;
    if (silent && !force && (drawerBusy() || drawerProtected())) return;
    const seq = ++drawerSeq;
    const focusKey = silent ? document.activeElement?.dataset?.key : null;
    if (!silent) {
      hq.drawerTab = tab;
      drawerDirty = false;
      const shell = h("header", "profile-head");
      const title = h("h2", "", employee.name);
      title.id = "hq-drawer-title";
      shell.append(title);
      HQ.showDrawer([shell, h("p", "muted", "Yükleniyor…")], "employee:" + id);
      $("#hq-drawer-close").focus();
    }
    try {
      const [detail, memories] = await Promise.all([
        wf(`/api/workforce/agents/${id}`),
        wf(`/api/workforce/agents/${id}/memories`).catch(() => null),
      ]);
      if (seq !== drawerSeq || $("#hq-drawer").hidden) return;
      drawerDirty = false;
      const reload = () => openEmployee(id, hq.drawerTab, true, true);
      const nodes = buildDrawer(employee, detail, memories, reload);
      HQ.showDrawer(nodes, "employee:" + id);
      if (focusKey) $("#hq-drawer").querySelector(`[data-key="${focusKey}"]`)?.focus();
    } catch (error) {
      if (seq !== drawerSeq) return;
      if (!silent) { showError(error.message); HQ.openEmployeeLegacy(id, tab, false); }
    }
  }

  function buildDrawer(employee, detail, memories, reload) {
    const accent = HQ.accentOf(employee);
    const state = STATE_MAP[detail.state] || "idle";
    const entry = HQ.officeEntry(employee);
    const head = h("header", "profile-head");
    head.style.setProperty("--accent", accent);
    const avatar = window.Avatars.badge(employee.name, 96);
    avatar.classList.add("state-" + state);
    const who = h("div");
    const title = h("h2", "", employee.name);
    title.id = "hq-drawer-title";
    const pills = h("div", "wf-meta");
    const statePill = HQ.statePill(state);
    pills.append(statePill);
    if (entry?.in_meeting) pills.append(pill("Toplantıda", "violet"));
    if (entry?.goal_progress) pills.append(badge(`${entry.goal_progress.items_done}/${entry.goal_progress.items_total} iş · hedef #${entry.goal_progress.goal_id}`, "cyan"));
    who.append(h("p", "eyebrow", `${detail.number} · ${detail.department}`), title, h("p", "role", detail.role), pills);
    head.append(avatar, who);
    const tabs = HQ.tabs(hq.drawerTab || "profil", [
      ["profil", "Profil", () => profileTab(employee, detail, reload)],
      ["gorevler", "Görevler", () => tasksTab(detail)],
      ["raporlar", "Raporlar", () => reportsTab(detail)],
      ["performans", "Performans", () => performanceTab(detail)],
      ["hafiza", "Hafıza", () => memoryTab(employee, detail, memories, reload)],
      ["mesajlar", "Mesajlar", () => messagesTab(detail)],
    ]);
    return [head, tabs];
  }

  function profileTab(employee, detail, reload) {
    const manager = hq.org.employees.find((row) => row.id === detail.manager_id);
    const facts = h("dl", "facts");
    const fact = (k, v) => facts.append(h("dt", "", k), h("dd", "", v));
    fact("Sicil", detail.number);
    fact("Birim", detail.department);
    fact("Bağlı olduğu", manager ? `${manager.name} · ${manager.role}` : "Patron");
    fact("Durum", detail.active ? "Etkin" : "Pasif");
    fact("Uzmanlık", detail.specialty || "—");
    fact("Model tercihi", detail.model_preference || "Tanımsız (varsayılan sağlayıcı)");
    fact("Günlük token limiti", number.format(detail.daily_token_limit));
    fact("Hafıza", `${detail.memory_count} kayıt · ${detail.verified_memory_count} doğrulanmış`);
    const out = [facts,
      section("Sorumluluklar", list(detail.responsibilities, "Tanımlı sorumluluk yok.")),
      section("Araçlar", chips(detail.tools, "cyan", "Tanımlı araç yok.")),
      section("Yasaklı işlemler", chips(detail.forbidden, "red", "Yasaklı işlem tanımlı değil."))];
    if (detail.delivery_standard) out.push(section("Yazılım teslim standardı", h("p", "", detail.delivery_standard)));

    // Patron işlemleri
    const controls = h("div", "wf-section");
    controls.append(h("h3", "", "Patron işlemleri"));
    const toggle = h("button", detail.active ? "ghost" : "primary", detail.active ? "Pasifleştir" : "Etkinleştir");
    toggle.type = "button";
    toggle.dataset.key = "toggle-active";
    toggle.onclick = async () => {
      const choice = await confirmDialog({
        title: detail.active ? `${employee.name} pasifleştirilsin mi?` : `${employee.name} etkinleştirilsin mi?`,
        body: detail.active
          ? "Pasif çalışana yeni iş atanmaz. Pasifleştirme yalnız sizin onayınızla olur."
          : "Etkinleştirme otomatik yapılmaz; yalnız bu onayla olur. Etkinleşince personel bekleyen işler bu çalışana atanabilir. Dış iletişim veya ücretli işlem başlatmaz.",
        confirm: detail.active ? "Evet, pasifleştir" : "Evet, etkinleştir",
      });
      if (!choice.ok) return;
      const done = await act(toggle, () => wf(`/api/workforce/agents/${detail.employee_id}/active`, "PUT", {active: !detail.active}),
        detail.active ? `${employee.name} pasifleştirildi.` : `${employee.name} etkinleştirildi.`);
      if (done) { await HQ.refresh(); await reload(); }
    };
    controls.append(toggle);

    const limit = document.createElement("input");
    limit.type = "number";
    limit.min = "0"; limit.max = "1000000"; limit.step = "1000";
    limit.value = String(detail.daily_token_limit);
    const limitButton = h("button", "ghost", "Limiti kaydet");
    limitButton.type = "submit";
    const limitForm = formRow("Günlük token limiti", limit, limitButton);
    limitForm.onsubmit = async (event) => {
      event.preventDefault();
      const value = Number(limit.value);
      if (!Number.isInteger(value) || value < 0 || value > 1000000) { showError("Günlük token limiti 0 ile 1.000.000 arasında tam sayı olmalı."); return; }
      if (await act(limitButton, () => wf(`/api/workforce/agents/${detail.employee_id}/budget`, "PUT", {daily_token_limit: value}), "Günlük token limiti kaydedildi.")) await reload();
    };
    controls.append(limitForm);

    const model = document.createElement("input");
    model.type = "text";
    model.maxLength = 220;
    model.placeholder = "örn. groq:llama-3.3-70b-versatile";
    model.value = detail.model_preference || "";
    const modelButton = h("button", "ghost", "Modeli kaydet");
    modelButton.type = "submit";
    const modelForm = formRow("Model tercihi (provider:model, boş = varsayılan)", model, modelButton);
    modelForm.onsubmit = async (event) => {
      event.preventDefault();
      const value = model.value.trim();
      if (await act(modelButton, () => wf(`/api/workforce/agents/${detail.employee_id}/model`, "PUT", {model_preference: value || null}), "Model tercihi kaydedildi.")) await reload();
    };
    controls.append(modelForm);
    controls.append(toolToggles(employee, detail, reload));
    out.push(controls);
    return out;
  }

  // Patron, çalışanın rol araçlarını tek tek yasaklayabilir (profile.forbidden); insan-yalnız işlemler zaten kapalıdır.
  function toolToggles(employee, detail, reload) {
    const box = h("div", "wf-section");
    box.append(h("h3", "", "Araç yetkileri"));
    const known = [...new Set([...(detail.tools || []).filter((id) => id.includes(".")), ...(detail.denied_tools || [])])].sort();
    if (!known.length) { box.append(h("p", "muted", "Bu çalışanın yönetilebilir aracı yok.")); return box; }
    const checks = known.map((id) => {
      const label = h("label", "wf-tool-toggle");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = !(detail.denied_tools || []).includes(id);
      input.dataset.tool = id;
      label.append(input, " " + id);
      box.append(label);
      return input;
    });
    const save = h("button", "ghost", "Araç yetkilerini kaydet");
    save.type = "button";
    save.onclick = async () => {
      const denied = checks.filter((input) => !input.checked).map((input) => input.dataset.tool);
      if (await act(save, () => wf(`/api/workforce/agents/${detail.employee_id}/tools`, "PUT", {denied}), "Araç yetkileri kaydedildi.")) await reload();
    };
    box.append(save);
    return box;
  }

  function historyRow(item) {
    const row = h("li");
    row.dataset.tone = (ITEM_STATUS[item.status] || [0, "muted"])[1];
    const top = h("div", "wf-item-top");
    top.append(h("strong", "", item.title), itemPill(item.status));
    const meta = h("div", "wf-meta");
    meta.append(h("small", "", `Hedef işi · ${item.department || "—"}${item.tokens_used ? " · " + number.format(item.tokens_used) + " token" : ""}${item.completed_at ? " · " + fmt(item.completed_at) : ""}`));
    meta.append(sourceBadge(item.output_source, item.verified) || badge("çıktı yok", "muted"));
    row.append(top, meta);
    if (item.instruction) row.append(h("small", "dim", clip(item.instruction, 220)));
    return row;
  }

  function tasksTab(detail) {
    const out = [];
    out.push(h("h3", "", "Şu anki iş"));
    if (detail.current_item) {
      const ul = h("ul", "detail-list");
      ul.append(historyRow(detail.current_item));
      out.push(ul);
    } else out.push(h("p", "muted", "Şu anda açık iş yok."));
    out.push(h("h3", "", `Geçmiş (son ${detail.history.length})`));
    if (detail.history.length) {
      const ul = h("ul", "detail-list");
      ul.append(...detail.history.map(historyRow));
      out.push(ul);
    } else out.push(h("p", "muted", "Bu çalışana henüz iş atanmadı."));
    return out;
  }

  function reportsTab(detail) {
    const done = detail.history.filter((item) => item.output);
    if (!done.length) return [h("p", "muted", "Bu çalışanın kaydedilmiş çıktısı veya raporu yok.")];
    return done.map((item) => {
      const card = h("article", "wf-report-card");
      const top = h("div", "wf-item-top");
      top.append(h("strong", "", item.title), itemPill(item.status));
      const meta = h("div", "wf-meta");
      const src = sourceBadge(item.output_source, item.verified);
      if (src) meta.append(src);
      meta.append(h("small", "dim", `${item.completed_at ? fmt(item.completed_at) : ""}`));
      card.append(top, meta, textBlock(item.output));
      return card;
    });
  }

  function performanceTab(detail) {
    const m = detail.metrics;
    const grid = h("div", "perf-grid");
    grid.append(
      metric("Tamamlanan", m.completed, "green"), metric("Başarısız", m.failed, "red"), metric("Açık", m.open, "violet"),
      metric("Kabul edilen", m.accepted, "cyan"),
      metric("Başarı oranı", m.success_rate === null ? "veri yok" : Math.round(m.success_rate * 100) + "%", "cyan"),
      metric("Bugünkü token", `${number.format(m.tokens_today)} / ${number.format(detail.daily_token_limit)}`, "amber"),
      metric("Bugünkü çağrı", m.calls_today, "amber"));
    return [grid, h("p", "source", "Değerler kayıtlı iş öğelerinden ve bugünkü (UTC) ajan çağrılarından hesaplanır. “veri yok”, henüz biten iş olmadığı anlamına gelir.")];
  }

  function memoryTab(employee, detail, memories, reload) {
    const out = [];
    if (memories === null) {
      out.push(h("p", "muted", "Hafıza kayıtları alınamadı."));
    } else if (!memories.length) {
      out.push(h("p", "muted", "Arşivlenmemiş hafıza kaydı yok."));
    } else {
      const ul = h("ul", "detail-list wf-memories");
      for (const row of memories) {
        const li = h("li");
        li.dataset.tone = row.verified ? "green" : "muted";
        const top = h("div", "wf-meta");
        top.append(badge(MEMORY_KIND[row.kind] || row.kind, "cyan"), badge(row.verified ? "Doğrulanmış" : "Doğrulanmamış", row.verified ? "green" : "muted"));
        const src = row.source === "MOCK" ? badge("MOCK · doğrulanmamış", "amber") : badge("Kaynak: " + row.source, "muted");
        top.append(src);
        if (row.kind === "customer_fact") top.append(badge(row.consent_confirmed ? "Rıza onaylı" : "Rıza yok", row.consent_confirmed ? "green" : "red"));
        li.append(top, textBlock(row.content));
        const info = [fmt(row.created_at), row.goal_id ? "hedef #" + row.goal_id : "", row.expires_at ? "süre sonu " + fmt(row.expires_at) : ""].filter(Boolean).join(" · ");
        li.append(h("small", "dim", info));
        const remove = h("button", "ghost", "Arşivle");
        remove.type = "button";
        remove.setAttribute("aria-label", `Hafıza kaydını arşivle: ${clip(row.content, 40)}`);
        remove.onclick = async () => {
          const choice = await confirmDialog({
            title: "Hafıza kaydı arşivlensin mi?",
            body: "Kayıt silinmez, arşivlenir ve çalışanın ajan isteklerinde artık kullanılmaz.",
            confirm: "Evet, arşivle", danger: true,
          });
          if (!choice.ok) return;
          if (await act(remove, () => wf(`/api/workforce/agents/${detail.employee_id}/memories/${row.id}`, "DELETE"), "Hafıza kaydı arşivlendi.")) await reload();
        };
        li.append(remove);
        ul.append(li);
      }
      out.push(ul);
    }

    const form = h("form", "wf-form wf-memory-form");
    form.append(h("h3", "", "Hafızaya ekle (yalnız patron)"));
    const kind = document.createElement("select");
    for (const value of ["business_rule", "company_fact", "customer_fact"]) kind.append(new Option(MEMORY_KIND[value], value));
    const kindLabel = h("label", "", "Tür");
    kindLabel.append(kind);
    const content = document.createElement("textarea");
    content.rows = 3; content.maxLength = 1000; content.required = true;
    const contentLabel = h("label", "", "İçerik (en çok 1000 karakter)");
    contentLabel.append(content);
    const consent = document.createElement("input");
    consent.type = "checkbox";
    const consentLabel = h("label", "check", "");
    consentLabel.append(consent, document.createTextNode("Bu müşteri bilgisinin saklanması için açık rıza alındığını doğruluyorum."));
    consentLabel.hidden = true;
    kind.onchange = () => { consentLabel.hidden = kind.value !== "customer_fact"; if (consentLabel.hidden) consent.checked = false; };
    const submit = h("button", "primary", "Hafızaya ekle");
    submit.type = "submit";
    form.append(kindLabel, contentLabel, consentLabel, h("small", "dim", "API anahtarı, parola veya gizli bilgi yazmayın. Kayıt “doğrulanmış” sayılır."), submit);
    form.onsubmit = async (event) => {
      event.preventDefault();
      const text = content.value.trim();
      if (!text) { showError("Hafıza içeriği boş olamaz."); return; }
      if (kind.value === "customer_fact" && !consent.checked) { showError("Müşteri bilgisi için açık rıza kutusunu işaretleyin."); return; }
      const body = {kind: kind.value, content: text, consent_confirmed: kind.value === "customer_fact" && consent.checked};
      if (await act(submit, () => wf(`/api/workforce/agents/${detail.employee_id}/memories`, "POST", body), "Hafıza kaydı eklendi.")) await reload();
    };
    out.push(form);
    return out;
  }

  function messagesTab(detail) {
    if (!detail.messages.length) return [h("p", "muted", "Bu çalışanla ilgili mesaj yok.")];
    const ul = h("ul", "detail-list");
    for (const message of detail.messages) {
      const outgoing = message.sender_id === detail.employee_id;
      const li = h("li");
      li.dataset.tone = outgoing ? "cyan" : "violet";
      const top = h("div", "wf-item-top");
      top.append(h("strong", "", outgoing ? `Giden → ${message.recipient}` : `Gelen ← ${message.sender}`), badge(MESSAGE_KIND[message.kind] || message.kind, "muted"));
      li.append(top, textBlock(clip(message.body, 800)), h("small", "dim", `${fmt(message.created_at)}${message.goal_id ? " · hedef #" + message.goal_id : ""}`));
      ul.append(li);
    }
    return [ul];
  }

  // ---------------------------------------------------------------- yaşam döngüsü
  function refreshViews() {
    const view = activeView();
    renderGoalList();
    renderTools();
    renderParticipantChoices();
    if (view === "komuta") { loadGoalDetail(); loadSchedules(); }
    if (view === "toplanti") { renderMeetingList(); loadMeetingDetail(); }
  }

  function init() {
    initGoals();
    initMeetings();
    $("#hq-drawer-body").addEventListener("input", () => { drawerDirty = true; });
    document.addEventListener("hq:workforce", refreshViews);
    window.addEventListener("hashchange", () => setTimeout(refreshViews, 0));
    document.addEventListener("hq:logout", () => { lastRender.clear(); Object.assign(S, {goal: null, meeting: null, reportOpen: null}); });
  }

  window.WF = {openEmployee, wf, confirmDialog};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
