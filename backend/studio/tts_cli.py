"""Proje klasöründeki script.txt'yi seslendirir: voice.wav ve timing.json yazar.

Kullanım: python -m backend.studio.tts_cli <proje> <ses_modeli|gemini> <ses_klasörü>
`gemini` çok sesli Gemini TTS'i seçer (GEMINI_API_KEY gerekir); diğer değerler Piper modelidir.
Satır başındaki `Kid:` gibi etiketler konuşmacıyı seçer; Piper bunları yalnız temizler.
Yalnız stüdyo imajında çalışır (piper-tts ve motorun bağımlılıkları orada kurulu).
"""
import io
import json
import sys
import wave
from pathlib import Path

from backend.studio import gemini_tts
from backend.studio.voice import GAP_SECONDS, LEAD_SECONDS, Clip, build_timing

ENGINE_DIR = Path(__file__).resolve().parents[2] / "studio_engine"


def load_voice(model: str, data_dir: Path):  # type: ignore[no-untyped-def]
    try:
        from piper_tts import PiperVoice  # type: ignore[import-not-found]  # piper1-gpl yeni paket adı
    except ImportError:
        from piper import PiperVoice  # type: ignore[no-redef,import-not-found]
    path = Path(model) if model.endswith(".onnx") else data_dir / f"{model}.onnx"
    if not path.is_file():
        raise SystemExit(f"Ses modeli bulunamadı: {path}")
    return PiperVoice.load(str(path))


def synthesize(voice, text: str) -> tuple[bytes, int]:  # type: ignore[no-untyped-def]
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    buffer.seek(0)
    with wave.open(buffer, "rb") as wav_file:
        return wav_file.readframes(wav_file.getnframes()), wav_file.getframerate()


def _piper(lines: list[gemini_tts.Line], model: str, data_dir: Path) -> tuple[list[bytes], int]:
    voice = load_voice(model, data_dir)
    frames: list[bytes] = []
    rate = 0
    for line in lines:
        pcm, rate = synthesize(voice, line.text)
        frames.append(pcm)
    return frames, rate


def _gemini(lines: list[gemini_tts.Line]) -> tuple[list[bytes], int]:
    key, model = gemini_tts.settings()
    with gemini_tts.client() as http:
        frames = [gemini_tts.trim_silence(gemini_tts.synthesize(http, line, key, model)) for line in lines]
    return frames, gemini_tts.SAMPLE_RATE


def main(project: Path, model: str, data_dir: Path) -> None:
    sys.path.insert(0, str(ENGINE_DIR))
    from engine.timing import sentences  # type: ignore[import-not-found]  # motorun cümle bölücüsü: story.json numaraları bununla eşleşir

    lines = gemini_tts.split_speakers((project / "script.txt").read_text(encoding="utf-8"), sentences)
    if model == "gemini":
        frames, rate = _gemini(lines)
    else:
        frames, rate = _piper(lines, model, data_dir)
    clips = [Clip(line.text, len(pcm) / 2 / rate) for line, pcm in zip(lines, frames)]
    silence = lambda seconds: b"\x00\x00" * int(seconds * rate)  # noqa: E731
    with wave.open(str(project / "voice.wav"), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(silence(LEAD_SECONDS))
        for index, pcm in enumerate(frames):
            out.writeframes(pcm)
            if index < len(frames) - 1:
                out.writeframes(silence(GAP_SECONDS))
        out.writeframes(silence(LEAD_SECONDS))
    timing = build_timing(clips)
    (project / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"seslendirildi: {len(clips)} cümle, {timing['duration']} sn")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
