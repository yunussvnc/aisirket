const login = document.querySelector("#login");
const logout = document.querySelector("#logout");
const organization = document.querySelector("#organization");
const status = document.querySelector("#status");

function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function person(employee) {
  const item = element("li", "");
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
    login.hidden = false;
    logout.hidden = true;
    organization.hidden = true;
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
  await Promise.all([loadGoals(), loadBusinesses(), loadCrm()]);
  login.hidden = true;
  logout.hidden = false;
  organization.hidden = false;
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

logout.addEventListener("click", async () => {
  try {
    const response = await fetch("/api/session", {method: "DELETE"});
    if (!response.ok) throw new Error("Çıkış yapılamadı.");
    await loadOrganization();
  } catch (error) {
    status.textContent = error.message;
  }
});

async function loadGoals() {
  const response = await fetch("/api/goals");
  if (!response.ok) throw new Error("Görevler alınamadı.");
  const goals = await response.json();
  const rows = goals.map((goal) => {
    const row = element("li", "");
    row.append(element("strong", goal.instruction));
    for (const task of goal.tasks) {
      row.append(element("span", `${task.kind} · ${task.status}${task.result ? " · " + task.result : ""}`));
    }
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
}

async function displayErrors(action) {
  status.textContent = "";
  try { await action(); } catch (error) { status.textContent = error.message; }
}

document.querySelector("#submit-goal").onclick = () => displayErrors(async () => {
  const input = document.querySelector("#instruction");
  if (!input.value.trim()) throw new Error("Bir hedef girin.");
  const response = await fetch("/api/goals", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({instruction: input.value.trim()}),
  });
  if (!response.ok) throw new Error("Görev oluşturulamadı.");
  input.value = "";
  await loadGoals();
});
document.querySelector("#refresh").onclick = () => displayErrors(loadGoals);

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
    const select = element("select", "");
    select.setAttribute("aria-label", "Demo şablonu");
    for (const [value, label] of [["restaurant", "Restoran"], ["barber", "Berber"], ["beauty", "Güzellik merkezi"]]) {
      const option = element("option", label);
      option.value = value;
      select.append(option);
    }
    const preview = element("a", "Demo önizle");
    preview.target = "_blank";
    preview.rel = "noopener";
    const download = element("a", "ZIP indir");
    const updateDemo = () => {
      const base = `/api/businesses/${business.id}/demo`;
      preview.href = `${base}?template=${select.value}`;
      download.href = `${base}.zip?template=${select.value}`;
    };
    select.onchange = updateDemo;
    updateDemo();
    demoControls.append(select, document.createTextNode(" "), preview, document.createTextNode(" "), download);
    row.append(demoControls);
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
    qualified: "Nitelikli", opted_out: "İletişim kapalı",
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
      column.append(card);
    }
    return column;
  }));
  document.querySelector("#crm").replaceChildren(...board);
}

displayErrors(loadOrganization);
