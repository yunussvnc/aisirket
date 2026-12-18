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

async function loadStudio() {
  const root = document.querySelector("#studio");
  if (!root) return;
  const [channels, projects] = await Promise.all([
    managementRequest("/api/studio/channels"), managementRequest("/api/studio/projects"),
  ]);
  const channelList = element("ul", "");
  for (const row of channels) {
    const state = !row.upload_enabled ? "yükleme kapalı" : row.upload_ready ? "yüklemeye hazır" : "OAuth bilgisi eksik";
    channelList.append(element("li", `${row.name} · ses: ${row.voice} · ${state}`));
  }
  const list = element("ul", "");
  list.className = "cards";
  for (const row of projects) list.append(studioProject(row, loadStudio));
  root.replaceChildren(element("h2", "Kanallar"), channelList, element("h2", "Yeni video"),
    studioForm(channels, loadStudio), element("h2", "Video projeleri"),
    projects.length ? list : element("p", "Henüz video projesi yok."));
}
