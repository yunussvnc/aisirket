import copy
import json
from pathlib import Path

import httpx
import pytest

from backend.studio import assistant
from backend.studio.assistant import (
    PROMPT_CHAR_LIMIT,
    AssistantError,
    Draft,
    Message,
    build_system_prompt,
    chat,
    complete,
    extract_draft,
    validate_draft,
)

REPO = Path(__file__).resolve().parents[1]
EXAMPLE_DIR = REPO / "studio_episodes" / "foreign-001-nickel-coke"

BOTH_ENV: dict[str, str] = {
    "JARVIS_API_KEY": "jarvis-test-key",
    "JARVIS_BASE_URL": "https://jarvis.test/v1",
    "STUDIO_ASSISTANT_MODEL": "gpt-6-astra",
    "GEMINI_API_KEY": "gemini-test-key",
    "STUDIO_ASSISTANT_FALLBACK_MODEL": "gemini-2.5-flash",
}


def sse_response(*events: dict[str, object]) -> httpx.Response:
    body = "".join(f"data: {json.dumps(event, ensure_ascii=False)}\n\n" for event in events)
    return httpx.Response(200, content=body.encode("utf-8"), headers={"content-type": "text/event-stream"})


def gemini_response(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def load_example_draft() -> Draft:
    script = (EXAMPLE_DIR / "script.txt").read_text(encoding="utf-8")
    raw_story = json.loads((EXAMPLE_DIR / "story.json").read_text(encoding="utf-8"))
    title = str(raw_story["title"])
    story = {k: v for k, v in raw_story.items() if k != "title"}
    return Draft(
        title=title,
        description="Sources: Federal Reserve Bank of Atlanta; Levy & Young (2004).",
        script=script,
        story=story,
    )


def episode_reply(summary: str, draft: Draft) -> str:
    payload = {
        "title": draft.title,
        "description": draft.description,
        "script": draft.script,
        "story": draft.story,
    }
    return f"{summary}\n\n```episode\n{json.dumps(payload, ensure_ascii=False)}\n```"


def test_complete_jarvis_sse_parses_deltas_and_stops_on_completed() -> None:
    seen: list[tuple[str, str, dict[str, object]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.headers["authorization"], json.loads(request.content)))
        return sse_response(
            {"type": "response.created"},
            {"type": "response.output_text.delta", "delta": "Mer"},
            {"type": "response.output_text.delta", "delta": "haba patron!"},
            {"type": "response.completed"},
            {"type": "response.output_text.delta", "delta": " ignored"},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        text, provider = complete([Message("user", "Selam")], "SYSTEM", env=BOTH_ENV, client=client)

    assert text == "Merhaba patron!"
    assert provider == "JARVIS"
    assert len(seen) == 1
    url, auth, body = seen[0]
    assert url == "https://jarvis.test/v1/responses"
    assert auth == "Bearer jarvis-test-key"
    assert body["stream"] is True
    assert body["model"] == "gpt-6-astra"
    assert body["instructions"] == "SYSTEM"
    assert body["input"] == [{"role": "user", "content": "Selam"}]


def test_complete_falls_back_to_gemini_on_jarvis_500_and_stream_error() -> None:
    urls: list[str] = []

    def handler_500(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        if request.url.host == "jarvis.test":
            return httpx.Response(500, text="server error")
        return gemini_response("Yedek yanıt")

    with httpx.Client(transport=httpx.MockTransport(handler_500)) as client:
        text, provider = complete([Message("user", "Fikir ver")], "SYS", env=BOTH_ENV, client=client)

    assert text == "Yedek yanıt"
    assert provider == "GEMINI"
    assert urls == ["https://jarvis.test/v1/responses"] * assistant.JARVIS_TRIES + [assistant.GEMINI_URL]

    def handler_stream_err(request: httpx.Request) -> httpx.Response:
        if request.url.host == "jarvis.test":
            return sse_response({"type": "response.failed"})
        return gemini_response("Akış hatası sonrası yedek")

    with httpx.Client(transport=httpx.MockTransport(handler_stream_err)) as client:
        text2, provider2 = complete([Message("user", "Devam")], "SYS", env=BOTH_ENV, client=client)

    assert text2 == "Akış hatası sonrası yedek"
    assert provider2 == "GEMINI"


@pytest.mark.parametrize(
    "env",
    [
        {"GEMINI_API_KEY": "g-key"},
        {"JARVIS_API_KEY": "j-key", "JARVIS_BASE_URL": "http://insecure.test/v1", "GEMINI_API_KEY": "g-key"},
    ],
)
def test_complete_skips_unconfigured_or_http_jarvis_and_uses_gemini(env: dict[str, str]) -> None:
    called: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        called.append(str(request.url))
        assert request.headers["authorization"] == "Bearer g-key"
        body = json.loads(request.content)
        assert body["messages"][0] == {"role": "system", "content": "SYS"}
        return gemini_response("Doğrudan Gemini")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        text, provider = complete([Message("user", "Konu öner")], "SYS", env=env, client=client)

    assert text == "Doğrudan Gemini"
    assert provider == "GEMINI"
    assert called == [assistant.GEMINI_URL]


def test_complete_raises_when_no_provider_works() -> None:
    with httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(503))) as client:
        with pytest.raises(AssistantError, match="yapılandırılmış sağlayıcı yok"):
            complete([Message("user", "Merhaba")], "SYS", env={}, client=client)
        with pytest.raises(AssistantError, match="Asistan şu an yanıt veremiyor"):
            complete([Message("user", "Merhaba")], "SYS", env=BOTH_ENV, client=client)


def test_extract_draft_parses_strips_story_title_and_handles_invalid() -> None:
    reply = (
        "Taslak hazır patron.\n\n"
        "```episode\n"
        '{"title": "Test Title", "description": "Desc", "script": "Line one.", '
        '"story": {"title": "Remove Me", "mood": "calm", "cast": {}, "shots": []}}\n'
        "```"
    )
    draft = extract_draft(reply)
    assert draft is not None
    assert draft.title == "Test Title"
    assert draft.description == "Desc"
    assert draft.script == "Line one."
    assert "title" not in draft.story
    assert draft.story["mood"] == "calm"

    assert extract_draft("Sadece sohbet yanıtı, blok yok.") is None
    assert extract_draft("```episode\n{bozuk json\n```") is None
    assert extract_draft('```episode\n{"title": "Eksik"}\n```') is None


def test_validate_draft_real_example_passes_with_zero_problems() -> None:
    draft = load_example_draft()
    assert validate_draft(draft) == []


def test_validate_draft_reports_each_error_kind() -> None:
    base = load_example_draft()

    # 1. Geçersiz sahne türü (bad kind)
    bad_kind_story = copy.deepcopy(base.story)
    bad_kind_shots = bad_kind_story["shots"]
    assert isinstance(bad_kind_shots, list)
    bad_kind_shots[0]["kind"] = "hologram"
    bad_kind_problems = validate_draft(Draft(base.title, base.description, base.script, bad_kind_story))
    assert any("hologram" in p for p in bad_kind_problems)

    # 2. Aralık dışı cümle indeksi (out-of-range s)
    bad_s_story = copy.deepcopy(base.story)
    bad_s_shots = bad_s_story["shots"]
    assert isinstance(bad_s_shots, list)
    bad_s_shots[0]["s"] = [0, 999]
    bad_s_problems = validate_draft(Draft(base.title, base.description, base.script, bad_s_story))
    assert any("aralık dışı" in p for p in bad_s_problems)

    # 3. Kapsanmayan cümle (uncovered sentence)
    uncovered_story = copy.deepcopy(base.story)
    uncovered_shots = uncovered_story["shots"]
    assert isinstance(uncovered_shots, list)
    uncovered_shots.pop(0)
    uncovered_problems = validate_draft(Draft(base.title, base.description, base.script, uncovered_story))
    assert any("kapsanmayan cümleler" in p and "0" in p for p in uncovered_problems)

    # 4. Cast içinde olmayan karakter (unknown cast ref)
    bad_cast_story = copy.deepcopy(base.story)
    bad_cast_shots = bad_cast_story["shots"]
    assert isinstance(bad_cast_shots, list)
    bad_cast_shots[3]["who"] = "ghost"
    bad_cast_problems = validate_draft(Draft(base.title, base.description, base.script, bad_cast_story))
    assert any("ghost" in p for p in bad_cast_problems)

    # 5. Motor fontunun çizemediği ok karakteri (arrow character)
    arrow_story = copy.deepcopy(base.story)
    arrow_shots = arrow_story["shots"]
    assert isinstance(arrow_shots, list)
    arrow_shots[0]["caption"] = "1886 → 1959"
    arrow_problems = validate_draft(Draft(base.title, base.description, base.script, arrow_story))
    assert any("→" in p for p in arrow_problems)


def test_chat_performs_single_repair_round_and_strips_fenced_block() -> None:
    valid_draft = load_example_draft()
    broken_story = copy.deepcopy(valid_draft.story)
    broken_shots = broken_story["shots"]
    assert isinstance(broken_shots, list)
    broken_shots[3]["who"] = "unknown_actor"
    broken_draft = Draft(valid_draft.title, valid_draft.description, valid_draft.script, broken_story)

    first_reply = episode_reply("İlk taslak burada.", broken_draft)
    second_reply = episode_reply("Sorun düzeltildi patron, bölüm hazır.", valid_draft)

    requests_seen: list[dict[str, object]] = []
    responses = iter([
        sse_response({"type": "response.output_text.delta", "delta": first_reply}, {"type": "response.completed"}),
        sse_response({"type": "response.output_text.delta", "delta": second_reply}, {"type": "response.completed"}),
    ])

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append(json.loads(request.content))
        return next(responses)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = chat(
            [Message("user", "Coca-Cola bölümünü yaz.")],
            channel_slug="foreign",
            series_rule="Original money stories.",
            recent_titles=["Old Episode One"],
            env=BOTH_ENV,
            client=client,
        )

    assert len(requests_seen) == 2
    second_input = requests_seen[1]["input"]
    assert isinstance(second_input, list)
    assert len(second_input) == 3
    assert second_input[1]["role"] == "assistant"
    assert second_input[2]["role"] == "user"
    assert "unknown_actor" in str(second_input[2]["content"])

    assert result.provider == "JARVIS"
    assert result.problems == []
    assert result.draft is not None
    assert result.draft.title == valid_draft.title
    assert result.reply == "Sorun düzeltildi patron, bölüm hazır."
    assert "```episode" not in result.reply


def test_build_system_prompt_includes_rules_recent_titles_and_respects_cap() -> None:
    titles = ["Why Airlines Lose Billions", "The Secret Math of Casinos"]
    foreign_prompt = build_system_prompt("foreign", "Original English money stories.", titles)
    local_prompt = build_system_prompt("local", "Orijinal Türkçe hikâyeler.", titles)

    assert "Kid:" in foreign_prompt
    assert "Skeptic:" in foreign_prompt
    assert "Why Airlines Lose Billions" in foreign_prompt
    assert "The Secret Math of Casinos" in foreign_prompt
    assert "STUDIO_FOREIGN_FORMAT.md" in foreign_prompt
    assert "STUDIO_FOREIGN_FORMAT.md" not in local_prompt
    assert len(foreign_prompt) <= PROMPT_CHAR_LIMIT
    assert len(local_prompt) <= PROMPT_CHAR_LIMIT

    # Büyük referans kırpma testi
    capped = assistant._assemble_prompt(
        [
            ("CORE", "Önemli kural", False),
            ("HUGE", "A" * (PROMPT_CHAR_LIMIT + 5000), True),
        ],
        limit=PROMPT_CHAR_LIMIT,
    )
    assert len(capped) <= PROMPT_CHAR_LIMIT
    assert "Önemli kural" in capped
    assert "[truncated]" in capped
