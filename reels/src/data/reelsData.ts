import type { ReelSpec } from "../components/ReelTemplate";
import { VIDEO_FPS } from "../theme";

export const REELS: ReelSpec[] = [
  {
    id: "tanitim",
    slug: "tanitim",
    kicker: "ButikAI",
    hook: "İşletmenizin dijital *vitrini* hazır mı?",
    hookDurationSec: 2.0,
    scenes: [
      {
        durationSec: 6.5,
        kicker: "Web Sitesi",
        caption: "İşletmenize özel *mobil* web sitesi.",
        clip: "home-ornekler.mp4",
        startFromSec: 2.0,
      },
      {
        durationSec: 6.5,
        kicker: "WhatsApp Akışı",
        caption: "WhatsApp sorularını *anında* karşılar.",
        clip: "whatsapp-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 5.5,
        kicker: "Talep Akışı",
        caption: "Randevu talepleri *tek akışta* toplanır.",
        clip: "randevu-demo.mp4",
        startFromSec: 0,
      },
    ],
    endDurationSec: 3.5,
    coverFrame: 15,
  },
  {
    id: "klinik-randevu",
    slug: "klinik-randevu",
    kicker: "Klinik & Diş",
    hook: "Telefon meşgulken *randevu* kaçmasın.",
    hookDurationSec: 2.0,
    scenes: [
      {
        durationSec: 6.0,
        kicker: "Kuzey Diş · Sakin İz",
        caption: "Sakin, güven veren *klinik* vitrini.",
        clip: "klinik-siteler.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 7.0,
        kicker: "Randevu Talebi",
        caption: "Danışanlar uygun zaman *talebini* kendileri iletir.",
        clip: "randevu-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 3.5,
        kicker: "Düzenli Özet",
        caption: "Telefonda beklemeden *düzenli* talep.",
        clip: "randevu-demo.mp4",
        startFromSec: 7.0,
      },
    ],
    endDurationSec: 3.5,
    coverFrame: 15,
  },
  {
    id: "kuafor",
    slug: "kuafor",
    kicker: "Kuaför & Güzellik",
    hook: "DM'lerde kaybolan *randevulara* son.",
    hookDurationSec: 2.0,
    scenes: [
      {
        durationSec: 6.5,
        kicker: "İpek & Dal",
        caption: "Salonunuzu yansıtan *mobil* vitrin.",
        clip: "kuafor-site.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 4.5,
        kicker: "Talep Formu",
        caption: "Hizmetini seç, *talebin* hazır.",
        clip: "kuafor-talep.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 3.8,
        kicker: "Düzenli Akış",
        caption: "DM'lerde kaybolmayan *randevu* talepleri.",
        clip: "kuafor-talep.mp4",
        startFromSec: 4.5,
      },
    ],
    endDurationSec: 3.2,
    coverFrame: 15,
  },
  {
    id: "kafe-restoran",
    slug: "kafe-restoran",
    kicker: "Kafe & Restoran",
    hook: "Aynı sorulara her gün *tek tek* yazmayın.",
    hookDurationSec: 2.0,
    scenes: [
      {
        durationSec: 6.0,
        kicker: "Tane Kahve · Lodos Mutfak",
        caption: "Mekânınızı yansıtan *mobil* sayfa.",
        clip: "kafe-restoran-siteler.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 7.5,
        kicker: "WhatsApp Temsilci",
        caption: "Sık sorulara yanıt, *masa talebi* kolayca.",
        clip: "whatsapp-demo.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 3.0,
        kicker: "Kayıt Özeti",
        caption: "Siz misafirlerle ilgilenin, *yanıt* hazır.",
        clip: "whatsapp-demo.mp4",
        startFromSec: 7.5,
      },
    ],
    endDurationSec: 3.5,
    coverFrame: 15,
  },
  {
    id: "pilates",
    slug: "pilates",
    kicker: "Pilates & Stüdyo",
    hook: "Yeni üyeler stüdyonuzu nasıl *tanıyor?*",
    hookDurationSec: 2.0,
    scenes: [
      {
        durationSec: 6.5,
        kicker: "Denge Stüdyo",
        caption: "Stüdyonuzun ritmine *dingin* tasarım.",
        clip: "pilates-site.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 4.5,
        kicker: "Deneme Talebi",
        caption: "Deneme dersi *talebi* tek dokunuşla.",
        clip: "pilates-talep.mp4",
        startFromSec: 0,
      },
      {
        durationSec: 3.8,
        kicker: "Tek Sayfa",
        caption: "Ders programı ve üye *talepleri* bir arada.",
        clip: "pilates-talep.mp4",
        startFromSec: 4.5,
      },
    ],
    endDurationSec: 3.2,
    coverFrame: 15,
  },
];

export function totalFramesOf(spec: ReelSpec): number {
  const totalSec =
    spec.hookDurationSec +
    spec.scenes.reduce((acc, s) => acc + s.durationSec, 0) +
    spec.endDurationSec;
  return Math.round(totalSec * VIDEO_FPS);
}
