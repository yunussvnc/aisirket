/* Genel Merkez: izometrik sanal ofis, canlı faaliyet akışı, çalışan profilleri ve
   finans görselleri. Tüm durumlar mevcut backend API'lerinden türetilir; hiçbir
   çalışma durumu uydurulmaz. Görsel yük tamamen tarayıcıda SVG/CSS ile çizilir. */
(() => {
  const NS = "http://www.w3.org/2000/svg";
  const TW = 40, TH = 20;
  const POLL_MS = 15000;
  const ACCENTS = ["#ff5fa2", "#ffb547", "#3ee6ff", "#5cf2a5", "#9b7bff", "#4d8dff", "#ff7a45"];
  const ATLAS_ACCENT = "#3ee6ff", BOSS_ACCENT = "#ffd479";
  const money = new Intl.NumberFormat("tr-TR", {style: "currency", currency: "TRY", maximumFractionDigits: 0});
  const number = new Intl.NumberFormat("tr-TR");

  const STATE = {
    plan: {label: "Plan yapıyor", tone: "cyan"},
    review: {label: "Planı inceliyor", tone: "violet"},
    queue: {label: "Kuyrukta görev var", tone: "amber"},
    work: {label: "Görev yürütüyor", tone: "cyan"},
    assigned: {label: "Departman görevinde", tone: "violet"},
    idle: {label: "Hazır · görev bekliyor", tone: "green"},
    off: {label: "Pasif · etkin değil", tone: "muted"},
    halt: {label: "Acil durdurma", tone: "red"},
    meeting: {label: "Toplantıda", tone: "violet"},
  };
  // /api/workforce/office durumları görsel durumlara eşlenir; etiketler kişi düzeyindedir.
  const OFFICE_STATE = {working: "work", queued: "queue", waiting_dependency: "assigned", idle: "idle", inactive: "off", emergency_stop: "halt"};
  const OFFICE_LABEL = {work: "Görev yürütüyor", queue: "Sırada işi var", assigned: "Bağımlılık bekliyor", idle: "Hazır · iş bekliyor", off: "Pasif · etkin değil", halt: "Acil durdurma"};
  const WF_ACTIVE = ["planning", "running", "needs_staffing", "synthesizing", "awaiting_approval"];
  const TASK_KIND = {mock_plan: "Atlas planı", mock_review: "Plan incelemesi", department_execute: "Departman yürütmesi",
    atlas_orchestrate: "Atlas ekip planı", agent_work: "Çalışan görevi", atlas_synthesize: "Atlas sentezi",
    meeting_round: "Toplantı turu", meeting_conclude: "Toplantı kararı", tool_call: "Araç çağrısı"};
  const TASK_ACTOR = {atlas_orchestrate: "Atlas", atlas_synthesize: "Atlas", mock_plan: "Atlas", mock_review: "Atlas",
    agent_work: "Çalışan", meeting_round: "Toplantı", meeting_conclude: "Toplantı", tool_call: "Araç", department_execute: "Departman"};
  // agent_work sonucu "[MOCK] Arda (rol, departman) ..." ile başlar; ad bilinirse aktör olarak kullanılır.
  const workerName = (task) => (task.kind === "agent_work" && /^(?:\[[A-Z]+\]\s*)+(\S+) \(/.exec(task.result || "")?.[1]) || null;
  const TASK_STATUS = {queued: "kuyrukta", running: "çalışıyor", done: "tamamlandı", failed: "başarısız", cancelled: "iptal edildi"};
  const ASSIGN_STATUS = {assigned: "Atandı", completed: "Tamamlandı", failed: "Başarısız", cancelled: "İptal edildi"};
  const LEAD_STATUS = {discovered: "yeni aday", awaiting_approval: "teklif onay bekliyor", qualified: "nitelikli", opted_out: "iletişim kapalı", hot: "SICAK ADAY"};

  const hq = {
    org: null, goals: [], assignments: new Map(), usage: new Map(), ops: null, finance: null,
    tokens: null, leads: [], businesses: [], opportunities: [], timer: null, zoom: 1, loaded: false,
    office: null, officeById: new Map(), wfGoals: [], wfDetails: new Map(), meetings: [], pendingDecisions: 0,
    toolCalls: null, wfMessages: new Map(), approvals: null,
  };

  const $ = (selector) => document.querySelector(selector);
  function el(tag, attrs = {}, parent) {
    const node = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs)) if (value !== undefined && value !== null) node.setAttribute(key, value);
    if (parent) parent.append(node);
    return node;
  }
  function h(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  const iso = (x, y, z = 0) => [(x - y) * TW / 2, (x + y) * TH / 2 - z];
  const pts = (list) => list.map(([x, y, z]) => iso(x, y, z).map((v) => v.toFixed(1)).join(",")).join(" ");

  // ---------------------------------------------------------------- veri
  async function api(path) {
    const response = await fetch(path, {headers: {Accept: "application/json"}});
    if (response.status === 401) { stop(); throw new Error("401"); }
    if (!response.ok) { const error = new Error(path); error.status = response.status; throw error; }
    return response.json();
  }
  const safe = (promise, fallback) => promise.catch((error) => {
    if (error.message === "401") throw error;
    return fallback;
  });

  // Gerçek sağlayıcı etiketi (OPENROUTER, NIM, GROQ, GEMINI, OLLAMA, EVREN...); kayıt eskiyse EVREN varsayılır.
  const providerLabel = (usage) => String(usage?.provider || "EVREN").toUpperCase();
  const LOCAL_SOURCES = new Set(["MOCK", "OLLAMA"]);
  const isRemotePlan = (source) => Boolean(source) && !LOCAL_SOURCES.has(source);

  function parsePlan(result) {
    if (!result) return null;
    const match = /^\[([A-Z][A-Z0-9_]{1,23})\] (\{.*)$/s.exec(result);
    if (!match) return null;
    try {
      const data = JSON.parse(match[2]);
      return Array.isArray(data.steps) ? {source: match[1], steps: data.steps} : null;
    } catch { return null; }
  }

  async function refresh() {
    if (!hq.org) return;
    setSync("Senkronize ediliyor", "busy");
    try {
      const [goals, ops, finance, tokens, leads, businesses, opportunities, approvals] = await Promise.all([
        api("/api/goals"), safe(api("/api/operations"), null), safe(api("/api/finance"), null),
        safe(api("/api/token-budgets"), null), safe(api("/api/leads"), []), safe(api("/api/businesses"), []),
        safe(api("/api/opportunities"), []), safe(api("/api/approvals"), null),
      ]);
      Object.assign(hq, {goals, ops, finance, tokens, leads, businesses, opportunities, approvals});
      await refreshWorkforce();
      // Ayrıntı yalnız son hedefler ve sağlayıcı kaydı olanlar için alınır (sunucu yükü sınırlı).
      const recent = goals.slice(0, 8);
      const withProvider = goals.slice(0, 20).filter((goal) => goal.tasks.some((task) => task.evren_status));
      await Promise.all([
        ...recent.map(async (goal) => hq.assignments.set(goal.id, await safe(api(`/api/goals/${goal.id}/assignments`), []))),
        ...withProvider.map(async (goal) => hq.usage.set(goal.id, await safe(api(`/api/goals/${goal.id}/provider-usage`), []))),
      ]);
      hq.loaded = true;
      render();
      setSync("Canlı · " + new Date().toLocaleTimeString("tr-TR", {hour: "2-digit", minute: "2-digit", second: "2-digit"}), "ok");
    } catch (error) {
      if (error.message !== "401") setSync("Bağlantı sorunu · yeniden denenecek", "warn");
    }
  }

  // Kişi düzeyi veri: ofis anlık görüntüsü, iş gücü hedefleri (en çok 3 etkin hedefin ayrıntısı),
  // toplantılar ve (varsa) araç onayları. Her biri başarısız olursa eski türetmeye düşülür.
  // Araç onayı uç noktası isteğe bağlıdır: varlığı bir kez OpenAPI şemasından okunur (404 gürültüsü olmaz).
  async function toolCallsSupported() {
    if (hq.toolApi === undefined) {
      try {
        const schema = await (await fetch("/openapi.json", {headers: {Accept: "application/json"}})).json();
        hq.toolApi = Boolean(schema.paths && schema.paths["/api/workforce/tool-calls"]);
      } catch { hq.toolApi = false; }
    }
    return hq.toolApi;
  }

  async function refreshWorkforce() {
    const toolsOn = await toolCallsSupported();
    const [office, wfGoals, meetings, toolCalls] = await Promise.all([
      safe(api("/api/workforce/office"), null), safe(api("/api/workforce/goals"), []),
      safe(api("/api/workforce/meetings"), []),
      toolsOn ? safe(api("/api/workforce/tool-calls?status=awaiting_approval"), null) : null,
    ]);
    hq.office = office;
    const budgetMissing = office?.company_token_budget_missing === true;
    for (const id of ["#wf-budget-notice", "#fin-budget-notice"]) { const note = $(id); if (note) note.hidden = !budgetMissing; }
    hq.officeById = new Map((office?.employees || []).map((row) => [row.employee_id, row]));
    hq.wfGoals = wfGoals;
    hq.meetings = meetings;
    hq.toolCalls = Array.isArray(toolCalls) ? toolCalls.filter((row) => !row.status || row.status === "awaiting_approval") : null;
    const active = wfGoals.filter((goal) => WF_ACTIVE.includes(goal.status)).slice(0, 3);
    const details = await Promise.all(active.map(async (goal) => [goal.id, await safe(api(`/api/workforce/goals/${goal.id}`), null)]));
    hq.wfDetails = new Map(details.filter(([, detail]) => detail));
    // Zengin faaliyet akışı için aynı ≤3 hedefin şirket içi mesajları.
    const messages = await Promise.all(active.map(async (goal) => [goal.id, await safe(api(`/api/workforce/goals/${goal.id}/messages`), [])]));
    hq.wfMessages = new Map(messages);
    // Patron kararı bekleyen toplantı maddeleri: en çok 3 son tamamlanmış toplantının ayrıntısı.
    const concluded = meetings.filter((row) => row.status === "concluded").slice(0, 3);
    const decisions = await Promise.all(concluded.map((row) => safe(api(`/api/workforce/meetings/${row.id}`), null)));
    hq.pendingDecisions = decisions.flatMap((row) => row?.decisions || [])
      .filter((row) => row.status === "open" && (row.requires_patron || row.kind === "approval_required")).length;
    document.dispatchEvent(new CustomEvent("hq:workforce"));
  }

  function start(org) {
    hq.org = org;
    $("#hq-status-strip").hidden = false;
    $("#hq-company").textContent = org.name;
    route();
    refresh();
    clearInterval(hq.timer);
    hq.timer = setInterval(() => { if (document.visibilityState === "visible") refresh(); }, POLL_MS);
  }
  function stop() {
    clearInterval(hq.timer);
    hq.timer = null;
    hq.org = null;
    hq.toolApi = undefined;
    $("#hq-status-strip").hidden = true;
    closeDrawer();
  }

  // ---------------------------------------------------------------- durum türetme
  function deptAssignments(departmentName) {
    const rows = [];
    for (const goal of hq.goals) {
      for (const row of hq.assignments.get(goal.id) || []) if (row.department === departmentName) rows.push({...row, goal});
    }
    return rows;
  }
  function planSteps(departmentName) {
    const rows = [];
    for (const goal of hq.goals.slice(0, 20)) {
      for (const task of goal.tasks) {
        const plan = task.kind === "mock_plan" && parsePlan(task.result);
        if (plan) plan.steps.forEach((step, index) => {
          if (!departmentName || step.department === departmentName) rows.push({goal, source: plan.source, index, ...step});
        });
      }
    }
    return rows;
  }
  const allTasks = () => hq.goals.flatMap((goal) => goal.tasks.map((task) => ({...task, goal})));

  function departmentOf(employee) {
    return hq.org.departments.find((row) => row.id === employee.department_id) || null;
  }
  function isAtlas(employee) { return employee.department_id === null && employee.manager_id === null; }

  const officeEntry = (employee) => hq.officeById.get(employee.id) || null;
  const stateLabel = (key) => (hq.office && OFFICE_LABEL[key]) || STATE[key].label;
  const inMeeting = (employee) => Boolean(officeEntry(employee)?.in_meeting);
  function employeeState(employee) {
    const entry = officeEntry(employee);
    if (entry && OFFICE_STATE[entry.state]) return OFFICE_STATE[entry.state];
    return legacyState(employee);
  }
  // /api/workforce/office alınamazsa eski departman düzeyi türetme kullanılır.
  function legacyState(employee) {
    if (hq.ops?.stopped) return "halt";
    if (!employee.active) return "off";
    const tasks = allTasks();
    if (isAtlas(employee)) {
      if (tasks.some((t) => t.kind === "mock_plan" && t.status === "running")) return "plan";
      if (tasks.some((t) => t.kind === "mock_review" && t.status === "running")) return "review";
      if (tasks.some((t) => ["mock_plan", "mock_review"].includes(t.kind) && t.status === "queued")) return "queue";
      return "idle";
    }
    const department = departmentOf(employee);
    if (!department) return "idle";
    const open = deptAssignments(department.name).filter((row) => row.status === "assigned");
    if (open.some((row) => row.execution_task_id && row.goal.tasks.some((t) => t.kind === "department_execute" && t.status === "running"))) return "work";
    if (open.length) return "assigned";
    return "idle";
  }

  // ---------------------------------------------------------------- ofis çizimi
  const LAYOUT = {
    floor: {x: 0, y: 0, w: 37, d: 42.75},
    boss: {x: 1, y: 1, w: 10.5, d: 8},
    atlas: {x: 13.25, y: 1, w: 10.5, d: 8},
    meeting: {x: 25.5, y: 1, w: 10.5, d: 8},
    zones: [
      {x: 1, y: 11.25, w: 10.5, d: 9}, {x: 13.25, y: 11.25, w: 10.5, d: 9}, {x: 25.5, y: 11.25, w: 10.5, d: 9},
      {x: 1, y: 22, w: 10.5, d: 9}, {x: 13.25, y: 22, w: 10.5, d: 9}, {x: 25.5, y: 22, w: 10.5, d: 9},
      // 7. departman (Animasyon Stüdyosu) için alt sıra
      {x: 13.25, y: 32.75, w: 10.5, d: 9},
    ],
  };

  function defs(svg) {
    const d = el("defs", {}, svg);
    const grad = (id, stops, attrs = {}) => {
      const g = el("linearGradient", {id, ...attrs}, d);
      for (const [offset, color, opacity = 1] of stops) el("stop", {offset, "stop-color": color, "stop-opacity": opacity}, g);
    };
    grad("g-floor", [["0", "var(--floor-a)"], ["1", "var(--floor-b)"]], {x1: 0, y1: 0, x2: 1, y2: 1});
    grad("g-slab-l", [["0", "var(--slab-a)"], ["1", "var(--slab-b)"]], {x1: 0, y1: 0, x2: 0, y2: 1});
    grad("g-slab-r", [["0", "var(--slab-b)"], ["1", "var(--slab-c)"]], {x1: 0, y1: 0, x2: 0, y2: 1});
    grad("g-glass", [["0", "#7fe9ff", .22], ["1", "#7fe9ff", .02]], {x1: 0, y1: 0, x2: 0, y2: 1});
    grad("g-beam", [["0", "#3ee6ff", .0], ["1", "#3ee6ff", .45]], {x1: 0, y1: 0, x2: 0, y2: 1});
    grad("g-screen", [["0", "#1b3a7a"], ["1", "#0a1530"]], {x1: 0, y1: 0, x2: 0, y2: 1});
    const radial = el("radialGradient", {id: "g-spot"}, d);
    el("stop", {offset: "0", "stop-color": "#3ee6ff", "stop-opacity": .35}, radial);
    el("stop", {offset: "1", "stop-color": "#3ee6ff", "stop-opacity": 0}, radial);
    const radial2 = el("radialGradient", {id: "g-spot-gold"}, d);
    el("stop", {offset: "0", "stop-color": BOSS_ACCENT, "stop-opacity": .3}, radial2);
    el("stop", {offset: "1", "stop-color": BOSS_ACCENT, "stop-opacity": 0}, radial2);
  }

  function box(parent, x, y, w, d, h, {top, left, right, stroke, className, z = 0} = {}) {
    const g = el("g", {class: className}, parent);
    el("polygon", {points: pts([[x, y + d, z], [x + w, y + d, z], [x + w, y + d, z + h], [x, y + d, z + h]]), fill: left, class: "face-l"}, g);
    el("polygon", {points: pts([[x + w, y, z], [x + w, y + d, z], [x + w, y + d, z + h], [x + w, y, z + h]]), fill: right, class: "face-r"}, g);
    el("polygon", {points: pts([[x, y, z + h], [x + w, y, z + h], [x + w, y + d, z + h], [x, y + d, z + h]]), fill: top, class: "face-t"}, g);
    if (stroke) el("polyline", {points: pts([[x, y + d, z + h], [x + w, y + d, z + h], [x + w, y, z + h]]), fill: "none", stroke, "stroke-width": 1.2, opacity: .9}, g);
    return g;
  }

  function floorRect(parent, r, fill, stroke, opacity = 1) {
    return el("polygon", {points: pts([[r.x, r.y], [r.x + r.w, r.y], [r.x + r.w, r.y + r.d], [r.x, r.y + r.d]]), fill, stroke, "stroke-width": 1, opacity}, parent);
  }

  function walls(parent, r, accent, height = 54) {
    const g = el("g", {class: "walls"}, parent);
    el("polygon", {points: pts([[r.x, r.y, 0], [r.x + r.w, r.y, 0], [r.x + r.w, r.y, height], [r.x, r.y, height]]), fill: "url(#g-glass)", stroke: accent, "stroke-opacity": .35}, g);
    el("polygon", {points: pts([[r.x, r.y, 0], [r.x, r.y + r.d, 0], [r.x, r.y + r.d, height], [r.x, r.y, height]]), fill: "url(#g-glass)", stroke: accent, "stroke-opacity": .35}, g);
    el("polyline", {points: pts([[r.x, r.y + r.d, height], [r.x, r.y, height], [r.x + r.w, r.y, height]]), fill: "none", stroke: accent, "stroke-width": 2, class: "neon"}, g);
    // dikey cam çıtaları
    for (let i = 2; i < r.w; i += 2) el("line", {...line(iso(r.x + i, r.y, 0), iso(r.x + i, r.y, height)), stroke: accent, "stroke-opacity": .18}, g);
    for (let i = 2; i < r.d; i += 2) el("line", {...line(iso(r.x, r.y + i, 0), iso(r.x, r.y + i, height)), stroke: accent, "stroke-opacity": .18}, g);
    return g;
  }
  const line = ([x1, y1], [x2, y2]) => ({x1, y1, x2, y2});

  // Düzlem üzerine (x sabit, +x'e bakan yüz) içerik çizmek için matris.
  function onPlaneX(parent, x, y, z) {
    const [ox, oy] = iso(x, y, z);
    return el("g", {transform: `matrix(1 -0.5 0 1 ${ox.toFixed(1)} ${oy.toFixed(1)})`}, parent);
  }
  // y sabit, +y'ye bakan yüz.
  function onPlaneY(parent, x, y, z) {
    const [ox, oy] = iso(x, y, z);
    return el("g", {transform: `matrix(1 0.5 0 1 ${ox.toFixed(1)} ${oy.toFixed(1)})`}, parent);
  }

  function label(parent, [x, y], title, subtitle, accent, className = "") {
    const g = el("g", {class: "plate " + className, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`}, parent);
    const compact = !subtitle;
    const width = Math.max(title.length * (compact ? 6.1 : 7.4), (subtitle || "").length * 5.6) + 26;
    el("rect", {x: -width / 2, y: compact ? -10 : -15, width, height: subtitle ? 34 : 20, rx: compact ? 10 : 8, class: "plate-bg", stroke: accent}, g);
    el("circle", {cx: -width / 2 + 10, cy: compact ? 0 : -4, r: 3, fill: accent}, g);
    const t = el("text", {x: -width / 2 + 19, y: compact ? 3.6 : 0, class: "plate-title"}, g);
    t.textContent = title;
    if (subtitle) {
      const s = el("text", {x: -width / 2 + 19, y: 13, class: "plate-sub"}, g);
      s.textContent = subtitle;
    }
    return g;
  }

  function plant(parent, x, y) {
    const g = el("g", {class: "decor"}, parent);
    box(g, x, y, .6, .6, 12, {top: "#1d2950", left: "#121a38", right: "#0c1228"});
    const [cx, cy] = iso(x + .3, y + .3, 12);
    for (const [dx, dy, r] of [[0, -10, 7], [-6, -5, 5.5], [6, -5, 5.5], [0, -16, 4.5]]) el("circle", {cx: cx + dx, cy: cy + dy, r, fill: "#1fbf8a", opacity: .85}, g);
    el("circle", {cx: cx - 2, cy: cy - 13, r: 2, fill: "#7dffd0", opacity: .6}, g);
  }

  function screenContent(g, state, accent, w, hgt) {
    el("rect", {x: 0, y: 0, width: w, height: hgt, class: "screen-bg"}, g);
    if (state === "off") return;
    const clip = "clip-" + Math.random().toString(36).slice(2, 8);
    const cp = el("clipPath", {id: clip}, g);
    el("rect", {x: 1, y: 1, width: w - 2, height: hgt - 2}, cp);
    const inner = el("g", {"clip-path": `url(#${clip})`}, g);
    if (state === "work" || state === "plan" || state === "review") {
      const scroll = el("g", {class: "code-scroll"}, inner);
      for (let i = 0; i < 12; i++) {
        const len = 4 + ((i * 7) % 11);
        el("rect", {x: 2 + (i % 3) * 2, y: 2 + i * 3.2, width: len, height: 1.4, rx: .7, fill: i % 4 === 0 ? "#ff8fd0" : accent, opacity: .85}, scroll);
      }
    } else if (state === "assigned" || state === "queue") {
      for (let i = 0; i < 3; i++) el("rect", {x: 2 + i * 6, y: hgt - 3 - (4 + i * 3), width: 4, height: 4 + i * 3, fill: accent, opacity: .7, class: "bar-pulse"}, inner);
    } else if (state === "halt") {
      el("rect", {x: 0, y: 0, width: w, height: hgt, fill: "#ff4d6d", opacity: .35, class: "blink"}, inner);
    } else {
      el("rect", {x: 2, y: 2, width: w - 4, height: 3, rx: 1, fill: accent, opacity: .45}, inner);
      el("rect", {x: 2, y: 7, width: (w - 4) * .6, height: 2, rx: 1, fill: accent, opacity: .3}, inner);
      el("circle", {cx: w - 6, cy: hgt - 6, r: 3, fill: "none", stroke: accent, "stroke-width": 1, opacity: .5}, inner);
    }
  }

  function workstation(parent, employee, desk, accent, {big = false} = {}) {
    const state = employeeState(employee);
    const away = inMeeting(employee);
    const entry = officeEntry(employee);
    const progress = entry?.goal_progress;
    const progressText = progress ? `${progress.items_done}/${progress.items_total} iş` : "";
    const g = el("g", {
      class: `ws state-${state}${away ? " in-meeting" : ""}`, "data-employee": employee.id, tabindex: 0, role: "button",
      "aria-label": `${employee.name}, ${employee.role}. ${stateLabel(state)}.${away ? " Toplantıda." : ""}${progressText ? " Hedef ilerlemesi " + progressText + "." : ""} Profili aç.`,
    }, parent);
    g.style.setProperty("--accent", accent);
    const {x, y, w, d} = desk;
    const deskH = 15;
    // sandalye ve çalışan (masanın arkasında, izleyiciye dönük)
    const px = x + w * .6, py = y - .15;
    const [sx, sy] = iso(px, py, 0);
    const S = big ? 1.02 : .92, top = sy - 6 - 64 * S;
    const seat = el("g", {class: "chair"}, g);
    el("path", {d: `M${sx - 25 * S} ${sy - 8}v${-38 * S}q0 -9 9 -9h${32 * S - 18}q9 0 9 9v${38 * S}Z`, class: "chair-back"}, seat);
    el("path", {d: `M${sx - 25 * S} ${sy - 8}v${-38 * S}q0 -9 9 -9h${32 * S - 18}q9 0 9 9v${38 * S}`, fill: "none", stroke: accent, "stroke-opacity": .55, "stroke-width": 1.2}, seat);
    const person = el("g", {class: "person", transform: `translate(${(sx - 32 * S).toFixed(1)} ${top.toFixed(1)}) scale(${S})`}, g);
    const bob = el("g", {class: "bob"}, person);
    bob.append(window.Avatars.portrait(employee.name));
    // masa
    box(g, x, y, w, d, deskH, {top: "var(--desk-top)", left: "var(--desk-l)", right: "var(--desk-r)", stroke: accent, className: "desk"});
    // klavye ve eller
    const kb = [[px - .7, y + .25, deskH + .5], [px + .5, y + .25, deskH + .5], [px + .5, y + .65, deskH + .5], [px - .7, y + .65, deskH + .5]];
    el("polygon", {points: pts(kb), class: "keyboard"}, g);
    if (state !== "off") {
      const skin = el("g", {class: "hands"}, g);
      const [hx, hy] = iso(px - .1, y + .4, deskH + 2);
      el("ellipse", {cx: hx - 6, cy: hy, rx: 3, ry: 1.8, class: "hand h1"}, skin);
      el("ellipse", {cx: hx + 6, cy: hy, rx: 3, ry: 1.8, class: "hand h2"}, skin);
    }
    // monitör: masanın sol ucunda, çalışana dönük
    const mx = x + .4, my0 = y + .2, my1 = y + Math.min(d - .2, big ? 1.45 : 1.25);
    const mh = big ? 28 : 23, lift = 5;
    const [stx, sty] = iso(mx, (my0 + my1) / 2, deskH);
    el("path", {d: `M${stx} ${sty} v${-lift - 2}`, class: "monitor-stand"}, g);
    el("ellipse", {cx: stx, cy: sty, rx: 5, ry: 2.4, class: "monitor-foot"}, g);
    const screen = onPlaneX(g, mx, my1, deskH + lift + mh);
    const screenW = (my1 - my0) * 22.36, screenH = mh;
    screenContent(screen, state, accent, screenW, screenH);
    if (state !== "off") el("polygon", {points: pts([[mx, my0, deskH], [mx, my1, deskH], [mx + 1.6, my1, deskH], [mx + 1.6, my0, deskH]]), class: "screen-glow", fill: accent}, g);
    // durum işareti
    const beacon = el("g", {class: "beacon", transform: `translate(${(sx + 22 * S).toFixed(1)} ${(top + 8).toFixed(1)})`}, g);
    el("circle", {r: 7, class: "beacon-ring"}, beacon);
    el("circle", {r: 3.2, class: "beacon-dot"}, beacon);
    // gerçek veriden gelen rozetler: hedef ilerlemesi (iş sayısı, yüzde değil) ve toplantı
    let chipY = top + 6;
    if (progressText) { chip(g, sx + 31 * S, chipY, progressText, "cyan"); chipY += 15; }
    if (away) chip(g, sx + 31 * S, chipY, "Toplantıda", "violet");
    // isim plakası
    const [tx, ty] = iso(x + w / 2, y + d, 0);
    const tag = el("g", {class: "nametag", transform: `translate(${tx.toFixed(1)} ${(ty + 10).toFixed(1)})`}, g);
    const text = employee.name;
    el("rect", {x: -(text.length * 3.4 + 9), y: -9, width: text.length * 6.8 + 18, height: 15, rx: 7.5, class: "nametag-bg"}, tag);
    const tt = el("text", {y: 2, class: "nametag-text"}, tag);
    tt.textContent = text;
    g.addEventListener("click", () => openEmployee(employee.id));
    g.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); openEmployee(employee.id); } });
    return {g, depth: x + y + d, state};
  }

  function chip(parent, x, y, text, tone) {
    const g = el("g", {class: "chip-svg", "data-tone": tone, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`}, parent);
    el("rect", {x: 0, y: -8, width: text.length * 5.3 + 10, height: 13, rx: 6.5, class: "chip-svg-bg"}, g);
    const t = el("text", {x: 5, y: 1.5, class: "chip-svg-text"}, g);
    t.textContent = text;
    return g;
  }

  const clip = (text, max) => (text.length > max ? text.slice(0, max - 1) + "…" : text);

  function drawOffice() {
    const svg = $("#hq-office");
    const [minX] = iso(0, LAYOUT.floor.d), [maxX] = iso(LAYOUT.floor.w, 0);
    const [, maxY] = iso(LAYOUT.floor.w, LAYOUT.floor.d);
    svg.setAttribute("viewBox", `${minX - 30} -150 ${maxX - minX + 60} ${maxY + 200}`);
    svg.replaceChildren();
    hq.fitted = false;
    defs(svg);
    const F = LAYOUT.floor;
    // Yüzen platform
    const slab = el("g", {class: "slab"}, svg);
    el("polygon", {points: pts([[F.x, F.y + F.d, 0], [F.x + F.w, F.y + F.d, 0], [F.x + F.w, F.y + F.d, -26], [F.x, F.y + F.d, -26]]), fill: "url(#g-slab-l)"}, slab);
    el("polygon", {points: pts([[F.x + F.w, F.y, 0], [F.x + F.w, F.y + F.d, 0], [F.x + F.w, F.y + F.d, -26], [F.x + F.w, F.y, -26]]), fill: "url(#g-slab-r)"}, slab);
    floorRect(slab, F, "url(#g-floor)", "var(--floor-edge)");
    el("polyline", {points: pts([[F.x, F.y + F.d, 0], [F.x + F.w, F.y + F.d, 0], [F.x + F.w, F.y, 0]]), fill: "none", stroke: "#3ee6ff", "stroke-width": 1.6, class: "neon"}, slab);
    for (let i = 0; i <= F.d; i += 1) el("line", {...line(iso(F.x, i), iso(F.x + F.w, i)), class: "gridline"}, slab);
    for (let i = 0; i <= F.w; i += 1) el("line", {...line(iso(i, F.y), iso(i, F.y + F.d)), class: "gridline"}, slab);

    const floorLayer = el("g", {class: "floor-layer"}, svg);
    const flowLayer = el("g", {class: "flow-layer"}, svg);
    const objects = [];
    const labels = [];
    const zoneLabels = [];
    const departments = hq.org.departments;
    const employees = hq.org.employees;
    const atlas = employees.find(isAtlas);

    // Patron odası
    const B = LAYOUT.boss;
    floorRect(floorLayer, B, "var(--room-floor)", BOSS_ACCENT, 1).classList.add("room-floor");
    el("ellipse", {cx: iso(B.x + B.w / 2, B.y + B.d / 2)[0], cy: iso(B.x + B.w / 2, B.y + B.d / 2)[1], rx: 130, ry: 65, fill: "url(#g-spot-gold)"}, floorLayer);
    walls(floorLayer, B, BOSS_ACCENT);
    const bossDesk = el("g", {class: "ws boss", tabindex: 0, role: "button", "aria-label": "Patron odası. Komuta merkezini aç."});
    bossDesk.style.setProperty("--accent", BOSS_ACCENT);
    const [bx, by] = iso(B.x + 6, B.y + 3.1);
    el("rect", {x: bx - 26, y: by - 74, width: 52, height: 66, rx: 14, class: "chair-back boss-chair"}, bossDesk);
    const silhouette = el("g", {class: "boss-silhouette", transform: `translate(${bx - 32} ${by - 70})`}, bossDesk);
    el("circle", {cx: 32, cy: 25, r: 12}, silhouette);
    el("path", {d: "M10 64c0-12 9-20 22-20s22 8 22 20Z"}, silhouette);
    box(bossDesk, B.x + 3, B.y + 3.3, 5.6, 2, 16, {top: "var(--desk-top)", left: "var(--desk-l)", right: "var(--desk-r)", stroke: BOSS_ACCENT});
    const bossScreen = onPlaneX(floorLayer, B.x + .06, B.y + 6.6, 52);
    el("rect", {width: 118, height: 36, rx: 3, class: "wall-screen"}, bossScreen);
    const st = el("text", {x: 8, y: 14, class: "wall-text"}, bossScreen);
    st.textContent = hq.ops?.stopped ? "OPERASYON DURDU" : "OPERASYON ETKİN";
    const st2 = el("text", {x: 8, y: 27, class: "wall-sub"}, bossScreen);
    st2.textContent = hq.finance ? "Bütçe " + money.format(hq.finance.available_kurus / 100) : "Finans bekleniyor";
    bossDesk.addEventListener("click", () => { location.hash = "komuta"; });
    bossDesk.addEventListener("keydown", (event) => { if (event.key === "Enter") location.hash = "komuta"; });
    objects.push({g: bossDesk, depth: B.x + B.y + 5});
    plant(floorLayer, B.x + .6, B.y + 6.8);
    labels.push([iso(B.x + B.w / 2, B.y, 74), "Patron Odası", "Komuta merkezine gir", BOSS_ACCENT]);

    // Atlas genel müdür odası
    const A = LAYOUT.atlas;
    floorRect(floorLayer, A, "var(--room-floor)", ATLAS_ACCENT).classList.add("room-floor");
    el("ellipse", {cx: iso(A.x + A.w / 2, A.y + A.d / 2)[0], cy: iso(A.x + A.w / 2, A.y + A.d / 2)[1], rx: 140, ry: 70, fill: "url(#g-spot)"}, floorLayer);
    walls(floorLayer, A, ATLAS_ACCENT);
    const activeGoals = hq.goals.filter((goal) => goal.tasks.some((t) => ["queued", "running"].includes(t.status))).length
      + hq.wfGoals.filter((goal) => ["planning", "running", "needs_staffing", "synthesizing"].includes(goal.status)).length;
    // hologram masası
    const [hx, hy] = iso(A.x + 9.2, A.y + 3, 0);
    const holo = el("g", {class: "holo"});
    objects.push({g: holo, depth: A.x + A.y + 14.7});
    el("ellipse", {cx: hx, cy: hy, rx: 34, ry: 17, class: "holo-base"}, holo);
    el("polygon", {points: `${hx - 30},${hy} ${hx + 30},${hy} ${hx + 18},${hy - 62} ${hx - 18},${hy - 62}`, fill: "url(#g-beam)", class: "holo-beam"}, holo);
    el("ellipse", {cx: hx, cy: hy - 64, rx: 22, ry: 11, class: "holo-ring spin"}, holo);
    const ht = el("text", {x: hx, y: hy - 70, class: "holo-num"}, holo);
    ht.textContent = String(activeGoals);
    const hs = el("text", {x: hx, y: hy - 50, class: "holo-sub"}, holo);
    hs.textContent = activeGoals ? "aktif hedef" : "aktif hedef yok";
    if (atlas) objects.push(workstation(svg, atlas, {x: A.x + 1.6, y: A.y + 3.2, w: 4.6, d: 1.8}, ATLAS_ACCENT, {big: true}));
    plant(floorLayer, A.x + 9, A.y + .6);
    labels.push([iso(A.x + A.w / 2, A.y, 74), "Atlas · Genel Müdür", atlas ? stateLabel(employeeState(atlas)) : "", ATLAS_ACCENT]);

    // Toplantı salonu
    const M = LAYOUT.meeting;
    floorRect(floorLayer, M, "var(--room-floor)", "#9b7bff").classList.add("room-floor");
    walls(floorLayer, M, "#9b7bff");
    const meeting = el("g", {class: "meeting"});
    const [mx, my] = iso(M.x + 5, M.y + 4.4, 0);
    for (let i = 0; i < 8; i++) {
      const angle = (i / 8) * Math.PI * 2;
      const cx = mx + Math.cos(angle) * 62, cy = my + Math.sin(angle) * 31;
      el("rect", {x: cx - 7, y: cy - 16, width: 14, height: 16, rx: 5, class: "chair-back small"}, meeting);
    }
    el("ellipse", {cx: mx, cy: my - 2, rx: 54, ry: 26, class: "meeting-side"}, meeting);
    el("ellipse", {cx: mx, cy: my - 12, rx: 54, ry: 26, class: "meeting-top"}, meeting);
    const liveMeetings = hq.office ? hq.office.meetings : [];
    const runningGoal = hq.office ? null : hq.goals.find((goal) => goal.tasks.some((t) => ["queued", "running"].includes(t.status)));
    const seated = [...new Set(liveMeetings.flatMap((row) => row.participants))].map((id) => employees.find((row) => row.id === id)).filter(Boolean);
    if (liveMeetings.length || runningGoal) {
      el("polygon", {points: `${mx - 28},${my - 12} ${mx + 28},${my - 12} ${mx + 40},${my - 76} ${mx - 40},${my - 76}`, fill: "url(#g-beam)", class: "holo-beam"}, meeting);
      const mt = el("text", {x: mx, y: my - 80, class: "holo-sub strong"}, meeting);
      mt.textContent = liveMeetings.length ? "Toplantı · " + clip(liveMeetings[0].topic, 22) : "Gündem · #" + runningGoal.id;
    }
    // gerçek katılımcılar sandalyelerde oturur (masalarındaki kişi soluk görünür)
    seated.slice(0, 8).forEach((employee, i) => {
      const angle = (i / 8) * Math.PI * 2;
      const cx = mx + Math.cos(angle) * 62, cy = my + Math.sin(angle) * 31;
      const person = el("g", {class: "meeting-person", transform: `translate(${(cx - 14).toFixed(1)} ${(cy - 38).toFixed(1)}) scale(.44)`}, meeting);
      person.append(window.Avatars.portrait(employee.name));
    });
    if (seated.length > 8) {
      const more = el("text", {x: mx, y: my + 52, class: "holo-sub"}, meeting);
      more.textContent = `+${seated.length - 8} katılımcı`;
    }
    objects.push({g: meeting, depth: M.x + M.y + 4});
    const first = liveMeetings[0];
    const meetingSub = hq.office
      ? (first ? `${clip(first.topic, 24)} · ${first.status === "running" ? "tur " + first.round : "planlandı"}${liveMeetings.length > 1 ? " · +" + (liveMeetings.length - 1) : ""}` : "Toplantı yok")
      : (runningGoal ? "Hedef görüşülüyor" : "Gündem boş");
    labels.push([iso(M.x + M.w / 2, M.y, 74), "Toplantı Salonu", meetingSub, "#9b7bff"]);

    // Departman alanları
    departments.forEach((department, index) => {
      const Z = LAYOUT.zones[index % LAYOUT.zones.length];
      const accent = ACCENTS[index % ACCENTS.length];
      const zone = el("g", {class: "zone"}, floorLayer);
      zone.style.setProperty("--accent", accent);
      floorRect(zone, Z, "var(--zone-floor)", accent).classList.add("zone-floor");
      el("polygon", {points: pts([[Z.x, Z.y], [Z.x + Z.w, Z.y], [Z.x + Z.w, Z.y + .25], [Z.x, Z.y + .25]]), fill: accent, opacity: .55}, zone);
      box(zone, Z.x, Z.y, Z.w, .25, 9, {top: accent, left: "rgba(255,255,255,.06)", right: "rgba(255,255,255,.04)"}).setAttribute("opacity", ".55");
      box(zone, Z.x, Z.y, .25, Z.d, 9, {top: accent, left: "rgba(255,255,255,.06)", right: "rgba(255,255,255,.04)"}).setAttribute("opacity", ".55");
      const team = employees.filter((row) => row.department_id === department.id);
      const manager = team.find((row) => row.manager_id === atlas?.id) || team[0];
      const staff = team.filter((row) => row !== manager);
      const desks = [
        {x: Z.x + 1.2, y: Z.y + 2, w: 3.6, d: 1.5}, {x: Z.x + 6.1, y: Z.y + 2, w: 3.4, d: 1.4},
        {x: Z.x + 1.2, y: Z.y + 6, w: 3.4, d: 1.4}, {x: Z.x + 6.1, y: Z.y + 6, w: 3.4, d: 1.4},
      ];
      [manager, ...staff].filter(Boolean).slice(0, 4).forEach((employee, i) => {
        objects.push(workstation(svg, employee, desks[i], accent, {big: i === 0}));
      });
      // Fazla çalışan varsa düzen bozulmasın diye listelerde gösterilir.
      plant(floorLayer, Z.x + Z.w - .9, Z.y + .5);
      const open = deptAssignments(department.name).filter((row) => row.status === "assigned").length;
      const activeCount = team.filter((row) => row.active).length;
      zoneLabels.push([iso(Z.x + Z.w / 2, Z.y + Z.d + .88, 0), `${department.name} · ${activeCount}/${team.length} aktif${open ? " · " + open + " açık" : ""}`, accent]);
    });

    drawFlows(flowLayer);
    objects.sort((a, b) => a.depth - b.depth).forEach((object) => svg.append(object.g));
    const labelLayer = el("g", {class: "label-layer"}, svg);
    for (const [pos, title, sub, accent] of labels) label(labelLayer, pos, title, sub, accent);
    for (const [pos, title, accent] of zoneLabels) label(labelLayer, pos, title, null, accent, "zone-plate");
    fitView(svg);
    centerOffice();
  }

  // Dar ekranlarda ofisin ilk açılışta merkeze kaydırılması.
  function centerOffice() {
    const viewport = $("#hq-viewport");
    if (hq.centered || !viewport || viewport.scrollWidth <= viewport.clientWidth) return;
    viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) * .45;
    hq.centered = true;
  }

  function fitView(svg) {
    try {
      const box = svg.getBBox();
      if (box.width > 0) {
        const pad = 14;
        svg.setAttribute("viewBox", `${(box.x - pad).toFixed(0)} ${(box.y - pad).toFixed(0)} ${(box.width + pad * 2).toFixed(0)} ${(box.height + pad * 2).toFixed(0)}`);
        hq.fitted = true;
      }
    } catch { /* görünmezken ölçülemez, hesaplanan kutu kalır */ }
  }

  // Atlas odasından departman alanlarına koridor üzerinden görev akışı çizgileri.
  const ITEM_PRIORITY = ["running", "queued", "unstaffed", "blocked", "failed", "done"];
  function flowData() {
    const departments = hq.org.departments;
    const items = [...hq.wfDetails.values()].flatMap((goal) => goal.items.map((item) => ({...item, goalId: goal.id})));
    return departments.map((department, index) => {
      const assignments = deptAssignments(department.name);
      const steps = planSteps(department.name);
      const mine = items.filter((item) => item.department === department.name && item.status !== "cancelled");
      const itemStatus = ITEM_PRIORITY.find((status) => mine.some((item) => item.status === status)) || null;
      // Gerçek iş öğeleri varsa onlar belirler; yoksa eski departman görevleri ve plan adımları.
      const status = itemStatus
        || (assignments.some((row) => row.status === "assigned" && row.execution_task_id) ? "running"
        : assignments.some((row) => row.status === "assigned") ? "assigned"
        : assignments.some((row) => row.status === "failed") ? "failed"
        : assignments.some((row) => row.status === "completed") ? "completed"
        : steps.length ? "planned" : null);
      return {department, index, assignments, steps, items: mine, status};
    });
  }

  function drawFlows(layer) {
    const A = LAYOUT.atlas;
    const origin = [A.x + A.w / 2, A.y + A.d];
    for (const flow of flowData()) {
      if (!flow.status) continue;
      const Z = LAYOUT.zones[flow.index % LAYOUT.zones.length];
      const corridorY = 10.1;
      let route;
      if (Z.y < 20) {
        route = [origin, [origin[0], corridorY], [Z.x + Z.w / 2, corridorY], [Z.x + Z.w / 2, Z.y + .6]];
      } else {
        // Alt sıra: yatay koridordaki etiketlerden kaçınmak için dikey koridordan in.
        const column = (flow.index % 3);
        const vx = column === 0 ? 12.375 : Z.x - .875;
        const entry = column === 0 ? Z.x + Z.w - .6 : Z.x + .6;
        route = [origin, [origin[0], corridorY], [vx, corridorY], [vx, Z.y + Z.d / 2], [entry, Z.y + Z.d / 2]];
      }
      const d = "M" + route.map(([x, y]) => iso(x, y, 1).map((v) => v.toFixed(1)).join(" ")).join(" L");
      const accent = ACCENTS[flow.index % ACCENTS.length];
      const g = el("g", {class: "flow flow-" + flow.status}, layer);
      g.style.setProperty("--accent", accent);
      el("path", {d, class: "flow-glow"}, g);
      el("path", {d, class: "flow-line"}, g);
      if (["running", "assigned", "planned", "queued"].includes(flow.status)) {
        const packet = el("circle", {r: 3.4, class: "flow-packet"}, g);
        const motion = el("animateMotion", {dur: flow.status === "running" ? "2.4s" : "4.8s", repeatCount: "indefinite", path: d}, packet);
        motion.setAttribute("rotate", "auto");
      }
    }
  }

  // ---------------------------------------------------------------- paneller
  // Patron onayı bekleyenler: kategorili Onaylar toplamı; alınamazsa hedefler + toplantı kararları + araç çağrıları.
  function pendingApprovals() {
    if (hq.approvals) {
      const rows = (hq.approvals.categories || []).filter((row) => row.pending > 0);
      const detail = rows.length
        ? rows.slice(0, 3).map((row) => `${row.pending} ${row.short_label.toLocaleLowerCase("tr-TR")}`).join(" · ") +
          (rows.length > 3 ? ` +${rows.length - 3} kategori` : "")
        : "Bekleyen onay yok";
      return {total: hq.approvals.total, detail};
    }
    const goals = hq.wfGoals.filter((goal) => goal.status === "awaiting_approval").length;
    const decisions = hq.pendingDecisions;
    const tools = hq.toolCalls ? hq.toolCalls.length : 0;
    return {total: goals + decisions + tools, detail: `${goals} hedef · ${decisions} karar${hq.toolCalls ? " · " + tools + " araç" : ""}`};
  }

  function renderKpis() {
    const employees = hq.org.employees;
    const states = employees.map(employeeState);
    const tasks = allTasks();
    const company = hq.tokens?.company;
    const items = [
      ["Aktif ekip", `${employees.filter((row) => row.active).length}/${employees.length}`, "etkin çalışan profili"],
      ["Görevde", String(states.filter((s) => ["work", "assigned", "plan", "review"].concat(hq.office ? ["queue"] : []).includes(s)).length), hq.office ? `${states.filter((s) => s === "work").length} çalışıyor` : "gerçek görev durumu"],
      ["Kuyruk", String(tasks.filter((t) => t.status === "queued").length), `${tasks.filter((t) => t.status === "running").length} çalışıyor`],
      ["Tamamlanan", String(tasks.filter((t) => t.status === "done").length), `${hq.goals.length} hedeften`],
      ["Onay bekleyen", String(pendingApprovals().total), pendingApprovals().detail, "#onaylar"],
      ["Bugünkü token", company ? `${number.format(company.reported_tokens)}` : "—", company ? `limit ${number.format(company.limit_tokens)}` : "bilgi yok"],
      ["Kullanılabilir bütçe", hq.finance ? money.format(hq.finance.available_kurus / 100) : "—", hq.finance ? "limit " + money.format(hq.finance.limit_kurus / 100) : ""],
    ];
    $("#hq-kpis").replaceChildren(...items.map(([title, value, sub, href]) => {
      const card = href ? h("a", "kpi kpi-link") : h("div", "kpi");
      if (href) card.href = href;
      card.append(h("span", "kpi-label", title), h("strong", "kpi-value", value), h("small", "kpi-sub", sub));
      return card;
    }));
    const badge = $("#rail-approvals");
    if (badge) {
      const total = pendingApprovals().total;
      badge.hidden = total === 0;
      badge.textContent = total > 99 ? "99+" : String(total);
    }
    const pill = $("#hq-ops-pill");
    pill.dataset.tone = hq.ops?.stopped ? "red" : "green";
    pill.querySelector("span").textContent = hq.ops ? (hq.ops.stopped ? "Operasyon durduruldu" : "Operasyon etkin") : "Durum bilinmiyor";
  }

  function renderLegend() {
    const used = hq.office ? ["work", "queue", "assigned", "idle", "off", "halt", "meeting"] : ["plan", "work", "assigned", "queue", "idle", "off", "halt"];
    $("#hq-legend").replaceChildren(...used.map((key) => {
      const item = h("span", "legend-item");
      item.dataset.tone = STATE[key].tone;
      item.append(h("i"), document.createTextNode(stateLabel(key)));
      return item;
    }));
  }

  function feedItems() {
    const items = [];
    if (hq.ops?.stopped) items.push({tone: "red", title: "Acil durdurma etkin", body: "Yeni iş alımı durduruldu.", tag: "Operasyon"});
    for (const goal of hq.goals.slice(0, 12)) {
      for (const assignment of [...(hq.assignments.get(goal.id) || [])].reverse()) {
        items.push({tone: assignment.status === "failed" ? "red" : assignment.status === "completed" ? "green" : "violet",
          title: `${assignment.department} · ${ASSIGN_STATUS[assignment.status] || assignment.status}`, body: assignment.instruction, tag: "#" + goal.id});
      }
      for (const usage of hq.usage.get(goal.id) || []) {
        items.push({tone: usage.status === "ok" ? "cyan" : "amber", title: `${providerLabel(usage)} · ${usage.model}`,
          body: usage.status === "ok" ? `Gerçek yanıt · ${usage.total_tokens ?? "?"} token` : `Durum: ${usage.status}`, tag: "#" + goal.id});
      }
      const messages = hq.wfMessages.get(goal.id) || [];
      for (const message of [...messages].reverse().slice(0, 10)) {
        const text = message.body.length > 140 ? message.body.slice(0, 139) + "…" : message.body;
        items.push({tone: message.kind === "escalation" ? "amber" : message.kind === "result" || message.kind === "report" ? "green" : "violet",
          title: `${message.sender} → ${message.recipient}`, body: text, tag: "#" + goal.id});
      }
      for (const task of [...goal.tasks].reverse()) {
        if (messages.length && ["atlas_orchestrate", "agent_work", "atlas_synthesize"].includes(task.kind)) continue;
        const plan = task.kind === "mock_plan" ? parsePlan(task.result) : null;
        const actor = workerName(task) || TASK_ACTOR[task.kind] || "Atlas";
        let body = goal.instruction;
        if (plan) body = (TASK_KIND[task.kind] || task.kind) + ` · ${plan.source} · ${plan.steps.map((step) => step.department).join(" → ")}`;
        items.push({tone: task.status === "done" ? "green" : task.status === "running" ? "cyan" : task.status === "queued" ? "amber" : task.status === "failed" ? "red" : "muted",
          title: `${actor} · ${TASK_KIND[task.kind] || task.kind} ${TASK_STATUS[task.status] || task.status}`, body, tag: "#" + goal.id});
      }
      items.push({tone: "gold", title: "Patron yeni hedef verdi", body: goal.instruction, tag: "#" + goal.id});
    }
    for (const lead of hq.leads.slice(0, 6)) items.push({tone: "pink", title: `CRM · ${LEAD_STATUS[lead.status] || lead.status}`, body: lead.business_name, tag: "Satış"});
    return items.slice(0, 28);
  }

  function renderFeed() {
    const items = feedItems();
    const list = $("#hq-feed");
    if (!items.length) {
      list.replaceChildren(h("li", "empty", "Henüz kayıtlı faaliyet yok. Komuta merkezinden Atlas’a ilk hedefi verin."));
      return;
    }
    list.replaceChildren(...items.map((item) => {
      const row = h("li", "feed-item");
      row.dataset.tone = item.tone;
      const text = h("div");
      text.append(h("strong", "", item.title), h("span", "", item.body));
      row.append(h("i", "feed-dot"), text, h("em", "", item.tag));
      return row;
    }));
  }

  function renderFlows() {
    const labels = {running: "Yürütülüyor", assigned: "Atandı", failed: "Başarısız", completed: "Tamamlandı", planned: "Atlas planında",
      queued: "Sırada", blocked: "Bağımlılık bekliyor", unstaffed: "Personel bekliyor", done: "Tamamlandı"};
    const flows = flowData().filter((flow) => flow.status);
    if (!flows.length) {
      $("#hq-flows").replaceChildren(h("li", "empty", "Atlas henüz bir departmana görev yönlendirmedi."));
      return;
    }
    $("#hq-flows").replaceChildren(...flows.map((flow) => {
      const row = h("li", "flow-row");
      row.style.setProperty("--accent", ACCENTS[flow.index % ACCENTS.length]);
      const path = h("div", "flow-path");
      path.append(h("span", "node", "Atlas"), h("span", "wire"), h("span", "node", flow.department.name));
      const meta = h("small", "", flow.items.length
        ? `${labels[flow.status]} · ${flow.items.length} iş · ${flow.items.filter((item) => item.status === "done").length} bitti`
        : `${labels[flow.status]} · ${flow.assignments.length} görev · ${flow.steps.length} plan adımı`);
      row.append(path, meta);
      row.onclick = () => openDepartment(flow.department.id);
      return row;
    }));
  }

  function renderDepartments() {
    const employees = hq.org.employees;
    $("#hq-departments").replaceChildren(...hq.org.departments.map((department, index) => {
      const accent = ACCENTS[index % ACCENTS.length];
      const team = employees.filter((row) => row.department_id === department.id);
      const card = h("button", "dept-card glass");
      card.type = "button";
      card.style.setProperty("--accent", accent);
      const faces = h("div", "faces");
      team.forEach((row) => {
        const badge = window.Avatars.badge(row.name, 34);
        badge.classList.add("state-" + employeeState(row));
        faces.append(badge);
      });
      const assignments = deptAssignments(department.name);
      const tokens = hq.tokens?.departments.find((row) => row.id === department.id);
      card.append(h("span", "dept-name", department.name), faces,
        h("small", "", `${team.filter((row) => row.active).length}/${team.length} aktif · ${assignments.filter((r) => r.status === "assigned").length} açık · ${assignments.filter((r) => r.status === "completed").length} tamamlanan`),
        h("small", "dim", tokens ? `Token ${number.format(tokens.reported_tokens)} / ${number.format(tokens.limit_tokens)}` : "Token bilgisi yok"));
      card.onclick = () => openDepartment(department.id);
      return card;
    }));
  }

  function ring(value, max, accent, title, caption) {
    const pct = max > 0 ? Math.min(1, value / max) : 0;
    const card = h("div", "ring-card glass");
    card.style.setProperty("--accent", accent);
    const svg = el("svg", {viewBox: "0 0 120 120", class: "ring", "aria-hidden": "true"});
    el("circle", {cx: 60, cy: 60, r: 50, class: "ring-track"}, svg);
    const arc = el("circle", {cx: 60, cy: 60, r: 50, class: "ring-arc", "stroke-dasharray": `${(pct * 314.16).toFixed(1)} 314.16`, transform: "rotate(-90 60 60)"}, svg);
    arc.style.setProperty("stroke", accent);
    const t = el("text", {x: 60, y: 66, class: "ring-num"}, svg);
    t.textContent = max > 0 ? Math.round(pct * 100) + "%" : "—";
    card.append(svg, h("strong", "", title), h("small", "", caption));
    return card;
  }

  function renderFinance() {
    const root = $("#hq-finance-visual");
    if (!root) return;
    const f = hq.finance, t = hq.tokens;
    const cards = [];
    if (f) {
      cards.push(ring(f.spent_kurus + f.reserved_kurus, f.limit_kurus, "#3ee6ff", "Bütçe kullanımı", `${money.format((f.spent_kurus + f.reserved_kurus) / 100)} / ${money.format(f.limit_kurus / 100)}`));
      const stat = (title, value, accent, sub) => {
        const card = h("div", "stat-card glass");
        card.style.setProperty("--accent", accent);
        card.append(h("span", "kpi-label", title), h("strong", "", value), h("small", "", sub));
        return card;
      };
      cards.push(stat("Net nakit", money.format(f.net_cash_kurus / 100), "#5cf2a5", `Tahsilat ${money.format(f.received_kurus / 100)} · Gider ${money.format(f.spent_kurus / 100)}`));
      cards.push(stat("Teklif potansiyeli", money.format(f.potential_kurus / 100), "#ffb547", "Onay bekleyen ve onaylı teklifler"));
    }
    if (t) {
      const used = t.company.reported_tokens + t.company.reserved_tokens;
      cards.push(ring(used, t.company.limit_tokens, "#9b7bff", "Şirket token kullanımı (UTC gün)", `${number.format(t.company.reported_tokens)} raporlanan · ${number.format(t.company.reserved_tokens)} ayrılmış · limit ${number.format(t.company.limit_tokens)}`));
      const bars = h("div", "bars-card glass");
      bars.append(h("strong", "", "Departman token bütçeleri"));
      t.departments.forEach((row, index) => {
        const pct = row.limit_tokens ? Math.min(100, ((row.reported_tokens + row.reserved_tokens) / row.limit_tokens) * 100) : 0;
        const bar = h("div", "bar-row");
        bar.style.setProperty("--accent", ACCENTS[index % ACCENTS.length]);
        const track = h("div", "bar-track");
        const fill = h("i");
        fill.style.setProperty("width", pct.toFixed(1) + "%");
        track.append(fill);
        bar.append(h("span", "", row.name), track, h("small", "", `${number.format(row.reported_tokens + row.reserved_tokens)} / ${number.format(row.limit_tokens)}`));
        bars.append(bar);
      });
      cards.push(bars);
    }
    root.replaceChildren(...cards);

    const usage = [...hq.usage.entries()].flatMap(([goalId, rows]) => rows.map((row) => ({...row, goalId})));
    const apiRoot = $("#hq-api");
    if (!usage.length) {
      apiRoot.replaceChildren(h("p", "muted", "Son hedeflerde kayıtlı uzak sağlayıcı çağrısı yok. Planlar yerel planlayıcıyla (MOCK/Ollama) üretildi."));
      return;
    }
    const table = h("table", "data-table");
    const head = h("tr");
    for (const title of ["Hedef", "Model", "Durum", "Girdi", "Çıktı", "Toplam"]) head.append(h("th", "", title));
    table.append(head);
    for (const row of usage) {
      const tr = h("tr");
      for (const value of ["#" + row.goalId, `${providerLabel(row)} · ${row.model}`, row.status === "ok" ? "Gerçek yanıt" : row.status, row.prompt_tokens ?? "?", row.completion_tokens ?? "?", row.total_tokens ?? "bilinmiyor"]) tr.append(h("td", "", String(value)));
      table.append(tr);
    }
    const wrap = h("div", "table-wrap");
    wrap.append(table);
    apiRoot.replaceChildren(wrap);
  }

  function render() {
    if (!hq.org) return;
    drawOffice();
    renderKpis();
    renderLegend();
    renderFeed();
    renderFlows();
    renderDepartments();
    renderFinance();
    $("#hq-note").textContent = hq.office
      ? "Durumlar /api/workforce/office anlık görüntüsünden gelir: kişinin kendi iş öğesi, toplantı katılımı ve acil durdurma. İlerleme gerçek iş sayısıdır, yüzde değildir."
      : "Kişi düzeyi veri alınamadı; durumlar departman görevlerinden türetildi (yedek mod). Görev ataması bu modda departman düzeyindedir.";
    document.dispatchEvent(new CustomEvent("hq:rendered"));
    const open = $("#hq-drawer").dataset.open;
    if (open && !$("#hq-drawer").hidden) {
      const [kind, id] = open.split(":");
      if (kind === "employee") openEmployee(Number(id), hq.drawerTab, true);
      if (kind === "department") openDepartment(Number(id), true);
    }
  }

  // ---------------------------------------------------------------- çekmece (profil)
  let lastFocus = null;
  function showDrawer(content, key) {
    const drawer = $("#hq-drawer");
    if (drawer.hidden) lastFocus = document.activeElement;
    drawer.dataset.open = key;
    $("#hq-drawer-body").replaceChildren(...content);
    drawer.hidden = false;
    $("#hq-scrim").hidden = false;
    requestAnimationFrame(() => drawer.classList.add("open"));
  }
  // Çekmece açıkken Tab odağı çekmece içinde döner (aria-modal sözleşmesi).
  function trapFocus(event) {
    const drawer = $("#hq-drawer");
    const nodes = [...drawer.querySelectorAll("button, input, select, textarea, summary, a[href]")]
      .filter((node) => !node.disabled && !node.closest("[hidden]") && node.offsetParent !== null);
    if (!nodes.length) return;
    const first = nodes[0], last = nodes[nodes.length - 1];
    if (!drawer.contains(document.activeElement)) { event.preventDefault(); first.focus(); }
    else if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  }
  function closeDrawer() {
    const drawer = $("#hq-drawer");
    if (!drawer || drawer.hidden) return;
    drawer.classList.remove("open");
    drawer.hidden = true;
    $("#hq-scrim").hidden = true;
    delete drawer.dataset.open;
    lastFocus?.focus?.();
  }

  function statePill(state) {
    const pill = h("span", "pill", stateLabel(state));
    pill.dataset.tone = STATE[state].tone;
    pill.prepend(h("i"));
    return pill;
  }

  function performance(rows, extra = []) {
    const counts = {assigned: 0, completed: 0, failed: 0, cancelled: 0};
    for (const row of rows) counts[row.status] = (counts[row.status] || 0) + 1;
    const finished = counts.completed + counts.failed;
    const grid = h("div", "perf-grid");
    const metric = (title, value, tone) => {
      const card = h("div", "perf");
      card.dataset.tone = tone;
      card.append(h("strong", "", String(value)), h("span", "", title));
      return card;
    };
    grid.append(metric("Açık görev", counts.assigned, "violet"), metric("Tamamlanan", counts.completed, "green"),
      metric("Başarısız", counts.failed, "red"), metric("Başarı oranı", finished ? Math.round((counts.completed / finished) * 100) + "%" : "—", "cyan"),
      ...extra.map(([title, value, tone]) => metric(title, value, tone)));
    return grid;
  }

  function tabs(defaultTab, sections) {
    const wrap = h("div", "tabs");
    const bar = h("div", "tab-bar");
    bar.setAttribute("role", "tablist");
    const panels = h("div", "tab-panels");
    for (const [key, title, build] of sections) {
      const button = h("button", "tab", title);
      button.type = "button";
      button.setAttribute("role", "tab");
      button.dataset.tab = key;
      const panel = h("div", "tab-panel");
      panel.setAttribute("role", "tabpanel");
      panel.dataset.tab = key;
      panel.append(...build());
      button.onclick = () => {
        hq.drawerTab = key;
        bar.querySelectorAll(".tab").forEach((b) => b.setAttribute("aria-selected", String(b === button)));
        panels.querySelectorAll(".tab-panel").forEach((p) => { p.hidden = p.dataset.tab !== key; });
      };
      bar.append(button);
      panels.append(panel);
    }
    wrap.append(bar, panels);
    const initial = sections.some(([key]) => key === defaultTab) ? defaultTab : sections[0][0];
    bar.querySelectorAll(".tab").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === initial)));
    panels.querySelectorAll(".tab-panel").forEach((p) => { p.hidden = p.dataset.tab !== initial; });
    return wrap;
  }

  const listOf = (rows, empty) => {
    if (!rows.length) return h("p", "muted", empty);
    const list = h("ul", "detail-list");
    list.append(...rows);
    return list;
  };
  function detailRow(title, body, tone, tag) {
    const row = h("li");
    if (tone) row.dataset.tone = tone;
    row.append(h("strong", "", title));
    if (body) row.append(h("span", "", body));
    if (tag) row.append(h("em", "", tag));
    return row;
  }

  function openEmployee(id, tab = "profil", silent = false) {
    if (window.WF?.openEmployee) return window.WF.openEmployee(id, tab, silent);
    return openEmployeeLegacy(id, tab, silent);
  }

  function openEmployeeLegacy(id, tab = "profil", silent = false) {
    const employee = hq.org?.employees.find((row) => row.id === id);
    if (!employee) return;
    if (!silent) hq.drawerTab = tab;
    const state = employeeState(employee);
    const department = departmentOf(employee);
    const index = department ? hq.org.departments.indexOf(department) : -1;
    const accent = index >= 0 ? ACCENTS[index % ACCENTS.length] : ATLAS_ACCENT;
    const manager = hq.org.employees.find((row) => row.id === employee.manager_id);
    const reports = hq.org.employees.filter((row) => row.manager_id === employee.id);
    const head = h("header", "profile-head");
    head.style.setProperty("--accent", accent);
    const avatar = window.Avatars.badge(employee.name, 96);
    avatar.classList.add("state-" + state);
    const id_ = h("div");
    const title = h("h2", "", employee.name);
    title.id = "hq-drawer-title";
    id_.append(h("p", "eyebrow", `${employee.number} · ${department ? department.name : "Genel Müdürlük"}`), title, h("p", "role", employee.role), statePill(state));
    head.append(avatar, id_);

    const atlas = isAtlas(employee);
    const assignments = department ? deptAssignments(department.name) : hq.goals.flatMap((goal) => (hq.assignments.get(goal.id) || []).map((row) => ({...row, goal})));
    const steps = atlas ? planSteps() : planSteps(department?.name);
    const tokens = department ? hq.tokens?.departments.find((row) => row.id === department.id) : hq.tokens?.company;

    const profile = () => {
      const facts = h("dl", "facts");
      const fact = (k, v) => facts.append(h("dt", "", k), h("dd", "", v));
      fact("Sicil", employee.number);
      fact("Birim", department ? department.name : "Genel Müdürlük");
      fact("Bağlı olduğu", manager ? `${manager.name} · ${manager.role}` : "Patron");
      fact("Durum", employee.active ? "Etkin profil" : "Pasif profil");
      fact("Yetkiler", employee.permissions.length ? employee.permissions.join(", ") : "Tanımlı yetki yok");
      const out = [facts];
      if (reports.length) {
        out.push(h("h3", "", atlas ? "Departman müdürleri" : "Ekip"));
        const team = h("div", "team");
        for (const row of reports) {
          const chip = h("button", "chip");
          chip.type = "button";
          chip.append(window.Avatars.badge(row.name, 28), document.createTextNode(row.name));
          chip.onclick = () => openEmployee(row.id);
          team.append(chip);
        }
        out.push(team);
      }
      out.push(h("p", "source", "Durum kaynağı: /api/organization, /api/goals ve departman görevleri. Görev ataması backend’de departman düzeyinde tutulduğu için ekip üyeleri departman görevini paylaşır."));
      return out;
    };
    const taskTab = () => {
      if (atlas) {
        return [listOf(hq.goals.slice(0, 15).map((goal) => detailRow("#" + goal.id + " · " + goal.instruction,
          goal.tasks.map((t) => `${TASK_KIND[t.kind] || t.kind}: ${TASK_STATUS[t.status] || t.status}`).join(" → "),
          goal.tasks.some((t) => t.status === "running") ? "cyan" : goal.tasks.some((t) => t.status === "queued") ? "amber" : "green")), "Atlas’a henüz hedef verilmedi.")];
      }
      const rows = assignments.map((row) => detailRow(row.instruction, `${ASSIGN_STATUS[row.status] || row.status} · hedef #${row.goal.id}`,
        row.status === "completed" ? "green" : row.status === "failed" ? "red" : "violet"));
      const planned = steps.map((step) => detailRow(step.action, `Atlas planı · ${step.source} · hedef #${step.goal.id}`, "muted"));
      return [h("h3", "", "Departman görevleri"), listOf(rows, "Bu departmana atanmış görev yok."),
        h("h3", "", "Atlas planındaki adımlar"), listOf(planned.slice(0, 10), "Son planlarda bu departmana adım düşmedi.")];
    };
    const reportsTab = () => {
      if (atlas) {
        const rows = [];
        for (const goal of hq.goals.slice(0, 10)) for (const t of goal.tasks) {
          if (!t.result) continue;
          const plan = t.kind === "mock_plan" ? parsePlan(t.result) : null;
          rows.push(detailRow(`#${goal.id} · ${TASK_KIND[t.kind] || t.kind}`, plan ? plan.steps.map((s) => `${s.department}: ${s.action}`).join(" · ") : t.result, isRemotePlan(plan?.source) ? "cyan" : "muted", plan?.source));
        }
        return [listOf(rows, "Henüz rapor üretilmedi.")];
      }
      const outputs = assignments.filter((row) => row.output).map((row) => detailRow(row.instruction, row.output, row.status === "failed" ? "red" : "green", "#" + row.goal.id));
      return [listOf(outputs, "Bu departman için kaydedilmiş çıktı veya rapor yok.")];
    };
    const perfTab = () => {
      const extra = [];
      if (tokens) extra.push(["Bugünkü token", `${number.format(tokens.reported_tokens)} / ${number.format(tokens.limit_tokens)}`, "amber"]);
      if (atlas) {
        const plans = allTasks().filter((t) => t.kind === "mock_plan");
        extra.push(["Planlanan hedef", plans.filter((t) => t.status === "done").length, "cyan"]);
        const sources = plans.map((t) => parsePlan(t.result)?.source).filter(Boolean);
        extra.push(["Uzak model planı", sources.filter(isRemotePlan).length, "violet"], ["Yerel plan", sources.filter((s) => !isRemotePlan(s)).length, "muted"]);
      }
      return [performance(assignments, extra), h("p", "source", "Performans değerleri kayıtlı görev sonuçlarından hesaplanır; boş değerler henüz veri olmadığını gösterir.")];
    };
    showDrawer([head, tabs(hq.drawerTab || tab, [["profil", "Profil", profile], ["gorevler", "Görevler", taskTab], ["raporlar", "Raporlar", reportsTab], ["performans", "Performans", perfTab]])], "employee:" + id);
    if (!silent) $("#hq-drawer-close").focus();
  }

  function openDepartment(id, silent = false) {
    const department = hq.org?.departments.find((row) => row.id === id);
    if (!department) return;
    const index = hq.org.departments.indexOf(department);
    const accent = ACCENTS[index % ACCENTS.length];
    const team = hq.org.employees.filter((row) => row.department_id === id);
    const head = h("header", "profile-head");
    head.style.setProperty("--accent", accent);
    const mark = h("div", "dept-mark");
    mark.textContent = department.name.slice(0, 2).toLocaleUpperCase("tr-TR");
    const info = h("div");
    const title = h("h2", "", department.name);
    title.id = "hq-drawer-title";
    info.append(h("p", "eyebrow", "Departman"), title, h("p", "role", `${team.filter((r) => r.active).length}/${team.length} etkin çalışan`));
    head.append(mark, info);
    const members = h("div", "member-list");
    for (const row of team) {
      const item = h("button", "member");
      item.type = "button";
      const state = employeeState(row);
      const badge = window.Avatars.badge(row.name, 44);
      badge.classList.add("state-" + state);
      const text = h("div");
      text.append(h("strong", "", row.name), h("small", "", row.role));
      item.append(badge, text, statePill(state));
      item.onclick = () => openEmployee(row.id);
      members.append(item);
    }
    const assignments = deptAssignments(department.name);
    showDrawer([head, h("h3", "", "Ekip"), members, h("h3", "", "Performans"), performance(assignments),
      h("h3", "", "Görevler"), listOf(assignments.map((row) => detailRow(row.instruction, ASSIGN_STATUS[row.status] || row.status, row.status === "completed" ? "green" : row.status === "failed" ? "red" : "violet", "#" + row.goal.id)), "Atanmış görev yok.")], "department:" + id);
    if (!silent) $("#hq-drawer-close").focus();
  }

  // ---------------------------------------------------------------- gezinme, yakınlaştırma
  const VIEWS = ["merkez", "komuta", "onaylar", "toplanti", "finans", "gelir", "satis", "sosyal", "kesif", "firsat", "studyo", "ekip"];
  function route() {
    const view = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "merkez";
    document.querySelectorAll(".view").forEach((section) => { section.hidden = section.dataset.view !== view; });
    document.querySelectorAll(".rail [data-view-link]").forEach((button) => {
      if (button.dataset.viewLink === view) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    document.body.dataset.view = view;
    if (view === "merkez" && hq.org && hq.loaded && !hq.fitted) requestAnimationFrame(() => fitView($("#hq-office")));
  }
  function setZoom(value) {
    hq.zoom = Math.max(1, Math.min(2.6, value));
    $("#hq-office").style.setProperty("--zoom", String(hq.zoom));
    $("#hq-viewport").classList.toggle("zoomed", hq.zoom > 1);
  }
  function setSync(text, tone) {
    const node = $("#hq-sync");
    if (!node) return;
    node.dataset.tone = tone === "ok" ? "cyan" : tone === "warn" ? "amber" : "muted";
    node.querySelector("span").textContent = text;
  }

  function init() {
    document.querySelectorAll("[data-view-link]").forEach((button) => button.addEventListener("click", (event) => {
      event.preventDefault();
      location.hash = button.dataset.viewLink;
    }));
    addEventListener("hashchange", () => { route(); closeDrawer(); window.scrollTo({top: 0}); });
    route();
    $("#hq-drawer-close").onclick = closeDrawer;
    $("#hq-scrim").onclick = closeDrawer;
    document.addEventListener("keydown", (event) => {
      if (document.querySelector("dialog[open]")) return; // onay penceresi kendi Escape/odak yönetimini yapar
      if (event.key === "Escape") closeDrawer();
      if (event.key === "Tab" && !$("#hq-drawer").hidden) trapFocus(event);
    });
    $("#hq-zoom-in").onclick = () => setZoom(hq.zoom + .4);
    $("#hq-zoom-out").onclick = () => setZoom(hq.zoom - .4);
    $("#hq-zoom-reset").onclick = () => setZoom(1);
    // Fareyle sürükleyerek gezinme (dokunmatikte yerel kaydırma kullanılır).
    const viewport = $("#hq-viewport");
    let drag = null;
    viewport.addEventListener("pointerdown", (event) => {
      if (event.pointerType !== "mouse" || hq.zoom === 1 || event.target.closest(".ws")) return;
      drag = {x: event.clientX, y: event.clientY, left: viewport.scrollLeft, top: viewport.scrollTop};
      viewport.setPointerCapture(event.pointerId);
    });
    viewport.addEventListener("pointermove", (event) => {
      if (!drag) return;
      viewport.scrollLeft = drag.left - (event.clientX - drag.x);
      viewport.scrollTop = drag.top - (event.clientY - drag.y);
    });
    viewport.addEventListener("pointerup", () => { drag = null; });
    const clock = $("#hq-clock");
    const tick = () => { clock.textContent = new Date().toLocaleString("tr-TR", {weekday: "short", hour: "2-digit", minute: "2-digit"}); };
    tick();
    setInterval(tick, 30000);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && hq.org) refresh(); });
  }

  document.addEventListener("hq:organization", (event) => start(event.detail));
  document.addEventListener("hq:logout", stop);
  document.addEventListener("hq:changed", () => refresh());
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  const accentOf = (employee) => {
    const department = departmentOf(employee);
    const index = department ? hq.org.departments.indexOf(department) : -1;
    return index >= 0 ? ACCENTS[index % ACCENTS.length] : ATLAS_ACCENT;
  };
  window.HQ = {
    refresh, state: hq, h, STATE, stateLabel, statePill, employeeState, inMeeting, officeEntry, departmentOf, isAtlas, accentOf,
    showDrawer, closeDrawer, tabs, openEmployee, openEmployeeLegacy, openDepartment, number,
  };
})();
