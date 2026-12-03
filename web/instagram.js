/* Instagram gelen kutusu. Sırlar tarayıcıya gönderilmez. */
(() => {
  const root = document.querySelector("#instagram-inbox");
  const note = document.querySelector("#instagram-status");
  let generation = 0;
  let active = false;
  const el = (tag, text = "") => { const node = document.createElement(tag); node.textContent = text; return node; };
  async function api(path, payload) {
    const response = await fetch(`/api/integrations/instagram${path}`, payload === undefined ? {} : {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(typeof data.detail === "string" ? data.detail : "Instagram işlemi tamamlanamadı.");
    }
    return response.json();
  }
  async function load() {
    const own = ++generation;
    try {
      const [config, messages] = await Promise.all([api(""), api("/messages")]);
      if (!active || own !== generation) return;
      note.textContent = config.configured
        ? `Yapılandırma hazır · Hesap ${config.account_id} · ${config.send_enabled ? "Patron onayıyla yanıt açık" : "Gönderim kapalı"}. AI yanıt: ${config.automatic_replies ? "açık" : "kapalı"}. İçerik yayını: ${config.publishing_enabled ? "açık" : "kapalı"}.`
        : "Instagram yapılandırması bekleniyor. Token ve uygulama sırrı yalnız sunucuda saklanır.";
      const refresh = el("button", "Gelen kutusunu yenile");
      refresh.type = "button";
      refresh.addEventListener("click", load);
      root.replaceChildren(refresh);
      if (!messages.length) root.append(el("p", "Henüz doğrulanmış bir mesaj alınmadı."));
      for (const message of messages) {
        const card = el("article"); card.className = "glass panel";
        card.append(el("h3", `Instagram · ${message.sender_id}`),
          el("small", new Date(message.received_at).toLocaleString("tr-TR")), el("p", message.text));
        const atlas = el("button", message.goal_id ? `Atlas görevi #${message.goal_id}` : "Atlas'a yanıt taslağı hazırlat");
        atlas.type = "button"; atlas.disabled = !!message.goal_id || !config.configured;
        atlas.addEventListener("click", async () => {
          atlas.disabled = true;
          try {
            const result = await api(`/messages/${message.id}/atlas`, {});
            atlas.textContent = `Atlas görevi #${result.goal_id} · Komuta bölümünden izle`;
          } catch (error) { note.textContent = error.message; atlas.disabled = false; }
        });
        card.append(atlas);
        if (message.reply_status !== "none") {
          const labels = {sent: "Gönderildi", failed: "Gönderilemedi", unknown: "Teslim belirsiz", sending: "Teslim doğrulanmalı"};
          card.append(el("p", `Yanıt durumu: ${labels[message.reply_status] || "Kontrol gerekiyor"}`), el("p", message.reply_text || ""));
          if (["unknown", "sending"].includes(message.reply_status))
            card.append(el("p", "Teslim kesinleşmedi. Tekrar göndermeden Instagram gelen kutusunu kontrol et."));
        } else {
          const form = el("form"); const label = el("label", "Gönderilecek yanıt");
          const input = el("textarea"); input.maxLength = 1000; input.required = true; input.rows = 3;
          label.append(input);
          const send = el("button", "Yanıtı onayla ve gönder"); send.type = "submit";
          send.disabled = !config.send_enabled;
          form.append(label, el("small", "En fazla 1000 UTF-8 bayt; yalnız müşterinin son 24 saatte gönderdiği mesaja yanıt."), send);
          form.addEventListener("submit", async (event) => {
            event.preventDefault();
            if (!confirm("Bu yanıt Instagram müşterisine gönderilecek. Onaylıyor musun?")) return;
            send.disabled = true;
            try { await api(`/messages/${message.id}/reply`, {text: input.value}); await load(); }
            catch (error) { await load(); note.textContent = error.message; }
          });
          card.append(form);
        }
        root.append(card);
      }
    } catch (error) { if (active && own === generation) note.textContent = error.message; }
  }
  document.addEventListener("hq:organization", () => { active = true; load(); });
  document.addEventListener("hq:logout", () => { active = false; generation++; root.replaceChildren(); note.textContent = ""; });
})();
