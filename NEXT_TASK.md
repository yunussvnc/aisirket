# Sıradaki iş — feature/autonomous-workforce

Yeni oturumda önce bunu, sonra `AUTONOMOUS_WORKFORCE_ROADMAP.md` ve
`REVIEW_REPORT.md` dosyalarını oku. Tamamlanan işleri tekrar yapma.

## Durum
- Dal: `feature/autonomous-workforce` (taban `fix/evren-claude-review` 92f6851).
- Tamam (tested): Faz 1 ajan kimliği/yetki/kişiye görev, Faz 2 Atlas
  orkestrasyonu (MOCK planlayıcı), Faz 4 temel mesajlaşma, ilk uçtan uca MOCK
  senaryo. Denetim turu 1 bulguları M1–M3, L1–L3 düzeltildi.
- Kısmi: Faz 3 (rol kataloğu var, gerçek veri yok), Faz 9 (yetki modeli var,
  araç yürütme yok), Faz 10 (`/api/workforce/office` var, frontend bağlı değil).
- Planlı: Faz 5 toplantı, Faz 6 hafıza, Faz 7 çoklu model, Faz 8 planlı operasyonlar.

## Sıradaki işlem
1. Faz 7: `AgentProvider` için EVREN adaptörü (mevcut `EvrenClient` güvenlik
   kurallarıyla), sonra OpenAI uyumlu ortak adaptör (Groq/Gemini/OpenRouter/NIM)
   ve Ollama. Hepsi MockTransport testleriyle; gerçek anahtar yok. Model izin
   listesi, sağlayıcı başına eşzamanlılık ve circuit breaker. Açık L4: sağlayıcı
   çıktı tavanı = rezervasyon.
2. Faz 6: `agent_memories` (kaynak, tarih, şirket kapsamı, verified).
3. Faz 5: sınırlı turlu toplantı (goal_run çağrı sınırından düşer).
4. Faz 8: varsayılan kapalı, tek tek açılan planlı işler.
5. Faz 9: okuma/yazma/harici işlem ayrımlı araç kaydı + onay kuyruğu.

## Kurallar
Main'e merge yok, üretime dağıtım yok, gerçek API/ücretli işlem yok.
Codex'in main ve frontend birleştirmesine dokunma. Migration'lar yalnız ekleme.
Her faz: test → bağımsız denetim → düzeltme → yeniden denetim → commit.
