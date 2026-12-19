"""Animasyon Stüdyosu panel uçları. Her değişiklik patron oturumu ister; yükleme ayrıca açık onay ister."""
from typing import Annotated, Any, Literal, Self

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import StudioChannel, User, VideoProject
from backend.studio import assistant, youtube
from backend.studio.pipeline import EDITABLE, StudioError, append_log, check_content, validate_story, workspace


class ProjectInput(BaseModel):
    channel: Literal["foreign", "local"]
    title: str = Field(min_length=3, max_length=100, pattern=r"\S")
    description: str = Field(default="", max_length=5000)
    script: str = Field(min_length=20, max_length=40000)
    story: dict[str, Any] | None = None


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=100, pattern=r"\S")
    description: str | None = Field(default=None, max_length=5000)
    script: str | None = Field(default=None, min_length=20, max_length=40000)
    story: dict[str, Any] | None = None


class Decision(BaseModel):
    decision: Literal["approve_upload", "reject"]


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=30000, pattern=r"\S")


class AssistantChatInput(BaseModel):
    channel: Literal["foreign", "local"]
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def check_last_user(self) -> Self:
        if self.messages[-1].role != "user":
            raise ValueError("Son mesaj kullanıcı (user) rolünde olmalı")
        return self


def summary(row: VideoProject, channel: StudioChannel) -> dict[str, object]:
    return {
        "id": row.id, "channel": channel.slug, "channel_name": channel.name, "title": row.title,
        "status": row.status, "has_story": row.story is not None, "attempts": row.attempts,
        "log": row.log[-1500:], "video_ready": bool(row.output_file), "youtube_video_id": row.youtube_video_id,
    }


def register(app: FastAPI, get_db: Any, current_user: Any) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def owned(db: Session, user: User, project_id: int, lock: bool = False) -> tuple[VideoProject, StudioChannel]:
        query = select(VideoProject).where(VideoProject.id == project_id, VideoProject.company_id == user.company_id)
        row = db.scalar(query.with_for_update() if lock else query)
        if row is None:
            raise HTTPException(404, "Video projesi bulunamadı")
        return row, db.get_one(StudioChannel, row.channel_id)

    def checked(script: str, story: dict[str, Any] | None) -> dict[str, Any] | None:
        try:
            if story is not None:
                validate_story(story)
            check_content(script, story)
        except StudioError as error:
            raise HTTPException(422, str(error)) from None
        return story

    @app.get("/api/studio/channels")
    def channels(db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.scalars(select(StudioChannel).where(StudioChannel.company_id == user.company_id)
                          .order_by(StudioChannel.id))
        return [{"slug": row.slug, "name": row.name, "language": row.language, "series": row.series,
                 "voice": row.voice, "upload_ready": youtube.credentials(row.slug) is not None,
                 "upload_enabled": youtube.upload_enabled()} for row in rows]

    @app.get("/api/studio/projects")
    def projects(db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.execute(select(VideoProject, StudioChannel).join(StudioChannel)
                          .where(VideoProject.company_id == user.company_id)
                          .order_by(VideoProject.id.desc()).limit(100))
        return [summary(row, channel) for row, channel in rows]

    @app.post("/api/studio/projects", status_code=201)
    def create(payload: ProjectInput, db: Db, user: Patron) -> dict[str, int]:
        channel = db.scalar(select(StudioChannel).where(StudioChannel.company_id == user.company_id,
                                                        StudioChannel.slug == payload.channel))
        if channel is None:
            raise HTTPException(404, "Kanal bulunamadı")
        row = VideoProject(company_id=user.company_id, channel_id=channel.id, title=payload.title.strip(),
                           description=payload.description, script=payload.script,
                           story=checked(payload.script, payload.story), status="draft", log="")
        db.add(row)
        db.flush()
        result = {"id": row.id}
        db.commit()
        return result

    @app.get("/api/studio/projects/{project_id}")
    def detail(project_id: int, db: Db, user: Patron) -> dict[str, object]:
        row, channel = owned(db, user, project_id)
        return {**summary(row, channel), "description": row.description, "script": row.script, "story": row.story}

    @app.put("/api/studio/projects/{project_id}")
    def edit(project_id: int, payload: ProjectUpdate, db: Db, user: Patron) -> dict[str, str]:
        row, _ = owned(db, user, project_id, lock=True)
        if row.status not in EDITABLE:
            raise HTTPException(409, "Üretim veya yükleme sürerken proje değiştirilemez")
        script = payload.script if payload.script is not None else row.script
        story = payload.story if "story" in payload.model_fields_set else row.story
        row.story = checked(script, story)
        row.script = script
        row.title = payload.title.strip() if payload.title else row.title
        row.description = payload.description if payload.description is not None else row.description
        row.status = "draft"
        row.output_file = None
        db.commit()
        return {"status": row.status}

    @app.post("/api/studio/projects/{project_id}/produce", status_code=202)
    def produce(project_id: int, db: Db, user: Patron) -> dict[str, str]:
        row, _ = owned(db, user, project_id, lock=True)
        if row.status not in {"draft", "failed", "rejected"}:
            raise HTTPException(409, f"Bu durumda üretim başlatılamaz: {row.status}")
        if row.story is None:
            raise HTTPException(422, "Önce story.json (storyboard) eklenmeli")
        if row.output_file is not None:
            row.status = "review"
        else:
            row.status = "queued"
            row.attempts = 0
        db.commit()
        return {"status": row.status}

    @app.post("/api/studio/projects/{project_id}/decision")
    def decide(project_id: int, payload: Decision, db: Db, user: Patron) -> dict[str, str]:
        row, channel = owned(db, user, project_id, lock=True)
        if row.status not in {"review", "failed"} or not row.output_file:
            raise HTTPException(409, "Karar için hazır bir video yok")
        if payload.decision == "approve_upload":
            if not youtube.upload_enabled() or youtube.credentials(channel.slug) is None:
                raise HTTPException(409, "YouTube yüklemesi bu kanal için yapılandırılmamış")
            row.status = "approved"
        else:
            row.status = "rejected"
        append_log(row, f"Patron kararı ({user.username}): {payload.decision}")
        db.commit()
        return {"status": row.status}

    @app.get("/api/studio/projects/{project_id}/video")
    def video(project_id: int, db: Db, user: Patron) -> FileResponse:
        row, _ = owned(db, user, project_id)
        root = workspace().resolve()
        path = (root / row.output_file).resolve() if row.output_file else None
        if path is None or not path.is_relative_to(root) or not path.is_file():
            raise HTTPException(404, "Video henüz hazır değil")
        return FileResponse(path, media_type="video/mp4", filename=f"video-{row.id}.mp4",
                            headers={"Cache-Control": "private, no-store"})

    @app.post("/api/studio/assistant/chat")
    def assistant_chat(payload: AssistantChatInput, db: Db, user: Patron) -> dict[str, object]:
        channel = db.scalar(select(StudioChannel).where(StudioChannel.company_id == user.company_id,
                                                        StudioChannel.slug == payload.channel))
        if channel is None:
            raise HTTPException(404, "Kanal bulunamadı")
        recent_titles = list(db.scalars(
            select(VideoProject.title)
            .where(VideoProject.company_id == user.company_id, VideoProject.channel_id == channel.id)
            .order_by(VideoProject.id.desc())
            .limit(15)
        ))
        history = [assistant.Message(msg.role, msg.content) for msg in payload.messages]
        try:
            result = assistant.chat(history, channel.slug, channel.series, recent_titles)
        except assistant.AssistantError as error:
            raise HTTPException(503, str(error)) from None
        draft_payload: dict[str, object] | None = None
        if result.draft is not None:
            shots = result.draft.story.get("shots")
            draft_payload = {
                "title": result.draft.title,
                "description": result.draft.description,
                "script": result.draft.script,
                "story": result.draft.story,
                "sentences": len(assistant.script_sentences(result.draft.script)),
                "shots": len(shots) if isinstance(shots, list) else 0,
            }
        return {
            "reply": result.reply,
            "provider": result.provider,
            "problems": result.problems,
            "draft": draft_payload,
        }
