"""Animasyon Stüdyosu: 2D çizgi film üretimi (senaryo -> yerel TTS -> render -> patron onayı -> YouTube)."""

DEPARTMENT_NAME = "Animasyon Stüdyosu"
DEPARTMENT = (
    DEPARTMENT_NAME, "Nil", (
        ("Tuna", "Senarist ve hikâye editörü"),
        ("Lara", "Storyboard ve karakter tasarımcısı"),
        ("Efe", "Render ve ses mühendisi"),
    ),
)

# slug -> (ad, dil, Piper sesi, seri kuralı)
CHANNELS: dict[str, tuple[str, str, str, str]] = {
    "foreign": (
        "Yabancı kanal: İngilizce çizgi film serisi", "en", "en_US-lessac-medium",
        "Original English-language cartoon series. Original characters and settings only; "
        "no existing show's characters, names, logos or episodes.",
    ),
    "local": (
        "Yerli kanal: oyun esinli çizgi filmler", "tr", "tr_TR-dfki-medium",
        "Blok kafalı sandbox ve açık dünya şehir oyunlarından esinlenen orijinal karakterler. "
        "Oyun logosu, oyun karakteri ve marka görseli yok; oyun adı yalnız başlıkta geçebilir.",
    ),
}
