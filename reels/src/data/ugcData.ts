import type { UgcSpec } from "../components/UgcTemplate";
import { VIDEO_FPS } from "../theme";

/**
 * UGC tarzı reklamlar (kısa, konuşma diline yakın, sunucu anlatımı).
 * Sunucu görselleri yapay zekâ ile üretilmiş simülasyonlardır; gerçek müşteri
 * yorumu değildir. Her karede "Örnek tanıtım" etiketi ve alt bilgi bulunur.
 * Seslendirme: reels/scripts/generate_voiceover.py (UGC_SCRIPTS).
 */
export const UGC_REELS: UgcSpec[] = [
  {
    id: "ugc-kafe",
    slug: "ugc-kafe",
    kicker: "ButikAI · Örnek tanıtım",
    presenterImage: "presenter-kafe.jpg",
    hook: "Kafenin menüsü hâlâ *DM'de* mi?",
    hookDurationSec: 3.6,
    scenes: [
      {
        durationSec: 6.0,
        kind: "demo",
        kicker: "Kafe vitrini",
        caption: "Atmosfer, fotoğraflı menü: hepsi *tek sayfada*.",
        clip: "kafe-restoran-siteler.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.6,
        kind: "demo",
        kicker: "WhatsApp akışı",
        caption: "Masa talebi *tek dokunuşla* yazılıyor.",
        clip: "whatsapp-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.0,
        kind: "presenter",
        caption: "Bu bir örnek tanıtım. Senin kafen için de *hazırlayalım*.",
      },
    ],
    endDurationSec: 4.2,
    coverFrame: 24,
  },
  {
    id: "ugc-kuafor",
    slug: "ugc-kuafor",
    kicker: "ButikAI · Örnek tanıtım",
    presenterImage: "presenter-kuafor.jpg",
    hook: "Randevu talepleri DM'de mi *kayboluyor?*",
    hookDurationSec: 3.8,
    scenes: [
      {
        durationSec: 5.2,
        kind: "demo",
        kicker: "Salon vitrini",
        caption: "Salonunun havası ilk ekranda *görünsün*.",
        clip: "kuafor-site.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.8,
        kind: "demo",
        kicker: "Randevu talebi",
        caption: "Hizmeti seçiyor, talebi *tek dokunuşla* gönderiyor.",
        clip: "kuafor-talep.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 5.8,
        kind: "presenter",
        caption: "Bu bir örnek tanıtım. Salonun için de *hazırlayalım*.",
      },
    ],
    endDurationSec: 4.2,
    coverFrame: 24,
  },
  {
    id: "ugc-klinik",
    slug: "ugc-klinik",
    kicker: "ButikAI · Örnek tanıtım",
    presenterImage: "presenter-klinik.jpg",
    hook: "Telefon meşgulken danışan *bekliyor* mu?",
    hookDurationSec: 3.8,
    scenes: [
      {
        durationSec: 6.2,
        kind: "demo",
        kicker: "Klinik vitrini",
        caption: "Sakin bir ilk izlenim, *net bilgi*.",
        clip: "klinik-siteler.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 6.8,
        kind: "demo",
        kicker: "Randevu talebi",
        caption: "Uygun zaman talebini *kendisi* iletiyor.",
        clip: "randevu-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 5.8,
        kind: "presenter",
        caption: "Bu bir örnek tanıtım. Kliniğin için de *hazırlayalım*.",
      },
    ],
    endDurationSec: 4.2,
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
