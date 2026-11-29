# Sıradaki iş — feature/autonomous-workforce

Yeni oturumda önce bunu, sonra `AUTONOMOUS_WORKFORCE_ROADMAP.md`, `REVIEW_REPORT.md`
ve `WORKFORCE_API.md` dosyalarını oku. Tamamlanan işleri tekrar yapma.

## Durum (29 Kasım 2026)
- Dal `feature/autonomous-workforce`, güncel main (3b15959) ile birleşik.
- Kabul edilen (testli + bağımsız denetimli): Faz 1, 2, 4, 5, 6, 7, 8, 9, 10
  ve LLM tabanlı Atlas planlayıcı.
- Sürmekte: Faz 3 (departmanların gerçek şirket verisiyle çalışması), eski
  zamanlayıcının görünür bastırılması (M1), Faz 9 lease kaybı düzeltmesi (M1),
  rol aracı kaldırma (L2), argüman gizleme (L3) — `/tmp/claude-0/integ`
  worktree'sinde (`integrate/p9p10`), sonra feature dalına birleştirilecek.

## Sonra
1. Faz 3 sonucunu birleştir, tam test + Chromium smoke, bağımsız denetim.
2. Son kapsamlı mimari/güvenlik denetimi, gerçek / MOCK / uygulanmamış
   özellik tablosu, Oracle dağıtım uygunluk raporu, PR açıklaması.

## Kurallar (patron kararı)
Main birleştirmesi, Oracle dağıtımı ve gerçek EVREN testini Codex yapar.
Bu dalda gerçek API çağrısı, ücretli işlem, üretim müdahalesi ve main merge yok.
Her faz: test → bağımsız denetim → düzeltme → yeniden denetim → commit.
