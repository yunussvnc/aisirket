# ButikAI Instagram Reels Üretim Projesi (`reels/`)

Remotion (`4.0.x`, React + TypeScript) ile 1080×1920, 30 fps, sessiz H.264 MP4 Instagram Reels videoları üretir. `backend/`, `public-site/` ve `client-sites/` klasörlerinden tamamen bağımsızdır.

## Lisans Notu

Remotion, **3 kişiye kadar** olan bireyler ve ticari şirketler için tam işlevli ve ticari kullanım dahil **Free License** altında ücretsizdir. Ekip 4 veya daha fazla kişiye ulaştığında ücretli **Company License** gerekir.

- Resmî lisans: https://www.remotion.dev/docs/license
- SSS: https://www.remotion.dev/docs/license/faq
- Fiyatlandırma: https://www.remotion.dev/docs/license/pricing

Yerel fontlar (`public/fonts/`): Bricolage Grotesque, Cormorant Garamond, Figtree (tümü SIL OFL, lisans dosyaları klasörde mevcut).

## Kurulum

```powershell
cd reels
npm install
```

Gereksinimler: Node.js 20+, sistemde kurulu Google Chrome ve `ffmpeg` / `ffprobe`.

## 1. Mobil Ekran Kayıtlarını ve Türkçe Seslendirmeleri Alma

Canlı `https://butikai.online` sayfalarından `412×720` (`@2x`) mobil kayıtları alır (kişisel veri girmez, form göndermez):

```powershell
cd reels
node scripts/capture.mjs
```

Türkçe neural seslendirmeleri (`tr-TR-EmelNeural`, `-16 LUFS`) üretmek için:

```powershell
reels\.venv\Scripts\python.exe reels\scripts\generate_voiceover.py
```

Çıktılar `reels/public/captures/*.mp4` ve `reels/public/audio/*.mp3` altına yazılır ve `.gitignore` ile git dışında tutulur.

## 2. Önizleme ve Render Komutları

Remotion Studio:

```powershell
cd reels
npm run dev
```

Tek video (H.264 MP4 + AAC 192 kbps Türkçe seslendirme):

```powershell
npx remotion render tanitim ../artifacts/reels/out/tanitim.mp4 --codec=h264 --audio-codec=aac --audio-bitrate=192k
npx remotion render klinik-randevu ../artifacts/reels/out/klinik-randevu.mp4 --codec=h264 --audio-codec=aac --audio-bitrate=192k
npx remotion render kuafor ../artifacts/reels/out/kuafor.mp4 --codec=h264 --audio-codec=aac --audio-bitrate=192k
npx remotion render kafe-restoran ../artifacts/reels/out/kafe-restoran.mp4 --codec=h264 --audio-codec=aac --audio-bitrate=192k
npx remotion render pilates ../artifacts/reels/out/pilates.mp4 --codec=h264 --audio-codec=aac --audio-bitrate=192k
```

Kapak görseli (1080×1920 JPEG):

```powershell
npx remotion still tanitim ../artifacts/reels/out/tanitim-cover.jpg --frame=15 --image-format=jpeg
```

Kalite doğrulama kareleri (`0/25/50/75/100%`):

```powershell
npx remotion render tanitim ../artifacts/reels/frames/tanitim --frames=0,180,360,540,719 --image-format=png
```

## 3. Tip Kontrolü ve Lint

```powershell
cd reels
npm run lint
npx tsc --noEmit
```

## 4. Yeni Video Ekleme

1. `scripts/capture.mjs` içine yeni sayfanın güvenli kaydını ekleyin ve `node scripts/capture.mjs` çalıştırın.
2. `src/data/reelsData.ts` dizisine yeni `ReelSpec` nesnesi ekleyin (`Root.tsx` otomatik olarak `<Composition>` kaydeder).
3. Metinlerde yasak terim (`₺`, `%`, `fiyat`, `ücret`, `indirim`, `kampanya`, `garanti`, `bedava`, `yüzde`) ve kesin randevu ifadesi kullanmayın; tüm metinler `SafeArea` (üst 250, alt 420, sağ 120 px) içinde kalır.

## 5. UGC tarzı reklamlar (SOCIAL-UGC-01)

`src/components/UgcTemplate.tsx` ve `src/data/ugcData.ts`, editoryal Reels'tan ayrı bir
"konuşan sunucu + telefon ekran kaydı" formatıdır. Sunucu fotoğrafları `public/ugc/` altındadır
(AI ile üretilmiş **simülasyon**; Gemini Nano Banana promptları `public/ugc/PROMPTS.txt`).
Her karede "Örnek tanıtım · Yapay zekâ görseli ve seslendirmesi · Gerçek müşteri yorumu
değildir" alt bilgisi ve Instagram açıklamasında aynı uyarı bulunur; gerçek müşteri
ifadesi ya da tedavi vaadi kullanılmaz.

**Seslendirme yok.** Mesajı `beats` dizisindeki zamanlı altyazılar ve
`scripts/generate_music.py` ile üretilen 30 sn'lik telifsiz enstrümantal yatak taşır
(`-18 LUFS`, dosya `public/music/warm-bed.mp3`, git içinde). Müziği yenilemek için:

```powershell
.\.venv\Scripts\python.exe scripts\generate_music.py
```

Sesli editoryal Reels sesleri hâlâ `scripts/generate_voiceover.py` ile üretilir; UGC
şablonu `Audio` bileşeninde yalnızca müzik dosyasını kullanır.

Render ve otomatik yükleme paketi:

```powershell
npx remotion render ugc-kafe ../backend/media/ugc/ugc-kafe.mp4 --codec=h264 --crf=24 --audio-codec=aac --audio-bitrate=192k
```

`backend/media/ugc/*.mp4` dosyaları panel imajına dahil edilir; `backend/social_auto.py`
bunları `SOCIAL_AUTO_UGC_ENABLED=1` ise editoryal kartlarla sırayla `REELS` gönderisi
olarak zamanlar. Video eksikse/geçersizse kart üretimine düşer; aynı video tekrar
kullanıldığında `SocialAsset` satırı yeniden kullanılır (250 MB kota korunur). Acil
kapatma için worker ortamında `SOCIAL_AUTO_UGC_ENABLED=0` yeterlidir.
