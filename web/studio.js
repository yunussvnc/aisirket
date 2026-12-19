// Animasyon Stüdyosu paneli: proje oluşturma, üretim kuyruğu, patron onayı ve video önizleme.
const STUDIO_STATUS = {
  draft: "Taslak", queued: "Kuyrukta", voicing: "Seslendiriliyor", rendering: "Render ediliyor",
  review: "Patron incelemesi bekliyor", approved: "Yükleme onaylandı", uploading: "YouTube'a yükleniyor",
  uploaded: "YouTube'da (gizli)", failed: "Hata", rejected: "Reddedildi",
};

function studioField(text, control) {
  const label = element("label", text);
  label.append(control);
  return label;
}

function studioForm(channels, reload) {
  const form = element("form", "");
  const channel = document.createElement("select");
  channel.name = "channel";
  for (const row of channels) {
    const option = element("option", row.name);
    option.value = row.slug;
    channel.append(option);
  }
  const title = document.createElement("input");
  title.name = "title"; title.required = true; title.maxLength = 100;
  const description = document.createElement("textarea");
  description.name = "description"; description.rows = 2; description.maxLength = 5000;
  const script = document.createElement("textarea");
  script.name = "script"; script.required = true; script.rows = 8;
  script.placeholder = "Her paragraf bir satır; bölüm kartları '# ' ile başlar.";
  const story = document.createElement("textarea");
  story.name = "story"; story.rows = 6; story.placeholder = "story.json (isteğe bağlı, sonradan da eklenebilir)";
  const submit = element("button", "Projeyi oluştur");
  form.append(studioField("Kanal", channel), studioField("Başlık", title), studioField("YouTube açıklaması", description),
    studioField("Seslendirilecek senaryo", script), studioField("Storyboard (story.json)", story), submit);
  form.onsubmit = (event) => {
    event.preventDefault();
    submit.disabled = true;
    displayErrors(async () => {
      try {
        const storyText = story.value.trim();
        let parsed = null;
        if (storyText) {
          try { parsed = JSON.parse(storyText); } catch { throw new Error("story.json geçerli JSON değil."); }
        }
        await managementRequest("/api/studio/projects", "POST", {
          channel: channel.value, title: title.value, description: description.value, script: script.value, story: parsed,
        });
        form.reset();
        await reload();
      } finally { submit.disabled = false; }
    });
  };
  return form;
}

function studioAction(label, path, body, reload, confirmText) {
  const button = element("button", label);
  button.type = "button";
  button.onclick = () => {
    if (confirmText && !window.confirm(confirmText)) return;
    button.disabled = true;
    displayErrors(async () => {
      try { await managementRequest(path, "POST", body); await reload(); }
      finally { button.disabled = false; }
    });
  };
  return button;
}

function studioProject(row, reload) {
  const item = element("li", "");
  const base = `/api/studio/projects/${row.id}`;
  item.append(element("strong", `#${row.id} · ${row.title}`),
    element("p", `${row.channel_name} · ${STUDIO_STATUS[row.status] || row.status}${row.has_story ? "" : " · storyboard yok"}`));
  const actions = element("div", "");
  if (["draft", "failed", "rejected"].includes(row.status) && row.has_story && !row.video_ready) {
    actions.append(studioAction("Üretimi başlat", `${base}/produce`, undefined, reload));
  }
  if (row.video_ready) {
    const link = element("a", "Videoyu izle / indir");
    link.href = `${base}/video`;
    link.target = "_blank";
    link.rel = "noopener";
    actions.append(link);
  }
  if (["review", "failed"].includes(row.status) && row.video_ready) {
    actions.append(
      studioAction("Onayla ve gizli yükle", `${base}/decision`, {decision: "approve_upload"}, reload,
        "Bu video YouTube kanalına GİZLİ (private) olarak yüklenecek. Onaylıyor musun?"),
      studioAction("Reddet", `${base}/decision`, {decision: "reject"}, reload),
    );
  }
  if (row.youtube_video_id) actions.append(element("span", ` YouTube kimliği: ${row.youtube_video_id}`));
  item.append(actions);
  if (row.log) {
    const details = element("details", "");
    details.append(element("summary", "Üretim günlüğü"), element("pre", row.log));
    item.append(details);
  }
  return item;
}

function studioChatChannels(channels) {
  const defaults = {foreign: "Claim Lab (İngilizce)", local: "Kesit Masası (Türkçe)"};
  const rows = Array.isArray(channels) ? channels.filter((row) => row && row.slug) : [];
  if (rows.length) {
    return rows.map((row) => ({slug: row.slug, name: row.name || defaults[row.slug] || row.slug}));
  }
  return Object.entries(defaults).map(([slug, name]) => ({slug, name}));
}

function studioChatLoad(channel) {
  try {
    const raw = localStorage.getItem(`studioChat:${channel}`);
    const parsed = raw ? JSON.parse(raw) : [];
    if (!Array.isArray(parsed)) return [];
    return parsed
      .filter((item) => item && (item.role === "user" || item.role === "assistant") && typeof item.content === "string")
      .slice(-30);
  } catch {
    return [];
  }
}

function studioChatSave(channel, messages) {
  const trimmed = messages.slice(-30);
  try { localStorage.setItem(`studioChat:${channel}`, JSON.stringify(trimmed)); }
  catch { /* yerel depolama kullanılamıyor */ }
  return trimmed;
}

function studioChatClear(channel) {
  try { localStorage.removeItem(`studioChat:${channel}`); }
  catch { /* yerel depolama kullanılamıyor */ }
}

function studioChatMarkCreated(channel, message, projectId) {
  const history = studioChatLoad(channel);
  for (let i = history.length - 1; i >= 0; i -= 1) {
    const item = history[i];
    if (item.role === "assistant" && item.draft && item.content === message.content
        && item.draft.title === message.draft.title) {
      item.projectId = projectId;
      studioChatSave(channel, history);
      return;
    }
  }
}

function studioChatProblems(problems) {
  const items = Array.isArray(problems) ? problems.filter((text) => typeof text === "string" && text.trim()) : [];
  if (!items.length) return null;
  const list = element("ul", "");
  list.className = "studio-chat-problems";
  list.setAttribute("aria-label", "Taslak uyarıları");
  for (const text of items) list.append(element("li", text));
  return list;
}

function studioChatDraftDetails(draft) {
  const details = element("details", "");
  details.className = "studio-chat-details";
  const storyText = draft.story == null
    ? ""
    : typeof draft.story === "string"
      ? draft.story
      : JSON.stringify(draft.story, null, 2);
  const scriptHead = element("strong", "Senaryo"); scriptHead.className = "studio-chat-subhead";
  const scriptPre = element("pre", draft.script || ""); scriptPre.className = "studio-chat-pre";
  const storyHead = element("strong", "Storyboard (story.json)"); storyHead.className = "studio-chat-subhead";
  const storyPre = element("pre", storyText); storyPre.className = "studio-chat-pre";
  details.append(element("summary", "Senaryo ve storyboard (story.json)"), scriptHead, scriptPre, storyHead, storyPre);
  return details;
}

function studioChatDraftActions(message, channel, reload) {
  const draft = message.draft;
  const actions = element("div", "");
  actions.className = "studio-chat-draft-actions";
  const createBtn = element("button", "Taslak proje oluştur");
  createBtn.type = "button";
  createBtn.className = "primary";
  const note = element("p", "");
  note.className = "studio-chat-draft-status";
  note.setAttribute("role", "status");
  note.setAttribute("aria-live", "polite");
  const doneText = (id) => `Proje #${id} oluşturuldu — üretmek için aşağıdaki listeden 'Üret'e bas.`;
  if (message.projectId != null) {
    createBtn.disabled = true;
    note.textContent = doneText(message.projectId);
  }
  createBtn.onclick = async () => {
    createBtn.disabled = true;
    note.classList.remove("is-error");
    note.textContent = "Taslak proje oluşturuluyor…";
    try {
      let storyPayload = draft.story ?? null;
      if (typeof storyPayload === "string" && storyPayload.trim()) {
        try { storyPayload = JSON.parse(storyPayload); } catch { /* geçersiz JSON ise ham bırak */ }
      }
      const created = await managementRequest("/api/studio/projects", "POST", {
        channel, title: draft.title || "", description: draft.description || "", script: draft.script || "", story: storyPayload,
      });
      message.projectId = created.id;
      studioChatMarkCreated(channel, message, created.id);
      note.textContent = doneText(created.id);
      await reload().catch(() => {});
    } catch (error) {
      note.classList.add("is-error");
      note.textContent = error.message || "Taslak proje oluşturulamadı.";
      createBtn.disabled = false;
    }
  };
  actions.append(createBtn, note);
  return actions;
}

function studioChatDraft(message, channel, reload) {
  const draft = message.draft;
  const count = (value) => Array.isArray(value) ? value.length : Number(value) || 0;
  const card = element("section", "");
  card.className = "studio-chat-draft";
  const meta = element("small", `${count(draft.sentences)} cümle · ${count(draft.shots)} sahne`);
  meta.className = "studio-chat-draft-meta";
  card.append(element("strong", draft.title || "Başlıksız taslak"), meta);
  if (draft.description) {
    const desc = element("p", draft.description);
    desc.className = "studio-chat-text";
    card.append(desc);
  }
  const warningList = studioChatProblems(message.problems);
  if (warningList) card.append(warningList);
  card.append(studioChatDraftDetails(draft), studioChatDraftActions(message, channel, reload));
  return card;
}

function studioChatMessage(message, channel, reload) {
  const item = element("li", "");
  item.className = `studio-chat-msg is-${message.role}`;
  if (message.role === "system") item.setAttribute("role", "alert");
  const roleNames = {user: "Sen", assistant: "Stüdyo Asistanı", system: "Sistem"};
  const roleLabel = element("small", roleNames[message.role] || message.role);
  roleLabel.className = "studio-chat-role";
  const body = element("p", message.content || "");
  body.className = "studio-chat-text";
  item.append(roleLabel, body);
  if (message.role === "assistant") {
    if (message.provider) {
      const provider = element("small", message.provider);
      provider.className = "studio-chat-provider";
      item.append(provider);
    }
    if (message.draft && typeof message.draft === "object") {
      item.append(studioChatDraft(message, channel, reload));
    } else {
      const warningList = studioChatProblems(message.problems);
      if (warningList) item.append(warningList);
    }
  }
  return item;
}

function studioChatRender(list, messages, channel, reload) {
  if (!messages.length) {
    const empty = element("li", "Bu kanal için henüz mesaj yok. Bölüm fikrini yaz, birlikte taslak oluşturalım.");
    empty.className = "studio-chat-empty";
    list.replaceChildren(empty);
    return;
  }
  list.replaceChildren(...messages.map((msg) => studioChatMessage(msg, channel, reload)));
  list.scrollTop = list.scrollHeight;
}

function studioChatAppend(list, node) {
  const empty = list.querySelector(".studio-chat-empty");
  if (empty) empty.remove();
  list.append(node);
  const stored = list.querySelectorAll(".is-user, .is-assistant");
  if (stored.length > 30) stored[0].remove();
  list.scrollTop = list.scrollHeight;
}

async function studioChatSend(state) {
  const {select, input, list, setBusy, reload} = state;
  const text = input.value.trim();
  if (!text) return;
  const channel = select.value;
  const userMsg = {role: "user", content: text};
  const history = studioChatSave(channel, [...studioChatLoad(channel), userMsg]);
  input.value = "";
  studioChatAppend(list, studioChatMessage(userMsg, channel, reload));
  setBusy(true);
  try {
    const data = await managementRequest("/api/studio/assistant/chat", "POST", {
      channel,
      messages: history.map(({role, content}) => ({role, content})),
    });
    const reply = {
      role: "assistant",
      content: typeof data.reply === "string" ? data.reply : "",
      provider: typeof data.provider === "string" ? data.provider : "",
      problems: Array.isArray(data.problems) ? data.problems.filter((item) => typeof item === "string") : [],
      draft: data.draft && typeof data.draft === "object" ? data.draft : null,
    };
    studioChatSave(channel, [...history, reply]);
    studioChatAppend(list, studioChatMessage(reply, channel, reload));
  } catch (error) {
    const detail = error instanceof TypeError
      ? "Asistana ulaşılamadı. Bağlantıyı kontrol edip tekrar dene."
      : (error.message || "Asistan şu anda yanıt veremedi.");
    studioChatAppend(list, studioChatMessage({role: "system", content: detail}, channel, reload));
  } finally {
    setBusy(false);
    input.focus();
  }
}

function studioChatComposer() {
  const form = element("form", "");
  form.className = "studio-chat-form";
  const input = document.createElement("textarea");
  input.name = "message";
  input.rows = 3;
  input.placeholder = "Bölüm fikrini yaz… (Enter gönderir, Shift+Enter yeni satır)";
  const sendBtn = element("button", "Gönder");
  sendBtn.type = "submit";
  sendBtn.className = "primary";
  const clearBtn = element("button", "Sohbeti temizle");
  clearBtn.type = "button";
  clearBtn.className = "ghost";
  const actions = element("div", "");
  actions.className = "row studio-chat-actions";
  actions.append(sendBtn, clearBtn);
  form.append(studioField("Mesaj", input), actions);
  return {form, input, sendBtn, clearBtn};
}

function studioChatCard(channels, reload) {
  const card = element("section", "");
  card.className = "studio-chat";
  card.setAttribute("aria-labelledby", "studio-chat-title");
  const head = element("div", "");
  head.className = "studio-chat-head";
  const title = element("h2", "Stüdyo Sohbeti");
  title.id = "studio-chat-title";
  const select = document.createElement("select");
  select.name = "chat_channel";
  for (const row of studioChatChannels(channels)) {
    const option = element("option", row.name);
    option.value = row.slug;
    select.append(option);
  }
  head.append(title, studioField("Kanal", select));
  const list = element("ol", "");
  list.className = "studio-chat-messages";
  list.setAttribute("role", "log");
  list.setAttribute("aria-live", "polite");
  list.setAttribute("aria-label", "Stüdyo sohbeti mesajları");
  const typing = element("p", "Asistan yazıyor…");
  typing.className = "studio-chat-typing";
  typing.setAttribute("role", "status");
  typing.setAttribute("aria-live", "polite");
  typing.hidden = true;
  const {form, input, sendBtn, clearBtn} = studioChatComposer();
  let busy = false;
  const setBusy = (next) => {
    busy = next;
    select.disabled = input.disabled = sendBtn.disabled = clearBtn.disabled = next;
    typing.hidden = !next;
  };
  const submit = () => { if (!busy) studioChatSend({select, input, list, setBusy, reload}); };
  select.onchange = () => studioChatRender(list, studioChatLoad(select.value), select.value, reload);
  clearBtn.onclick = () => {
    if (busy) return;
    studioChatClear(select.value);
    studioChatRender(list, [], select.value, reload);
    input.focus();
  };
  input.onkeydown = (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); submit(); }
  };
  form.onsubmit = (event) => { event.preventDefault(); submit(); };
  studioChatRender(list, studioChatLoad(select.value), select.value, reload);
  card.append(head, list, typing, form);
  return card;
}

async function loadStudio() {
  const root = document.querySelector("#studio");
  if (!root) return;
  const [channels, projects] = await Promise.all([
    managementRequest("/api/studio/channels"), managementRequest("/api/studio/projects"),
  ]);
  let chat = root.querySelector(".studio-chat");
  let body = root.querySelector(".studio-body");
  if (!chat || !body) {
    chat = studioChatCard(channels, loadStudio);
    body = element("div", "");
    body.className = "studio-body";
    root.replaceChildren(chat, body);
  }
  const channelList = element("ul", "");
  for (const row of channels) {
    const state = !row.upload_enabled ? "yükleme kapalı" : row.upload_ready ? "yüklemeye hazır" : "OAuth bilgisi eksik";
    channelList.append(element("li", `${row.name} · ses: ${row.voice} · ${state}`));
  }
  const list = element("ul", "");
  list.className = "cards";
  for (const row of projects) list.append(studioProject(row, loadStudio));
  body.replaceChildren(element("h2", "Kanallar"), channelList, element("h2", "Yeni video"),
    studioForm(channels, loadStudio), element("h2", "Video projeleri"),
    projects.length ? list : element("p", "Henüz video projesi yok."));
}
