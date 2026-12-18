"""Yerel TTS seslendirmesinden motorun timing.json dosyasını üretir.

Her cümle ayrı sentezlendiği için cümle sınırları kesin bilinir; ASR modeline gerek kalmaz
(motorun Parakeet modeli yalnız İngilizce tanır, Türkçe seslendirmede işe yaramaz).
Kelime zamanları cümle içinde harf sayısıyla orantılı dağıtılır.
"""
import re
from collections.abc import Sequence
from dataclasses import dataclass

GAP_SECONDS = 0.45
LEAD_SECONDS = 0.3
_WORD = re.compile(r"[^\w']+|_")


@dataclass(frozen=True)
class Clip:
    text: str
    seconds: float


def normalize(word: str) -> str:
    """Motorun yamalı norm() fonksiyonuyla aynı sonucu verir (Türkçe harfler korunur)."""
    if re.search(r"[çğışöüÇĞİŞÖÜ]", word):
        word = word.replace("İ", "i").replace("I", "ı")
    return _WORD.sub("", word.lower().replace("’", "'")).strip("'")


def build_timing(clips: Sequence[Clip], gap: float = GAP_SECONDS, lead: float = LEAD_SECONDS) -> dict[str, object]:
    """Ardışık cümle kliplerinden (aralarında `gap` sessizlik) motorun beklediği zamanlamayı kurar."""
    if not clips:
        raise ValueError("Seslendirilecek cümle yok")
    out: list[dict[str, object]] = []
    t = lead
    for index, clip in enumerate(clips):
        if clip.seconds <= 0:
            raise ValueError(f"{index}. cümlenin sesi boş")
        words = [w for w in clip.text.split() if normalize(w)]
        weights = [len(normalize(w)) + 1 for w in words]
        total = sum(weights) or 1
        acc = 0
        timed = []
        for word, weight in zip(words, weights):
            timed.append({"w": word, "n": normalize(word), "t": round(t + clip.seconds * acc / total, 3)})
            acc += weight
        out.append({"i": index, "text": clip.text, "start": round(max(0.0, t - 0.06), 3),
                    "end": round(t + clip.seconds, 3), "words": timed})
        t += clip.seconds + (gap if index < len(clips) - 1 else 0)
    return {"duration": round(t + lead, 3), "method": "tts", "matched": 1.0, "sentences": out}
