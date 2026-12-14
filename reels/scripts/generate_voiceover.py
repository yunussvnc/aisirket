"""Generate natural Turkish neural voiceovers synced to each Reel's scene timeline.

Uses Microsoft Azure Neural Turkish voice (tr-TR-EmelNeural) via edge-tts + ffmpeg
for exact scene-start alignment and broadcast-clean loudness normalization (-16 LUFS).
Outputs: reels/public/audio/<slug>.mp3 (gitignored).
"""
from __future__ import annotations

import asyncio
import pathlib
import subprocess
import tempfile

import edge_tts

VOICE = "tr-TR-EmelNeural"
RATE = "+3%"
PITCH = "+0Hz"

REELS_DIR = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = REELS_DIR / "public" / "audio"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# (slug, total_duration_sec, list of (start_sec, spoken_turkish_text))
# Natural, calm, warm Turkish narration aligned to each scene — zero forbidden terms.
SCRIPTS: list[tuple[str, float, list[tuple[float, str]]]] = [
    (
        "tanitim",
        24.0,
        [
            (0.1, "İşletmenizin dijital vitrini hazır mı?"),
            (2.2, "Butik Ey Ay ile işletmenize özel, mobil uyumlu bir web sitesi."),
            (8.7, "WhatsApp'tan gelen sık soruları anında karşılar."),
            (15.2, "Randevu talepleri tek akışta düzenli biçimde toplanır."),
            (20.6, "Örnek sitenizi görmek için DM'den DEMO yazın."),
        ],
    ),
    (
        "klinik-randevu",
        22.0,
        [
            (0.1, "Telefon meşgulken randevu kaçmasın."),
            (2.2, "Kliniğiniz için sakin ve güven veren bir dijital vitrin."),
            (8.2, "Danışanlar uygun zaman talebini kendileri iletir."),
            (15.1, "Telefonda beklemeden, düzenli randevu talepleri önünüzde toplanır."),
            (18.6, "Örnek sitenizi görmek için DM'den DEMO yazın."),
        ],
    ),
    (
        "kuafor",
        20.0,
        [
            (0.1, "DM'lerde kaybolan randevulara son."),
            (2.2, "Salonunuzun tarzını yansıtan sade bir mobil vitrin."),
            (8.6, "Hizmetini seç, talebin hazır."),
            (13.2, "Tüm randevu talepleri tek sayfada düzenli kalsın."),
            (16.9, "Örnek sitenizi görmek için DM'den DEMO yazın."),
        ],
    ),
    (
        "kafe-restoran",
        22.0,
        [
            (0.1, "Aynı sorulara her gün tek tek yazmayın."),
            (2.2, "Mekânınızın tadını yansıtan sıcak bir mobil sayfa."),
            (8.2, "Sık sorulara anında yanıt, masa talebi kolayca iletilir."),
            (15.6, "Siz misafirlerinizle ilgilenin, ilk yanıt hazır."),
            (18.6, "Örnek sitenizi görmek için DM'den DEMO yazın."),
        ],
    ),
    (
        "pilates",
        20.0,
        [
            (0.1, "Yeni üyeler stüdyonuzu nasıl tanıyor?"),
            (2.2, "Stüdyonuzun ritmine uygun dingin bir tasarım."),
            (8.6, "Deneme dersi talebi tek dokunuşla hazırlanır."),
            (13.2, "Ders programı ve yeni üye talepleri tek sayfada buluşur."),
            (16.9, "Örnek sitenizi görmek için DM'den DEMO yazın."),
        ],
    ),
]


# UGC tarzı reklamlar: kısa, konuşma diline yakın, birinci tekil anlatım.
# "Gerçek müşteri yorumu" değildir; videoda "örnek tanıtım / yapay zekâ" etiketi taşır.
# (slug, total_duration_sec, rate, list of (start_sec, spoken_turkish_text))
UGC_SCRIPTS: list[tuple[str, float, str, list[tuple[float, str]]]] = [
    (
        "ugc-kafe",
        26.4,
        "+8%",
        [
            (0.15, "Kafenin menüsü hâlâ DM'de mi?"),
            (3.75, "Kafenin atmosferi, fotoğraflı menü: hepsi tek sayfada."),
            (9.75, "Masa ayırtmak isteyen tek dokunuşla yazıyor; sorular anında yanıtlanıyor."),
            (16.35, "Bu bir örnek tanıtım. Senin kafen için de hazırlayabiliriz."),
            (22.45, "Örnek siteni görmek için DM'den DEMO yazın."),
        ],
    ),
    (
        "ugc-kuafor",
        25.8,
        "+8%",
        [
            (0.15, "Randevu talepleri DM'de mi kayboluyor?"),
            (3.95, "Salonunun havası ilk ekranda görünsün."),
            (9.15, "Hizmetini seçiyor, uygun zamanı yazıyor; talebi tek dokunuşla sana düşüyor."),
            (15.95, "Bu bir örnek tanıtım. Salonun için de hazırlayabiliriz."),
            (21.85, "Örnek siteni görmek için DM'den DEMO yazın."),
        ],
    ),
    (
        "ugc-klinik",
        26.8,
        "+8%",
        [
            (0.15, "Telefon meşgulken danışan bekliyor mu?"),
            (3.95, "Sakin bir ilk izlenim: branşlar, hekimler ve net bilgi tek sayfada."),
            (10.15, "Danışan uygun zaman talebini kendisi iletiyor; talepler düzenli önüne düşüyor."),
            (16.95, "Bu bir örnek tanıtım. Kliniğin için de hazırlayabiliriz."),
            (22.85, "Örnek siteni görmek için DM'den DEMO yazın."),
        ],
    ),
]


async def synth_segment(text: str, out_path: pathlib.Path, rate: str = RATE) -> None:
    communicate = edge_tts.Communicate(text, voice=VOICE, rate=rate, pitch=PITCH)
    await communicate.save(str(out_path))


async def build_reel_audio(
    slug: str, total_sec: float, segments: list[tuple[float, str]], rate: str = RATE
) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        seg_files: list[tuple[int, pathlib.Path]] = []
        for idx, (start_sec, text) in enumerate(segments):
            seg_path = tmp_dir / f"seg_{idx}.mp3"
            await synth_segment(text, seg_path, rate=rate)
            seg_files.append((int(round(start_sec * 1000)), seg_path))

        out_path = OUT_DIR / f"{slug}.mp3"
        cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={total_sec:.2f}"]
        for _, p in seg_files:
            cmd += ["-i", str(p)]

        filter_parts = []
        mix_inputs = ["[0:a]"]
        for i, (delay_ms, _) in enumerate(seg_files, start=1):
            filter_parts.append(
                f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms}[a{i}]"
            )
            mix_inputs.append(f"[a{i}]")

        n_inputs = len(mix_inputs)
        filter_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={n_inputs}:duration=first:normalize=0,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11[out]"
        )
        cmd += [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[out]",
            "-t",
            f"{total_sec:.2f}",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(out_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        size_kb = out_path.stat().st_size / 1024
        print(f"VOICEOVER {out_path.name} | {total_sec:.1f}s | {len(segments)} segments | {size_kb:.0f} KB")


async def main() -> None:
    for slug, total_sec, segments in SCRIPTS:
        await build_reel_audio(slug, total_sec, segments)
    for slug, total_sec, rate, segments in UGC_SCRIPTS:
        await build_reel_audio(slug, total_sec, segments, rate=rate)
    print(f"All {len(SCRIPTS) + len(UGC_SCRIPTS)} Turkish neural voiceovers generated.")


if __name__ == "__main__":
    asyncio.run(main())
