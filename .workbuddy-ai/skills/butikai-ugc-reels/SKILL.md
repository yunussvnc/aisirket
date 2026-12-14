---
name: butikai-ugc-reels
description: Produce ButikAI UGC-style Instagram ad reels and wire them into the automatic upload scheduler. Use when the user asks for new UGC ads, creator-style sector reels, replacing presenter images/music/captions, or automatic Instagram publishing of generated reels in this repository. Output is silent-voiceover music + timed caption video by default.
agent_created: true
---

# ButikAI UGC Reels

## Purpose

Create 1080×1920 creator-style ad reels with an AI-generated presenter still, a real demo
screen recording, timed captions and a royalty-free music bed, then register the finished MP4
in `backend/social_auto.py` so the existing worker uploads it to Instagram as a scheduled
`REELS` post. The workflow replaces repeated manual Remotion file editing and manual uploads.

## Non-negotiable rules

- AI-generated presenters are **simulations**, never real customers or employees. Keep the
  persistent on-screen label and the same warning in every Instagram caption.
- **No voiceover** (patron decision, 14 Dec 2026). Captions carry the message; music is the
  only audio. Do not add TTS narration unless the patron explicitly reverses this decision.
- Avoid `₺ % fiyat ücret indirim kampanya garanti bedava yüzde`, appointment guarantees and
  treatment promises. Keep all text inside Instagram's safe area (x 64..940, y 260..1480).
- Publishing to Instagram is an external action. Confirm with the patron before adding a new
  sector to the live auto-upload pool.
- Do not infer product, sector, presenter, channel or selling points from images or filenames.

## Workflow

1. Confirm the brief: sector, one hook, 2–3 real demo clips already in
   `reels/public/captures/`, CTA, and whether a new presenter still is needed.
2. Generate or replace the 9:16 presenter JPG under `reels/public/ugc/`. Use the prompt
   templates in `assets/prompts.txt` for image tools (ImageGen or Gemini Nano Banana).
3. Add a `UgcSpec` to `reels/src/data/ugcData.ts` with `hookBeats` and per-scene `beats`
   (timed caption lines), `musicFile: "warm-bed.mp3"` and a small `musicStartSec` offset.
4. Run `scripts/generate_music.py` (bundled copy) from `reels/` if `public/music/warm-bed.mp3`
   is missing; do not substitute copyrighted music.
5. Render with `npx remotion render <id> ../backend/media/ugc/<id>.mp4 --crf=24`, create a
   cover still, then run `scripts/qa_sheet.py` and inspect the contact sheet plus a 1:1
   footer crop. Verify codec, duration, file size and forbidden terms.
6. Add the matching `UgcReel` entry to `backend/social_auto.py`, extend
   `tests/test_social_auto.py`, run pytest/ruff/mypy and `npm run lint` in `reels/`.
7. Commit in Turkish, push to `origin/main`, wait for CI, trigger the approved
   `oracle.yml` dispatch, roll out on Oracle and verify the live image, worker flag and DB.
8. Record acceptance in `PROGRESS.md`, `HANDOFF.md` and `TASKS.md`; note the first scheduled
   slot so the patron can cancel from the panel before publication.

## Resources

- `references/workflow.md` — exact file paths, commands, caption rules, DB/deploy procedure,
  SSH/sudo details and common failures. Load it before executing the workflow.
- `scripts/generate_music.py` — deterministic, license-free 30-second instrumental bed.
- `scripts/qa_sheet.py` — four-frame contact sheet and native-resolution footer crop.
- `assets/prompts.txt` — Gemini Nano Banana / ImageGen presenter prompt templates and the
  honest-simulation wording to preserve.
