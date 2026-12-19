"""Animasyon Stüdyosu sohbet asistanı (JARVIS Responses SSE + Gemini yedek).

Patronla Türkçe sohbet eder; konu önerir ve motorun kabul ettiği eksiksiz bölüm taslakları
(senaryo + story.json) üretir. Yükleme, yayınlama, harcama veya dış iletişim yapmaz.
"""
import json
import logging
import os
import re
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

import httpx

from backend.studio import gemini_tts

logger = logging.getLogger(__name__)

REPO = Path(__file__).resolve().parents[2]
ENGINE_DIR = REPO / "studio_engine"
DEFAULT_MODEL = "gpt-6-astra"
DEFAULT_FALLBACK_MODEL = "gemini-3.5-flash"
JARVIS_TRIES = 2
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
TIMEOUT = 240.0
PROMPT_CHAR_LIMIT = 120_000
EXAMPLE_SHOT_LIMIT = 12
MAX_MISSING_REPORTED = 15

# story-format.md içinde tanımlı sahne türleri
SHOT_KINDS: frozenset[str] = frozenset({
    "wide", "dialogue", "closeup", "walk", "skyline", "crowd",
    "table", "map", "chart", "counter", "icon", "list", "versus", "title",
})
# Yalnız bölüm ara kartları (title) cümlesiz (sessiz) olabilir
SILENT_KINDS: frozenset[str] = frozenset({"title"})
_EXTRA_ALLOWED_CHARS: frozenset[str] = frozenset("¢½·—–’“”")

_EPISODE_BLOCK = re.compile(r"```episode[ \t]*\r?\n(.*?)```", re.DOTALL)
_SENTENCE_SPLIT = re.compile(r'(?<=[.!?…])["”’)]*\s+')
_SENTENCE_ABBR = re.compile(r"\b(Mr|Mrs|Ms|Dr|St|vs|Jr|Sr|U\.S|e\.g|i\.e|No|Inc|Co|Mt)\.$", re.I)


class AssistantError(RuntimeError):
    """Hiçbir yapay zekâ sağlayıcısı yanıt veremediğinde fırlatılır."""


class _ProviderError(RuntimeError):
    """Tek bir sağlayıcı çağrısının başarısız olduğunu gösterir (kısa güvenli neden taşır)."""


@dataclass(frozen=True)
class Message:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class Draft:
    title: str
    description: str
    script: str
    story: dict[str, object]


@dataclass(frozen=True)
class ChatResult:
    reply: str
    provider: str
    draft: Draft | None
    problems: list[str]


def _jarvis_config(env: Mapping[str, str]) -> tuple[str, str, str] | None:
    api_key = env.get("JARVIS_API_KEY", "").strip()
    base_url = env.get("JARVIS_BASE_URL", "").strip().rstrip("/")
    if not api_key or not base_url.startswith("https://") or len(base_url) <= len("https://"):
        return None
    model = env.get("STUDIO_ASSISTANT_MODEL", "").strip() or DEFAULT_MODEL
    return base_url, api_key, model


def _gemini_config(env: Mapping[str, str]) -> tuple[str, str] | None:
    api_key = env.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = env.get("STUDIO_ASSISTANT_FALLBACK_MODEL", "").strip() or DEFAULT_FALLBACK_MODEL
    return api_key, model


def _call_jarvis(
    client: httpx.Client,
    base_url: str,
    api_key: str,
    model: str,
    history: Sequence[Message],
    system: str,
) -> str:
    body: dict[str, object] = {
        "model": model,
        "stream": True,
        "instructions": system,
        "input": [{"role": msg.role, "content": msg.content} for msg in history],
    }
    chunks: list[str] = []
    with client.stream(
        "POST",
        f"{base_url}/responses",
        headers={"Authorization": f"Bearer {api_key}"},
        json=body,
    ) as response:
        if response.status_code != 200:
            raise _ProviderError(f"HTTP {response.status_code}")
        for raw_line in response.iter_lines():
            line = raw_line.strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if not payload or payload == "[DONE]":
                continue
            try:
                event = json.loads(payload)
            except ValueError as error:
                raise _ProviderError("geçersiz akış verisi") from error
            if not isinstance(event, dict):
                raise _ProviderError("geçersiz akış olayı")
            event_type = event.get("type")
            if event_type == "response.output_text.delta":
                delta = event.get("delta")
                if isinstance(delta, str):
                    chunks.append(delta)
            elif event_type == "response.completed":
                break
            elif event_type in ("error", "response.failed"):
                raise _ProviderError(f"akış hatası ({event_type})")
    text = "".join(chunks)
    if not text.strip():
        raise _ProviderError("boş yanıt")
    return text


def _call_gemini(
    client: httpx.Client,
    api_key: str,
    model: str,
    history: Sequence[Message],
    system: str,
) -> str:
    body: dict[str, object] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            *({"role": msg.role, "content": msg.content} for msg in history),
        ],
    }
    response = client.post(
        GEMINI_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json=body,
    )
    if response.status_code != 200:
        raise _ProviderError(f"HTTP {response.status_code}")
    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise _ProviderError("beklenmeyen yanıt biçimi") from error
    if not isinstance(content, str) or not content.strip():
        raise _ProviderError("boş yanıt")
    return content


def _error_reason(error: Exception) -> str:
    if isinstance(error, _ProviderError):
        return str(error)
    return type(error).__name__


def _complete_with_client(
    client: httpx.Client,
    history: Sequence[Message],
    system: str,
    env: Mapping[str, str],
) -> tuple[str, str]:
    reasons: list[str] = []
    jarvis = _jarvis_config(env)
    if jarvis is not None:
        base_url, api_key, model = jarvis
        for attempt in range(JARVIS_TRIES):  # Jarvis ara sıra response.failed döndürüyor; bir kez daha dene
            try:
                return _call_jarvis(client, base_url, api_key, model, history, system), "JARVIS"
            except (httpx.HTTPError, _ProviderError) as error:
                reason = _error_reason(error)
                logger.warning("JARVIS çağrısı başarısız (%d. deneme): %s", attempt + 1, reason)
        reasons.append(f"JARVIS: {reason}")
    gemini = _gemini_config(env)
    if gemini is not None:
        api_key, model = gemini
        try:
            return _call_gemini(client, api_key, model, history, system), "GEMINI"
        except (httpx.HTTPError, _ProviderError) as error:
            reason = _error_reason(error)
            logger.warning("GEMINI çağrısı başarısız: %s", reason)
            reasons.append(f"GEMINI: {reason}")
    if reasons:
        raise AssistantError("Asistan şu an yanıt veremiyor: " + "; ".join(reasons))
    raise AssistantError("Asistan şu an yanıt veremiyor: yapılandırılmış sağlayıcı yok")


def complete(
    history: Sequence[Message],
    system: str,
    env: Mapping[str, str] | None = None,
    client: httpx.Client | None = None,
) -> tuple[str, str]:
    """Önce JARVIS (Responses SSE), hata olursa Gemini yedek sağlayıcısını çağırır."""
    environ: Mapping[str, str] = os.environ if env is None else env
    if client is not None:
        return _complete_with_client(client, history, system, environ)
    with httpx.Client(timeout=TIMEOUT) as http:
        return _complete_with_client(http, history, system, environ)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _read_example_episode() -> str:
    folder = REPO / "studio_episodes" / "foreign-001-nickel-coke"
    script_text = _read_text(folder / "script.txt").strip()
    story_raw = _read_text(folder / "story.json").strip()
    if not script_text and not story_raw:
        return ""
    parts: list[str] = []
    if script_text:
        parts.append("### Example script.txt\n" + script_text)
    if story_raw:
        try:
            parsed = json.loads(story_raw)
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            shots = parsed.get("shots")
            total = len(shots) if isinstance(shots, list) else 0
            trimmed: dict[str, object] = {k: v for k, v in parsed.items() if k != "title"}
            if isinstance(shots, list):
                trimmed["shots"] = shots[:EXAMPLE_SHOT_LIMIT]
            snippet = json.dumps(trimmed, ensure_ascii=False, indent=1)
            note = (
                f"Note: Truncated to the first {min(EXAMPLE_SHOT_LIMIT, total)} of {total} shots for brevity. "
                'A delivered episode must cover every sentence 0..n-1 and omit "title" from story.'
            )
            parts.append("### Example story.json (truncated)\n" + snippet + "\n" + note)
    return "\n\n".join(parts)


def _assemble_prompt(sections: list[tuple[str, str, bool]], limit: int = PROMPT_CHAR_LIMIT) -> str:
    items = [(title, body.strip(), truncatable) for title, body, truncatable in sections if body.strip()]
    marker = "\n...[truncated]"

    def render() -> str:
        return "\n\n".join(f"## {title}\n\n{body}" for title, body, _ in items)

    while True:
        text = render()
        if len(text) <= limit:
            return text
        excess = len(text) - limit
        candidates = [(len(body), idx) for idx, (_, body, trunc) in enumerate(items) if trunc and len(body) > 200]
        if not candidates:
            return text[:limit]
        _, longest_idx = max(candidates)
        title, body, trunc = items[longest_idx]
        keep = max(100, len(body) - excess - len(marker))
        items[longest_idx] = (title, body[:keep].rstrip() + marker, trunc)


def build_system_prompt(channel_slug: str, series_rule: str, recent_titles: Sequence[str]) -> str:
    """Kanal kuralları, motor referansları ve örnek bölümle sistem istemini oluşturur."""
    episode_lang = "English" if channel_slug == "foreign" else "Turkish"
    core_rules = (
        "You are the AI Studio Manager for aisirket's 2D Animation Studio.\n"
        "- Always talk to the boss in Turkish (concise, practical, editorial tone).\n"
        f"- Active channel: `{channel_slug}`.\n"
        f"- Channel series rule: {series_rule}\n"
        f"- Write all episode deliverables (`title`, `description`, `script`, and on-screen text in `story`) "
        f"in {episode_lang}.\n"
        "- Original characters only. Real people appear only as generic cast puppets with `lower_third` "
        "name tags, never caricatures or likenesses. No logos, no brand mascots, and no other channel's "
        "names, layouts, or wording.\n"
        "- Never invent data. Every number must be a documented fact; cite sources in `description`.\n"
        "- Script rules: one sentence per idea, 6-14 words average; target 8-12 minutes (~1100-1700 words) "
        "unless the boss explicitly asks for another length.\n"
        "- Optional speaker labels at the start of a script line: `Kid:` (bright cheeky sidekick) and "
        "`Skeptic:` (doubtful voice); unlabeled lines are spoken by the narrator. Use labels sparingly "
        "(about once every 10-15 lines), and only on short single-sentence lines.\n"
        "- `story.json` sentence indices `s` refer to the script sentences AFTER removing speaker labels, "
        "numbered from 0, split exactly like the engine splitter (one sentence per line is safest; lines "
        "starting with `# ` are skipped).\n"
        "- Avoid characters the engine font cannot draw: use `TO` instead of arrows (`->` / `→`), "
        "`ABOUT` instead of `≈`; use ASCII where possible (only Latin-1 plus `¢ ½ · — – ’ “ ”` are safe "
        "in on-screen text).\n"
        "- Uploads are always private. You cannot upload, publish, spend money, or contact anyone; "
        "you only propose ideas and produce drafts for the boss to review.\n"
        "- When (and ONLY when) delivering a complete episode, end your reply with ONE fenced block "
        "exactly like:\n"
        "```episode\n"
        '{"title": "...", "description": "...", "script": "line1\\nline2\\n...", '
        '"story": {"mood": "...", "cast": {...}, "shots": [...]}}\n'
        "```\n"
        '- `story` must NOT contain a `"title"` key. The text before the block must be a short Turkish '
        "summary for the boss."
    )
    titles_body = (
        "Do NOT repeat or closely reuse any of these recent project titles:\n"
        + "\n".join(f"- {title}" for title in recent_titles)
        if recent_titles
        else "No recent project titles yet."
    )
    sections: list[tuple[str, str, bool]] = [
        ("STUDIO MANAGER INSTRUCTIONS", core_rules, False),
        ("RECENT PROJECT TITLES", titles_body, False),
        ("REFERENCE: story-format.md", _read_text(ENGINE_DIR / "references" / "story-format.md"), True),
        ("REFERENCE: ideas-and-scripts.md", _read_text(ENGINE_DIR / "references" / "ideas-and-scripts.md"), True),
    ]
    if channel_slug == "foreign":
        sections.append(("REFERENCE: STUDIO_FOREIGN_FORMAT.md", _read_text(REPO / "STUDIO_FOREIGN_FORMAT.md"), True))
    sections.append(("EXAMPLE VALID EPISODE", _read_example_episode(), True))
    return _assemble_prompt(sections)


def extract_draft(reply: str) -> Draft | None:
    """Yanıttaki son ```episode kod bloğundan Draft nesnesi çıkarır; geçersizse None döner."""
    matches = list(_EPISODE_BLOCK.finditer(reply))
    if not matches:
        return None
    try:
        data = json.loads(matches[-1].group(1).strip())
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    title = data.get("title")
    description = data.get("description")
    script = data.get("script")
    raw_story = data.get("story")
    if not (
        isinstance(title, str)
        and isinstance(description, str)
        and isinstance(script, str)
        and isinstance(raw_story, dict)
    ):
        return None
    story: dict[str, object] = {str(k): v for k, v in raw_story.items() if k != "title"}
    return Draft(title=title.strip(), description=description, script=script, story=story)


def _strip_episode_blocks(reply: str) -> str:
    return _EPISODE_BLOCK.sub("", reply).strip()


def _fallback_sentences(text: str) -> list[str]:
    text = text.replace("\r", "")
    out: list[str] = []
    for para in text.split("\n"):
        para = para.strip()
        if not para or para.startswith("#"):
            continue
        parts = [s.strip() for s in _SENTENCE_SPLIT.split(para) if s.strip()]
        merged: list[str] = []
        for part in parts:
            if merged and _SENTENCE_ABBR.search(merged[-1]):
                merged[-1] += " " + part
            else:
                merged.append(part)
        out.extend(merged)
    return out


def _engine_sentences() -> Callable[[str], list[str]]:
    engine_path = str(ENGINE_DIR)
    if engine_path not in sys.path:
        sys.path.insert(0, engine_path)
    try:
        from engine.timing import sentences  # type: ignore[import-not-found]
    except ImportError:
        return _fallback_sentences
    return cast(Callable[[str], list[str]], sentences)


def script_sentences(script: str) -> list[str]:
    """Konuşmacı etiketlerini temizler ve motorun cümle bölücüsüyle cümlelere ayırır."""
    return [line.text for line in gemini_tts.split_speakers(script, _engine_sentences())]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _bad_chars(text: str) -> list[str]:
    return sorted({ch for ch in text if ord(ch) > 0xFF and ch not in _EXTRA_ALLOWED_CHARS})


def _iter_cast_refs(shot: Mapping[str, object]) -> Iterator[str]:
    for key in ("who", "hand", "highlight"):
        value = shot.get(key)
        if isinstance(value, str) and value:
            yield value
    chars = shot.get("chars")
    if isinstance(chars, list):
        for item in chars:
            if isinstance(item, str) and item:
                yield item
            elif isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]:
                yield item["id"]
    for key in ("left", "right", "bubble", "polaroid"):
        nested = shot.get(key)
        if isinstance(nested, dict) and isinstance(nested.get("who"), str) and nested["who"]:
            yield nested["who"]
    beats = shot.get("beats")
    if isinstance(beats, list):
        for beat in beats:
            if isinstance(beat, dict) and isinstance(beat.get("who"), str) and beat["who"]:
                yield beat["who"]


def _iter_screen_texts(shot: Mapping[str, object]) -> Iterator[str]:
    for key in ("caption", "text", "sub", "tag", "shop", "calendar"):
        value = shot.get(key)
        if isinstance(value, str):
            yield value
    labels = shot.get("labels")
    if isinstance(labels, list):
        for item in labels:
            if isinstance(item, str):
                yield item
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                yield item["text"]
    for key, subkeys in (
        ("stamp", ("text",)),
        ("lower_third", ("name", "sub")),
        ("bubble", ("text",)),
        ("polaroid", ("caption",)),
        ("compare", ("text",)),
        ("value", ("prefix", "suffix")),
        ("left", ("title",)),
        ("right", ("title",)),
    ):
        nested = shot.get(key)
        if isinstance(nested, dict):
            for subkey in subkeys:
                val = nested.get(subkey)
                if isinstance(val, str):
                    yield val
    chart = shot.get("chart")
    if isinstance(chart, dict):
        for subkey in ("title", "unit", "suffix"):
            val = chart.get(subkey)
            if isinstance(val, str):
                yield val
        chart_labels = chart.get("labels")
        if isinstance(chart_labels, list):
            for label in chart_labels:
                if isinstance(label, str):
                    yield label
    icons = shot.get("icons")
    if isinstance(icons, list):
        for icon in icons:
            if isinstance(icon, dict):
                for subkey in ("label", "text", "top"):
                    val = icon.get(subkey)
                    if isinstance(val, str):
                        yield val
    items = shot.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            for subkey in ("title", "text"):
                val = item.get(subkey)
                if isinstance(val, str):
                    yield val
            item_stamp = item.get("stamp")
            if isinstance(item_stamp, dict) and isinstance(item_stamp.get("text"), str):
                yield item_stamp["text"]
            for list_key in ("messages", "rows"):
                entries = item.get(list_key)
                if isinstance(entries, list):
                    for entry in entries:
                        if isinstance(entry, str):
                            yield entry
                        elif isinstance(entry, list):
                            for cell in entry:
                                if isinstance(cell, str):
                                    yield cell
    places = shot.get("places")
    if isinstance(places, list):
        for place in places:
            if isinstance(place, dict) and isinstance(place.get("name"), str):
                yield place["name"]


def _validate_shot(
    idx: int,
    shot: object,
    sent_count: int,
    cast_ids: set[str],
    covered: set[int],
) -> list[str]:
    if not isinstance(shot, dict):
        return [f"Sahne {idx}: nesne (dict) olmalı"]
    problems: list[str] = []
    kind = shot.get("kind")
    if not isinstance(kind, str) or kind not in SHOT_KINDS:
        problems.append(f"Sahne {idx}: geçersiz sahne türü '{kind}'")
    s_val = shot.get("s")
    if s_val is None:
        if isinstance(kind, str) and kind in SHOT_KINDS and kind not in SILENT_KINDS:
            problems.append(f"Sahne {idx}: '{kind}' türünde cümle aralığı (s) zorunlu")
    elif not isinstance(s_val, list) or len(s_val) not in (1, 2) or not all(_is_int(x) for x in s_val):
        problems.append(f"Sahne {idx}: cümle aralığı (s) 1 veya 2 tam sayıdan oluşan liste olmalı")
    else:
        start, end = int(s_val[0]), int(s_val[-1])
        if start > end or start < 0 or end >= sent_count:
            problems.append(f"Sahne {idx}: cümle aralığı aralık dışı {s_val} (geçerli: 0..{max(0, sent_count - 1)})")
        else:
            covered.update(range(start, end + 1))
    seen_missing_refs: set[str] = set()
    for ref in _iter_cast_refs(shot):
        if ref not in cast_ids and ref not in seen_missing_refs:
            seen_missing_refs.add(ref)
            problems.append(f"Sahne {idx}: cast içinde olmayan karakter '{ref}'")
    bad_found: set[str] = set()
    for text in _iter_screen_texts(shot):
        bad_found.update(_bad_chars(text))
    if bad_found:
        problems.append(f"Sahne {idx}: desteklenmeyen ekran karakterleri: {' '.join(sorted(bad_found))}")
    return problems


def validate_draft(draft: Draft) -> list[str]:
    """Bölüm taslağını motor kurallarına göre doğrular; sorun yoksa boş liste döndürür."""
    problems: list[str] = []
    if not (5 <= len(draft.title.strip()) <= 100):
        problems.append("Başlık 5 ile 100 karakter arasında olmalı")
    sents: list[str] = []
    if not draft.script.strip():
        problems.append("Senaryo (script) boş olamaz")
    else:
        sents = script_sentences(draft.script)
        if not (20 <= len(sents) <= 400):
            problems.append(f"Cümle sayısı 20 ile 400 arasında olmalı (şu an: {len(sents)})")
    story = draft.story
    if not isinstance(story, dict):
        return [*problems, "story bir nesne (dict) olmalı"]
    mood = story.get("mood")
    if mood is not None and (not isinstance(mood, str) or not mood.strip()):
        problems.append("story.mood metin olmalı")
    cast_raw = story.get("cast")
    if not isinstance(cast_raw, dict):
        problems.append("story.cast bir sözlük (dict) olmalı")
        cast_ids: set[str] = set()
    else:
        cast_ids = {k for k in cast_raw if isinstance(k, str)}
    shots = story.get("shots")
    if not isinstance(shots, list) or not shots:
        return [*problems, "story.shots boş olmayan bir liste olmalı"]
    covered: set[int] = set()
    for idx, shot in enumerate(shots):
        problems.extend(_validate_shot(idx, shot, len(sents), cast_ids, covered))
    if sents:
        missing = [i for i in range(len(sents)) if i not in covered]
        if missing:
            shown = ", ".join(str(i) for i in missing[:MAX_MISSING_REPORTED])
            extra = f" (+{len(missing) - MAX_MISSING_REPORTED} daha)" if len(missing) > MAX_MISSING_REPORTED else ""
            problems.append(f"Sahnelerde kapsanmayan cümleler var: {shown}{extra}")
    return problems


def chat(
    history: Sequence[Message],
    channel_slug: str,
    series_rule: str,
    recent_titles: Sequence[str],
    env: Mapping[str, str] | None = None,
    client: httpx.Client | None = None,
) -> ChatResult:
    """Patron mesajlarını yanıtlar; taslakta hata varsa tek bir düzeltme turu çalıştırır."""
    system = build_system_prompt(channel_slug, series_rule, recent_titles)
    reply, provider = complete(history, system, env=env, client=client)
    draft = extract_draft(reply)
    problems = validate_draft(draft) if draft is not None else []
    if draft is not None and problems:
        repair_note = (
            "The draft has these problems, fix them and resend the full ```episode block:\n"
            + "\n".join(f"- {problem}" for problem in problems)
        )
        repaired_history = [*history, Message("assistant", reply), Message("user", repair_note)]
        repaired_reply, repaired_provider = complete(repaired_history, system, env=env, client=client)
        repaired_draft = extract_draft(repaired_reply)
        if repaired_draft is not None:
            reply = repaired_reply
            provider = repaired_provider
            draft = repaired_draft
            problems = validate_draft(draft)
    clean_reply = _strip_episode_blocks(reply) if draft is not None else reply.strip()
    return ChatResult(reply=clean_reply, provider=provider, draft=draft, problems=problems)
