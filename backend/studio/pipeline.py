"""Video projesi durum makinesi ve üretim adımları.

draft -> queued -> voicing -> rendering -> review -> approved -> uploading -> uploaded
Her aşamada hata 'failed' olur; patron reddederse 'rejected'. Yükleme yalnız patron onayıyla başlar.
"""
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import httpx
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.models import StudioChannel, VideoProject
from backend.studio import youtube

REPO = Path(__file__).resolve().parents[2]
ENGINE_DIR = REPO / "studio_engine"
EDITABLE = {"draft", "failed", "rejected", "review"}
RESUMABLE = {"voicing", "rendering"}
MAX_ATTEMPTS = 3
STEP_TIMEOUT = 4 * 3600
# Marka ve oyun adları görsellerde ve seslendirmede geçmez; yalnız başlıkta serbesttir.
BLOCKED_TERMS = ("roblox", "gta", "grand theft auto", "rockstar games", "minecraft", "fortnite")

Runner = Callable[[Sequence[str], Path], str]


class StudioError(ValueError):
    pass


def workspace() -> Path:
    return Path(os.environ.get("STUDIO_WORKSPACE", "/data/studio"))


def project_dir(project: VideoProject) -> Path:
    return workspace() / str(project.company_id) / str(project.id)


def _strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def blocked_terms(*values: object) -> list[str]:
    text = " ".join(s for value in values for s in _strings(value)).lower()
    return sorted({term for term in BLOCKED_TERMS if re.search(rf"\b{re.escape(term)}\b", text)})


def validate_story(story: object) -> dict[str, object]:
    if not isinstance(story, dict):
        raise StudioError("story.json bir nesne olmalı")
    shots = story.get("shots")
    if not isinstance(shots, list) or not shots or not all(isinstance(s, dict) for s in shots):
        raise StudioError("story.json en az bir sahne (shots) içermeli")
    if len(shots) > 400:
        raise StudioError("En fazla 400 sahne")
    cast = story.get("cast", {})
    if not isinstance(cast, (dict, list)):
        raise StudioError("cast bir nesne veya liste olmalı")
    return story


def check_content(script: str, story: object | None) -> None:
    hits = blocked_terms(script, story)
    if hits:
        raise StudioError("Marka/oyun adı yalnız başlıkta geçebilir; senaryo ve görsellerden çıkarın: "
                          + ", ".join(hits))


def append_log(project: VideoProject, line: str) -> None:
    project.log = (project.log + "\n" + line).strip()[-3900:]


def default_runner(command: Sequence[str], cwd: Path) -> str:
    result = subprocess.run(list(command), cwd=cwd, capture_output=True, text=True, timeout=STEP_TIMEOUT,
                            env={**os.environ, "PYTHONPATH": str(REPO)})
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        raise StudioError(f"{' '.join(command[2:4])} başarısız: {output[-600:]}")
    return output


def claim(db: Session) -> VideoProject | None:
    """Sıradaki işi kilitler: önce onaylı yüklemeler, sonra üretim kuyruğu."""
    for status in ("approved", "queued"):
        project = db.scalar(select(VideoProject).where(VideoProject.status == status)
                            .order_by(VideoProject.id).limit(1).with_for_update(skip_locked=True))
        if project is not None:
            return project
    return None


def recover(db: Session) -> int:
    """Çöken worker'ın yarım bıraktığı üretimleri kuyruğa geri koyar (render önbelleği kaldığı yerden sürer)."""
    stuck = db.execute(update(VideoProject).where(VideoProject.status.in_(RESUMABLE),
                                                  VideoProject.attempts < MAX_ATTEMPTS)
                       .values(status="queued"))
    failed = db.execute(update(VideoProject).where(VideoProject.status.in_(RESUMABLE),
                                                   VideoProject.attempts >= MAX_ATTEMPTS)
                        .values(status="failed"))
    db.execute(update(VideoProject).where(VideoProject.status == "uploading").values(status="failed"))
    return int(stuck.rowcount or 0) + int(failed.rowcount or 0)  # type: ignore[attr-defined]


def produce(db: Session, project: VideoProject, run: Runner = default_runner, resolution: str = "1080") -> None:
    channel = db.get_one(StudioChannel, project.channel_id)
    folder = project_dir(project)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "script.txt").write_text(project.script, encoding="utf-8")
    (folder / "story.json").write_text(json.dumps({**(project.story or {}), "title": project.title},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    voices = os.environ.get("STUDIO_VOICES", "/data/voices")
    py = sys.executable
    project.attempts += 1
    project.status = "voicing"
    db.commit()
    append_log(project, run([py, "-m", "backend.studio.tts_cli", str(folder), channel.voice, voices], REPO)[-400:])
    project.status = "rendering"
    db.commit()
    res = [] if resolution == "1080" else ["--res", resolution]
    for step in ("plan", "render", "audio"):
        append_log(project, run([py, "-m", "engine", step, str(folder), *res], ENGINE_DIR)[-500:])
        db.commit()
    run([py, "-m", "engine", "final", str(folder), *res, "--title", f"video-{project.id}"], ENGINE_DIR)
    videos = sorted((folder / "out").glob("*.mp4"))
    if not videos:
        raise StudioError("Render bitti ama MP4 bulunamadı")
    project.output_file = str(videos[-1].relative_to(workspace()))
    if youtube.auto_upload_enabled() and youtube.credentials(channel.slug) is not None:
        project.status = "approved"
        append_log(project, "Otomatik yükleme: patron izni (YOUTUBE_AUTO_UPLOAD=1), private gidecek")
    else:
        project.status = "review"
    db.commit()


def publish(db: Session, project: VideoProject, client: httpx.Client) -> None:
    channel = db.get_one(StudioChannel, project.channel_id)
    if not youtube.upload_enabled():
        raise StudioError("YouTube yüklemesi kapalı (YOUTUBE_UPLOAD_ENABLED=1 değil)")
    creds = youtube.credentials(channel.slug)
    if creds is None:
        raise StudioError(f"{channel.slug} kanalı için YouTube OAuth bilgileri eksik")
    if not project.output_file:
        raise StudioError("Yüklenecek video yok")
    project.status = "uploading"
    db.commit()
    project.youtube_video_id = youtube.upload(client, creds, workspace() / project.output_file, project.title,
                                              project.description, channel.language)
    project.status = "uploaded"
    append_log(project, f"YouTube'a private yüklendi: {project.youtube_video_id}")
    db.commit()


def run_once(db: Session, run: Runner = default_runner, client: httpx.Client | None = None) -> int | None:
    project = claim(db)
    if project is None:
        db.rollback()
        return None
    try:
        if project.status == "approved":
            with client or httpx.Client(timeout=120) as http:
                publish(db, project, http)
        else:
            produce(db, project, run, os.environ.get("STUDIO_RESOLUTION", "1080"))
    except (StudioError, youtube.UploadError, OSError, subprocess.SubprocessError, httpx.HTTPError) as error:
        db.rollback()
        project = db.get_one(VideoProject, project.id)
        project.status = "failed"
        append_log(project, f"HATA: {error}"[:800])
        db.commit()
    return project.id
