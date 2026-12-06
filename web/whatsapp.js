/* WhatsApp gelen kutusu. Sırlar tarayıcıya gönderilmez. */
(() => {
  const root = document.querySelector("#whatsapp-inbox");
  const note = document.querySelector("#whatsapp-status");
  if (!root || !note) return;
  let generation = 0;
  let active = false;
  const el = (tag, text = "") => { const node = document.createElement(tag); node.textContent = text; return node; };
  const labels = {sent: "Gönderildi", failed: "Gönderilemedi", unknown: "Teslim belirsiz", sending: "Teslim doğrulanmalı"};
  async function api(path, payload) {
    const response = await fetch(`/api/integrations/whatsapp${path}`, payload === undefined ? {} : {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(typeof data.detail === "string" ? data.detail : "WhatsApp işlemi tamamlanamadı.");
    }
    return response.json();
  }
  function replyForm(message, config) {
    const form = el("form"); const label = el("label", "Gönderilecek yanıt");
    const input = el("textarea"); input.maxLength = 4096; input.required = true; input.rows = 3;
    label.append(input);
    const send = el("button", "Yanıtı onayla ve gönder"); send.type = "submit";
    send.disabled = !config.send_enabled;
    form.append(label, el("small", "Yalnız müşterinin son 24 saatte gönderdiği mesaja yanıt verilir."), send);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!confirm("Bu yanıt WhatsApp müşterisine gönderilecek. Onaylıyor musun?")) return;
      send.disabled = true;
      try { await api(`/messages/${message.id}/reply`, {text: input.value}); await load(); }
      catch (error) { await load(); note.textContent = error.message; }
    });
    return form;
  }
  async function load() {
    const own = ++generation;
    try {
      const [config, messages] = await Promise.all([api(""), api("/messages")]);
      if (!active || own !== generation) return;
      note.textContent = config.configured
        ? `Bağlı · Numara kimliği ${config.phone_id} · ${config.send_enabled ? "Patron onayıyla yanıt açık" : "Gönderim kapalı"}.`
        : "WhatsApp yapılandırması bekleniyor. Erişim anahtarı yalnız sunucuda saklanır.";
      const refresh = el("button", "Gelen kutusunu yenile");
      refresh.type = "button";
      refresh.addEventListener("click", load);
      root.replaceChildren(refresh);
      if (!messages.length) root.append(el("p", "Henüz doğrulanmış bir WhatsApp mesajı alınmadı."));
      for (const message of messages) {
        const card = el("article"); card.className = "glass panel";
        card.append(el("h3", `WhatsApp · +${message.sender}`),
          el("small", new Date(message.received_at).toLocaleString("tr-TR")), el("p", message.text));
        if (message.reply_status !== "none") {
          card.append(el("p", `Yanıt durumu: ${labels[message.reply_status] || "Kontrol gerekiyor"}`), el("p", message.reply_text || ""));
          if (["unknown", "sending"].includes(message.reply_status))
            card.append(el("p", "Teslim kesinleşmedi. Tekrar göndermeden WhatsApp'ı kontrol et."));
        } else {
          card.append(replyForm(message, config));
        }
        root.append(card);
      }
    } catch (error) { if (active && own === generation) note.textContent = error.message; }
  }
  document.addEventListener("hq:organization", () => { active = true; load(); });
  document.addEventListener("hq:logout", () => { active = false; generation++; root.replaceChildren(); note.textContent = ""; });
})();
