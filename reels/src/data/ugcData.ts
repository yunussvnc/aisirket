import type { UgcSpec } from "../components/UgcTemplate";
import { VIDEO_FPS } from "../theme";

/**
 * UGC tarzı reklamlar (kısa, konuşma diline yakın, sunucu görseli).
 * Seslendirme YOK: mesajı zamanlı altyazılar + telifsiz müzik taşır.
 * Sunucu görselleri yapay zekâ ile üretilmiş simülasyonlardır; gerçek müşteri
 * yorumu değildir. Her karede "Örnek tanıtım" etiketi ve alt bilgi bulunur.
 */
export const UGC_REELS: UgcSpec[] = [
  {
    id: "ugc-kafe",
    slug: "ugc-kafe",
    kicker: "ButikAI · Örnek tanıtım",
    presenterImage: "presenter-kafe.jpg",
    hookBeats: [
      { atSec: 0, text: "Kafenin menüsü hâlâ *DM'de* mi?" },
      { atSec: 2.0, text: "İşte böyle bir vitrin:" },
    ],
    hookDurationSec: 3.6,
    scenes: [
      {
        durationSec: 6.0,
        kind: "demo",
        kicker: "Kafe vitrini",
        beats: [
          { atSec: 0, text: "Atmosfer, fotoğraflı menü:" },
          { atSec: 3.0, text: "hepsi *tek sayfada*." },
        ],
        clip: "kafe-restoran-siteler.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.6,
        kind: "demo",
        kicker: "WhatsApp akışı",
        beats: [
          { atSec: 0, text: "Masa talebi *tek dokunuşla*," },
          { atSec: 3.3, text: "sorular anında yanıtlanıyor." },
        ],
        clip: "whatsapp-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.0,
        kind: "presenter",
        beats: [
          { atSec: 0, text: "Bu bir örnek tanıtım." },
          { atSec: 2.8, text: "Senin kafen için de *hazırlayalım*." },
        ],
      },
    ],
    endDurationSec: 4.2,
    musicFile: "warm-bed.mp3",
    musicStartSec: 0,
    coverFrame: 24,
  },
  {
    id: "ugc-kuafor",
    slug: "ugc-kuafor",
    kicker: "ButikAI · Örnek tanıtım",
    presenterImage: "presenter-kuafor.jpg",
    hookBeats: [
      { atSec: 0, text: "Randevu talepleri DM'de mi *kayboluyor?*" },
      { atSec: 2.0, text: "Bak, çözümü burada." },
    ],
    hookDurationSec: 3.8,
    scenes: [
      {
        durationSec: 5.2,
        kind: "demo",
        kicker: "Salon vitrini",
        beats: [
          { atSec: 0, text: "Salonunun havası" },
          { atSec: 2.6, text: "ilk ekranda *görünsün*." },
        ],
        clip: "kuafor-site.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.8,
        kind: "demo",
        kicker: "Randevu talebi",
        beats: [
          { atSec: 0, text: "Hizmeti seçiyor," },
          { atSec: 3.4, text: "talebi *tek dokunuşla* gönderiyor." },
        ],
        clip: "kuafor-talep.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 5.8,
        kind: "presenter",
        beats: [
          { atSec: 0, text: "Bu bir örnek tanıtım." },
          { atSec: 2.8, text: "Salonun için de *hazırlayalım*." },
        ],
      },
    ],
    endDurationSec: 4.2,
    musicFile: "warm-bed.mp3",
    musicStartSec: 1,
    coverFrame: 24,
  },
  {
    id: "ugc-klinik",
    slug: "ugc-klinik",
    kicker: "ButikAI · Örnek tanıtım",
    presenterImage: "presenter-klinik.jpg",
    hookBeats: [
      { atSec: 0, text: "Telefon meşgulken danışan *bekliyor* mu?" },
      { atSec: 2.0, text: "Bir bak, nasıl kolaylaştırırız." },
    ],
    hookDurationSec: 3.8,
    scenes: [
      {
        durationSec: 6.2,
        kind: "demo",
        kicker: "Klinik vitrini",
        beats: [
          { atSec: 0, text: "Sakin bir ilk izlenim," },
          { atSec: 3.0, text: "*net bilgi* tek sayfada." },
        ],
        clip: "klinik-siteler.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.8,
        kind: "demo",
        kicker: "Randevu talebi",
        beats: [
          { atSec: 0, text: "Uygun zaman talebini" },
          { atSec: 3.4, text: "danışan *kendisi* iletiyor." },
        ],
        clip: "randevu-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 5.8,
        kind: "presenter",
        beats: [
          { atSec: 0, text: "Bu bir örnek tanıtım." },
          { atSec: 2.8, text: "Kliniğin için de *hazırlayalım*." },
        ],
      },
    ],
    endDurationSec: 4.2,
    musicFile: "warm-bed.mp3",
    musicStartSec: 2,
    coverFrame: 24,
  },
];

export function ugcTotalFramesOf(spec: UgcSpec): number {
  const totalSec =
    spec.hookDurationSec +
    spec.scenes.reduce((acc, s) => acc + s.durationSec, 0) +
    spec.endDurationSec;
  return Math.round(totalSec * VIDEO_FPS);
}
