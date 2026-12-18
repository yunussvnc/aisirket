import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend.api import create_app
from backend.models import Department, Employee, StudioChannel, VideoProject
from backend.seed import seed
from backend.studio import youtube
from backend.studio.pipeline import blocked_terms, recover, run_once
from backend.studio.voice import Clip, build_timing, normalize

SCRIPT = "Bir gün blok şehirde yeni bir kahraman uyandı. Herkes ona şaşkınlıkla baktı!"
STORY = {"cast": {"kahraman": {"color": "sky"}}, "shots": [{"kind": "wide", "set": "street", "s": [0, 1]}]}
YT_ENV = {"YOUTUBE_UPLOAD_ENABLED": "1", "YOUTUBE_LOCAL_CLIENT_ID": "id",
          "YOUTUBE_LOCAL_CLIENT_SECRET": "secret", "YOUTUBE_LOCAL_REFRESH_TOKEN": "refresh"}


def test_normalize_keeps_turkish_letters():
    assert normalize("Şaşkınlıkla,") == "şaşkınlıkla"
    assert normalize("İSTANBUL") == "istanbul"
    assert normalize("IŞIK") == "ışık"
    assert normalize("don't!") == "don't"
    assert normalize("—") == ""


def test_build_timing_places_sentences_and_words():
    timing = build_timing([Clip("Merhaba dünya.", 1.0), Clip("İkinci cümle burada.", 2.0)], gap=0.5, lead=0.3)
    first, second = timing["sentences"]
    assert timing["method"] == "tts" and timing["matched"] == 1.0
    assert first["end"] == 1.3 and second["start"] == pytest.approx(1.74)
    assert second["end"] == 3.8 and timing["duration"] == 4.1
    assert [w["n"] for w in second["words"]] == ["ikinci", "cümle", "burada"]
    assert first["words"][0]["t"] == 0.3
    times = [w["t"] for s in timing["sentences"] for w in s["words"]]
    assert times == sorted(times)
    with pytest.raises(ValueError):
        build_timing([])
    with pytest.raises(ValueError):
        build_timing([Clip("Boş.", 0)])


def test_blocked_terms_scan_script_and_story():
    assert blocked_terms("Roblox şehrinde bir gün", {"shots": [{"labels": [{"text": "GTA tarzı"}]}]}) == ["gta", "roblox"]
    assert blocked_terms("Blok şehirde bir gün", STORY) == []
    assert blocked_terms("gtalık", None) == []


def test_youtube_upload_is_private_and_resumable(tmp_path):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x" * 10)
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "token"})
        if request.method == "POST":
            return httpx.Response(200, headers={"Location": "https://upload.example/session"})
        return httpx.Response(201, json={"id": "abc123"})

    creds = youtube.credentials("local", YT_ENV)
    assert creds is not None and youtube.credentials("foreign", YT_ENV) is None
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert youtube.upload(client, creds, video, "Başlık", "Açıklama", "tr") == "abc123"
    start = json.loads(seen[1].content)
    assert start["status"] == {"privacyStatus": "private"}
    assert seen[1].headers["X-Upload-Content-Length"] == "10"
    assert seen[2].headers["Content-Range"] == "bytes 0-9/10"
    assert seen[2].headers["Authorization"] == "Bearer token"


def fake_runner(calls: list[list[str]]):
    def run(command, cwd):
        step = command[3] if command[2] == "engine" else command[2]
        calls.append([step, *command[3:]])
        folder = Path(command[4] if command[2] == "engine" else command[3])
        if step == "final":
            (folder / "out").mkdir(exist_ok=True)
            (folder / "out" / "video.mp4").write_bytes(b"mp4")
        return f"{command[2]} ok"
    return run


def test_studio_department_and_full_flow(database, tmp_path, monkeypatch):
    monkeypatch.setenv("STUDIO_WORKSPACE", str(tmp_path))
    for key in (*YT_ENV, "YOUTUBE_AUTO_UPLOAD"):
        monkeypatch.delenv(key, raising=False)
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with Session(engine) as db:
        department = db.scalar(select(Department).where(Department.name == "Animasyon Stüdyosu"))
        assert department is not None
        assert db.scalar(select(func.count()).select_from(Employee)
                         .where(Employee.department_id == department.id)) == 4
        assert {row.slug: row.language for row in db.scalars(select(StudioChannel))} == {"foreign": "en", "local": "tr"}
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.get("/api/studio/projects").status_code == 401
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        channels = client.get("/api/studio/channels").json()
        assert [c["upload_enabled"] for c in channels] == [False, False]
        bad = client.post("/api/studio/projects", json={"channel": "local", "title": "Deneme",
                                                         "script": "Roblox şehrinde yeni bir gün başladı."})
        assert bad.status_code == 422 and "roblox" in bad.json()["detail"]
        created = client.post("/api/studio/projects", json={
            "channel": "local", "title": "Roblox ama blok şehir: 1. bölüm", "script": SCRIPT})
        assert created.status_code == 201
        pid = created.json()["id"]
        assert client.post(f"/api/studio/projects/{pid}/produce").status_code == 422
        assert client.put(f"/api/studio/projects/{pid}", json={"story": STORY}).status_code == 200
        assert client.post(f"/api/studio/projects/{pid}/produce").json() == {"status": "queued"}
        assert client.put(f"/api/studio/projects/{pid}", json={"title": "Yeni"}).status_code == 409

        calls: list[list[str]] = []
        with Session(engine) as db:
            assert run_once(db, fake_runner(calls)) == pid
        assert [c[0] for c in calls] == ["backend.studio.tts_cli", "plan", "render", "audio", "final"]
        assert calls[0][-2] == "tr_TR-dfki-medium"
        folder = tmp_path / "1" / str(pid)
        assert (folder / "script.txt").read_text(encoding="utf-8") == SCRIPT
        assert json.loads((folder / "story.json").read_text(encoding="utf-8"))["title"] == "Roblox ama blok şehir: 1. bölüm"
        detail = client.get(f"/api/studio/projects/{pid}").json()
        assert detail["status"] == "review" and detail["video_ready"]
        assert client.get(f"/api/studio/projects/{pid}/video").content == b"mp4"

        refused = client.post(f"/api/studio/projects/{pid}/decision", json={"decision": "approve_upload"})
        assert refused.status_code == 409
        for key, value in YT_ENV.items():
            monkeypatch.setenv(key, value)
        approved = client.post(f"/api/studio/projects/{pid}/decision", json={"decision": "approve_upload"})
        assert approved.json() == {"status": "approved"}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.host == "oauth2.googleapis.com":
                return httpx.Response(200, json={"access_token": "t"})
            if request.method == "POST":
                return httpx.Response(200, headers={"Location": "https://upload.example/s"})
            return httpx.Response(200, json={"id": "yt42"})

        with Session(engine) as db:
            assert run_once(db, fake_runner([]), httpx.Client(transport=httpx.MockTransport(handler))) == pid
        detail = client.get(f"/api/studio/projects/{pid}").json()
        assert detail["status"] == "uploaded" and detail["youtube_video_id"] == "yt42"
        assert "Patron kararı" in detail["log"]

        monkeypatch.setenv("YOUTUBE_AUTO_UPLOAD", "1")  # patron otomatik yüklemeye izin verdi
        auto = client.post("/api/studio/projects", json={
            "channel": "local", "title": "Blok şehir: 2. bölüm", "script": SCRIPT, "story": STORY}).json()["id"]
        assert client.post(f"/api/studio/projects/{auto}/produce").json() == {"status": "queued"}
        with Session(engine) as db:
            assert run_once(db, fake_runner([])) == auto
        detail = client.get(f"/api/studio/projects/{auto}").json()
        assert detail["status"] == "approved" and "Otomatik yükleme" in detail["log"]
    engine.dispose()


def test_studio_failure_recovery_and_isolation(database, tmp_path, monkeypatch):
    monkeypatch.setenv("STUDIO_WORKSPACE", str(tmp_path))
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        channel = db.scalar(select(StudioChannel).where(StudioChannel.slug == "foreign"))
        assert channel is not None
        db.add_all([
            VideoProject(company_id=channel.company_id, channel_id=channel.id, title="Stuck", script=SCRIPT,
                         story=STORY, status="rendering", attempts=1, log=""),
            VideoProject(company_id=channel.company_id, channel_id=channel.id, title="Dead", script=SCRIPT,
                         story=STORY, status="voicing", attempts=3, log=""),
        ])
    with Session(engine) as db:
        assert recover(db) == 2
        db.commit()
        assert [p.status for p in db.scalars(select(VideoProject).order_by(VideoProject.id))] == ["queued", "failed"]

    def broken(command, cwd):
        raise OSError("piper yok")

    with Session(engine) as db:
        pid = run_once(db, broken)
        project = db.get_one(VideoProject, pid)
        assert project.status == "failed" and "piper yok" in project.log
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        assert client.get("/api/studio/projects/9999").status_code == 404
        assert client.get(f"/api/studio/projects/{pid}/video").status_code == 404
        assert client.post(f"/api/studio/projects/{pid}/produce").json() == {"status": "queued"}
    engine.dispose()


def test_migration_adds_studio_to_existing_company(database):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    config = Config("alembic.ini")
    command.downgrade(config, "0026")
    engine = create_engine(database)
    with engine.begin() as db:
        company = db.execute(text("INSERT INTO companies (name) VALUES ('Eski') RETURNING id")).scalar_one()
        for number in range(1, 26):
            db.execute(text("INSERT INTO employees (company_id, number, name, role, active) "
                            "VALUES (:c, :n, 'x', 'y', false)"), {"c": company, "n": f"AI-{number:03}"})
    command.upgrade(config, "head")
    with engine.connect() as db:
        rows = db.execute(text(
            "SELECT e.number, e.name, e.manager_id IS NOT NULL FROM employees e JOIN departments d "
            "ON d.id = e.department_id WHERE d.name = 'Animasyon Stüdyosu' ORDER BY e.number")).all()
        assert [tuple(r) for r in rows] == [("AI-026", "Nil", True), ("AI-027", "Tuna", True),
                                            ("AI-028", "Lara", True), ("AI-029", "Efe", True)]
        assert db.execute(text("SELECT count(*) FROM studio_channels")).scalar_one() == 2
    command.downgrade(config, "0026")
    with engine.connect() as db:
        assert db.execute(text("SELECT count(*) FROM employees")).scalar_one() == 25
    command.upgrade(config, "head")
    engine.dispose()
