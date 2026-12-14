"""Build a 4-frame contact sheet + native footer crop from a rendered UGC reel.

Usage: python qa_sheet.py <video.mp4> <output-dir>
Checks above the sheet (legibility, clipping, honest label) still require a human/vision pass.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys

FRAMES = "24,180,600,760"


def run(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def main(video: pathlib.Path, out_dir: pathlib.Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = out_dir / f"{video.stem}-sheet.jpg"
    footer = out_dir / f"{video.stem}-footer.png"
    select = "+".join(f"eq(n\\,{f})" for f in FRAMES.split(","))
    run(
        "-i", str(video),
        "-vf", f"select='{select}',scale=360:640,tile=4x1",
        "-frames:v", "1", str(sheet),
    )
    run(
        "-i", str(video),
        "-vf", "select='eq(n\\,24)',crop=1080:160:0:1350",
        "-frames:v", "1", str(footer),
    )
    info = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size:stream=codec_name,width,height",
            "-of", "default=nw=1", str(video),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    print(info.stdout.strip())
    print(f"SHEET {sheet}")
    print(f"FOOTER {footer}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python qa_sheet.py <video.mp4> <output-dir>")
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
