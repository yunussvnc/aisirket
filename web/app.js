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
  await loadGoals();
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
displayErrors(loadOrganization);
