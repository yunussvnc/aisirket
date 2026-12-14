# ButikAI UGC reels — ayrıntılı iş akışı

Tüm yollar `D:/aisirket` (repo kökü) görelidir. Remotion projesi `reels/`, otomatik
Instagram yükleme `backend/social_auto.py` içindedir.

## 0. Ön koşullar ve patron kararları

- Kullanıcıdan sektör, ürün/hizmet, hook cümlesi, kullanılacak demo ekran kaydı ve CTA'yı al.
  Bunları görselden/OSR'dan çıkarma; açıkça verilmediyse sor.
- Sunucu görseli kullanılacaksa onay al. Gemini Nano Banana ile üretilecekse `assets/prompts.txt`
  şablonunu kullan; çıktıyı `reels/public/ugc/presenter-<slug>.jpg` (9:16) olarak kaydet.
- **Seslendirme YOK** (patron kararı, 14 Ara 2026): video sessiz değil, müzik + zamanlı altyazı.
  Aynı fikir gerçek müşteri yorumu olarak sunulamaz; her karede alt bilgi zorunlu.
- Yayın dış iletişimdir: yeni sektörü canlı Instagram akışına eklemeden önce patron onayı al.

## 1. Sunucu görseli

`ImageGen` aracıyla 1024×1536 dikey "candid smartphone selfie" fotoğrafı üret; Git Bash'te
JPG'ye çevir ve kaydet:

```bash
ffmpeg -y -i <generated>.png -vf "scale=1080:-2" -q:v 2 reels/public/ugc/presenter-<slug>.jpg
```

`reels/.gitignore` bu JPG'leri takip eder (negasyon var). Ham PNG'leri `artifacts/ugc-reels/source/`
altına arşivle.

## 2. Veri dosyası

`reels/src/data/ugcData.ts` içine yeni `UgcSpec` ekle. Alanlar:
`id`, `slug`, `kicker`, `presenterImage`, `hookBeats`, `hookDurationSec`, `scenes`,
`endDurationSec`, `musicFile: "warm-bed.mp3"`, `musicStartSec`, `coverFrame`.

Her sahne için `beats: [{atSec, text}]` dizisi yaz; her satır kısa ve tek fikir olsun.
`*kelime*` işareti Cormorant italik vurgu yapar. Yasak terimler: `₺ % fiyat ücret indirim
kampanya garanti bedava yüzde`. Kesin randevu/tedavi vaadi yazma. Toplam süre 24–28 sn,
4–5 sahne. `Root.tsx` kompozisyonu otomatik kaydeder, elle düzenleme gerekmez.

## 3. Müzik

`reels/scripts/generate_music.py` stdlib ile 30 sn'lik sıcak pad + arpeggio üretir, ffmpeg
ile -18 LUFS'e normalize eder ve `reels/public/music/warm-bed.mp3` dosyasını yazar.
Başka bir parça kullanılacaksa telifsiz olduğundan emin ol, aynı yola koy, `musicFile` alanını
değiştir. Farklı spotlar için `musicStartSec` 0/1/2 gibi kaydırmalarla çeşitlendir.

## 4. Render ve QA

```bash
cd reels
npm run lint
./.venv/Scripts/python.exe scripts/generate_music.py
npx remotion render <id> ../backend/media/ugc/<id>.mp4 --codec=h264 --crf=24 --audio-codec=aac --audio-bitrate=192k
npx remotion still <id> ../artifacts/ugc-reels/out/<id>-cover.jpg --frame=24 --image-format=jpeg
python <skill>/scripts/qa_sheet.py ../backend/media/ugc/<id>.mp4 ../artifacts/ugc-reels/qa
```

Kabul: `ffprobe` 1080×1920 / h264 / aac / 24–28 sn / dosya < 50 MB; 4 karelik sheet'te
altyazı kırpma/taşma yok; 1:1 footer crop'ta
"ÖRNEK TANITIM · YAPAY ZEKÂ GÖRSELİ · SESLENDİRME YOK / GERÇEK MÜŞTERİ YORUMU DEĞİLDİR"
okunuyor; yasak terim 0. Ses track'i müzik olduğunu doğrula (voiceover yok).

## 5. Otomatik yükleme tanımı

`backend/social_auto.py` içindeki `UGC_REELS` demetine yeni `UgcReel(key, filename, caption)`
ekle; `filename` 4. adımdaki MP4 ile birebir aynı olmalı. Açıklama şunları içermeli:
ürün faydası, "Bu bir örnek tanıtımdır; gerçek bir işletme veya müşteri yorumu değildir",
"Görsel yapay zekâ ile üretilmiştir", `butikai.online/...`, DM CTA (`DEMO`), sektör hashtag'leri.
Sağlık içeriğinde ayrıca "Tedavi vaadi içermez".

Zamanlayıcı editoryal JPEG kartlarla sırayla gider: ilk gönderi IMAGE, sonra REELS... Slotlar
Pzt 12:30 / Çar 18:30 / Cum 13:00 (Europe/Istanbul), tampon 3 gönderi, ±6 saat çakışma koruması.
Aynı MP4 yeniden kullanıldığında `SocialAsset` tekil tutulur (250 MB kota). MP4 eksik/geçersiz
veya kota doluysa editoryal karta düşer. `SOCIAL_AUTO_UGC_ENABLED=0` UGC'yi kapatır, kart
otomasyonu çalışmaya devam eder.

Test ekle: `tests/test_social_auto.py` içinde yeni video için MP4 başlığı (`ftyp`),
yasak terim, zorunlu uyarı cümleleri ve rotasyon/tekilleştirme kontrollerini tekrarla.

## 6. Doğrulama, commit, dağıtım

```bash
.venv/Scripts/python.exe -m pytest -q tests/test_social_auto.py
.venv/Scripts/ruff.exe check . --exclude artifacts --exclude tools/stitch
.venv/Scripts/mypy.exe backend
git add <belirtilen dosyalar> && git commit -m "feat(sosyal): ..." && git push origin main
gh run list --workflow oracle.yml --limit 3
gh workflow run oracle.yml --repo yunussvnc/aisirket --ref main -f approve_oracle=true
gh run watch <id> --repo yunussvnc/aisirket --exit-status
```

Tam pytest yerelde `TEST_DATABASE_URL` gerektirir; Postgres yoksa 383 setup hatası normal,
CI Postgres servisiyle tam suite'i doğrular.

Oracle (statik `aisirket-auto-update` servisi kapalı olduğu için elle):
1. SSH anahtarı `C:/Users/eruru/Downloads/oracle-dagitim/ssh-key-2026-11-26.key`;
   önce `ssh-keyscan -t ed25519 152.70.62.56 > known_hosts`, sonra
   `ssh -F /dev/null -i key -o StrictHostKeyChecking=yes -o UserKnownHostsFile=known_hosts ...`.
2. Sunucuda `cd /opt/ai-company-os && git fetch origin && git checkout --detach <sha>`.
3. `gh run download <approved-run-id> --name oracle-arm64-approved --dir <tmpbundle>`.
4. `sudo -n env HOME=/home/ubuntu ORACLE_EXPECTED_COMMIT=<sha> bash scripts/oracle-release.sh <bundle>`
   ve `sudo -n env HOME=/home/ubuntu bash scripts/oracle-rollout.sh aisirket-web:oracle-<sha>`.
   (Ubuntu docker grubunda değil; root altında gh auth `HOME=/home/ubuntu` ile çalışır.)
5. Canlı kontrol: imaj revision label, `docker exec worker printenv SOCIAL_AUTO_UGC_ENABLED`,
   `curl https://aisirket.tail307546.ts.net/health`, DB'de `social_posts` zamanlaması.

Bağlantı ara ara zaman aşımına düşer; tekrar denemek normaldir. Geçici SSH anahtarını ve
bundle'ı iş bitince sil. PROGRESS/HANDOFF/TASKS kayıtlarını Türkçe commit'le güncelle.

## 7. Sık yapılan hatalar

- `hookBeats`/`beats` yerine eski `caption`/`hook` alanını kullanmak → TypeScript hatası.
- Yeni MP4'yi `backend/media/ugc/` dışına koymak → panel imajına girmez, scheduler karta döner.
- Açıklamada "gerçek müşteri yorumu" izlenimi → etiket ihlali; mutlaka simulated olduğunu yaz.
- Seslendirme eklemek → patron tercihine aykırı; varsayılan müzik + altyazı kalsın.
- `reels/.gitignore` negasyonlarını silmek → JPG/MP3 git'e girmez, render tekrarlanamaz.
