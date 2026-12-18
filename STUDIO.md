# Animasyon Stüdyosu

Yedinci departman. Görevi iki YouTube kanalı için 2D çizgi film üretmek:

| Kanal (`slug`) | Dil | Piper sesi | İçerik kuralı |
| --- | --- | --- | --- |
| `foreign` | İngilizce | `en_US-lessac-medium` | Yeni ve orijinal çizgi film serisi. Var olan şovların karakterleri, adları ve logoları kullanılmaz. |
| `local` | Türkçe | `tr_TR-dfki-medium` | Blok kafalı sandbox ve açık dünya şehir oyunlarından esinlenen orijinal karakterler. Oyun logosu, oyun karakteri ve marka görseli kullanılmaz. Oyun adı yalnız başlıkta geçebilir. |

Ekip: Nil (müdür), Tuna (senarist), Lara (storyboard), Efe (render ve ses).
Hepsi pasif başlar ve sanal ofiste alttaki yedinci alanda görünür.

## Akış

```
draft -> queued -> voicing -> rendering -> review -> approved -> uploading -> uploaded
                                     \-> failed            \-> rejected
```

1. **Proje** (panel > Stüdyo): kanal, başlık, açıklama, senaryo ve `story.json` girilir.
   Senaryonun her paragrafı bir satırdır; bölüm kartları `# ` ile başlar.
2. **Storyboard**: `story.json`, motorun biçimindedir (`studio_engine/references/story-format.md`
   ve `studio_engine/examples/marshmallow/story.json`). Sahneler, cümle numaralarını `s` alanında verir.
   Cümle numaralarını görmek için `python -m engine sentences <klasör>` komutunu çalıştırın.
   Senaryoyu ve storyboard'u şimdilik Claude Code oturumu `studio_engine/SKILL.md` kurallarıyla yazar.
3. **Üret**: `studio` worker'ı sırasıyla şunları yapar:
   - `backend.studio.tts_cli`: Piper her cümleyi ayrı seslendirir ve `voice.wav` ile `timing.json` yazar.
     ASR modeli gerekmez. Motorun Parakeet modeli yalnız İngilizce tanıdığı için Türkçede zaten işe yaramaz.
   - Motor komutları: `plan`, `render`, `audio`, `final`. Sonuç `<STUDIO_WORKSPACE>/<şirket>/<proje>/out/*.mp4` dosyasıdır.
4. **İnceleme**: patron videoyu panelden izler.
5. **Onay**: "Onayla ve gizli yükle" düğmesi videoyu kanala her zaman **private** olarak yükler.
   Herkese açık yapmak ve "çocuklara yönelik" beyanını seçmek YouTube Studio'da patronun işidir.

İçerik kontrolü: senaryoda ve storyboard metinlerinde `roblox`, `gta`, `grand theft auto`,
`rockstar games`, `minecraft` veya `fortnite` geçerse API 422 döner. Başlık bu kontrolden muaftır.

## YouTube bağlantısı

YouTube'a video yüklemek için API anahtarı **yetmez**. Her kanal için şunlar gerekir:

1. Google Cloud'da bir proje açın ve YouTube Data API v3'ü etkinleştirin.
2. OAuth istemcisi oluşturun (Desktop app). Kapsam: `https://www.googleapis.com/auth/youtube.upload`.
3. Her kanal için o kanalın Google hesabıyla bir kez yetki verin ve **refresh token** alın.
   Yardımcı komut tarayıcıyı açar ve bilgileri `.env` dosyasına yazar (token ekrana basılmaz):
   `python -m backend.studio.oauth_setup foreign <client_secret.json>` ve
   `python -m backend.studio.oauth_setup local <client_secret.json>`.
   İzin ekranı "Testing" durumundaysa refresh token 7 günde düşer; "In production" yapın.
4. `.env` dosyasına şunları yazın (repoya eklenmez):

```
YOUTUBE_UPLOAD_ENABLED=1
YOUTUBE_FOREIGN_CLIENT_ID=...
YOUTUBE_FOREIGN_CLIENT_SECRET=...
YOUTUBE_FOREIGN_REFRESH_TOKEN=...
YOUTUBE_LOCAL_CLIENT_ID=...
YOUTUBE_LOCAL_CLIENT_SECRET=...
YOUTUBE_LOCAL_REFRESH_TOKEN=...
```

`YOUTUBE_UPLOAD_ENABLED=1` olmadan onay düğmesi 409 döner ve hiçbir yükleme denenmez.
Doğrulanmamış Google Cloud projelerinden yüklenen videolar, Google denetimi tamamlanana kadar
private kalabilir. Bu akış zaten private yüklediği için sorun çıkarmaz.

## Çalıştırma

```
docker compose --profile studio up -d --build
```

`STUDIO_RESOLUTION=720` render süresini yaklaşık yarıya indirir. 1080p, 8 çekirdekte video dakikası
başına 3-4 dakika sürer. Oracle'da `infra/compose.oracle.yaml` dosyası `ORACLE_STUDIO_IMAGE` ARM64 imajını kullanır.
ARM64 wheel'leri (skia-python 144.1, piper-tts 1.9.2, onnxruntime 1.32.0) PyPI'da doğrulandı.
Oracle'a dağıtım ayrıca patron onayı ister.

## Motor ve lisans notları

- `studio_engine/`, furkanxtopal 2D Long-Form motorudur. Kaynak ve krediler `studio_engine/CREDITS.md` dosyasındadır.
- aisirket yamaları:
  - `kit.covered()`: PermanentMarker fontunda ş, ğ ve İ yoktur; bu harfler Kalam'a düşer.
  - `timing.norm()`: Türkçe harfler korunur, böylece Türkçe ipucu kelimeleri eşleşir.
- Piper (`piper-tts`, piper1-gpl) GPL-3 lisanslıdır. Yalnız stüdyo imajında, ayrı süreçte çalışır.

## Otomatik yükleme

`YOUTUBE_UPLOAD_ENABLED=1` ve `YOUTUBE_AUTO_UPLOAD=1` birlikte ayarlıysa render biten video
inceleme beklemeden `approved` durumuna geçer ve worker onu **private** yükler. İçerik
(marka/oyun adı) kontrolü yine çalışır; videoyu herkese açmak YouTube Studio'da patronun işidir.
Kapatmak için `YOUTUBE_AUTO_UPLOAD=0` yeterli; videolar yeniden patron incelemesine düşer.
