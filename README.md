# Clipped For Christ: automation

This repo is the code and automation behind Clipped For Christ, a set of faceless Christian short-form video channels on TikTok, Instagram and YouTube. The channels post short clips from public sermons, debates and testimonies, each with captions, a hook and a consistent visual style.

**This repo is code only.** It has no videos, audio, music, b-roll, source footage, transcripts or exports. Those stay private and out of version control.

## What's here

- `scripts/`: Python tools for the pipeline:
  - **Clip selection** (`prepare-*`, `sample-*`): pick moments from transcripts.
  - **Rendering** (`render-*`, `render-caption-overlays.py`): render 9:16 clips with phrase-based captions, persistent hooks and style presets.
  - **Storybook cutaways** (`cartoon.py`, `cartoon_shots.py`, `render-storybook.py`): make 2D cartoon cutaway scenes.
  - **QC** (`qc-*`): automated checks, with face and person detection in Swift (Apple Vision) so text stays off faces.
  - **Review** (`review-server.py`, `build-review-queue.py`): a local review page where every clip is approved before it posts.
  - **Posting status** (`publish-c4c-status.py`, `reconcile-buffer-tracker.py`, `enrich-posting-tracker.py`): track what has posted where.
- `edit-specs/render.py`: renders one edit spec (in and out points, crop, hook, caption panels).
- `styles/`: the style guide and the caption and style presets, as JSON.
- `review/`: the review page UI.
- `AGENTS.md`: the clip-selection and layout rules the AI agents follow.
- `automation/daily-scheduler.md`: the daily scheduling routine an agent runs.

## Tech stack

Python (Pillow, NumPy), ffmpeg, Swift (Apple Vision), a small local HTTP review server, and post scheduling through Buffer and a self-hosted Postiz.

## Run it

The scripts expect local source footage and exports, which aren't in this repo. For example:

```bash
python3 scripts/review-server.py       # review page at http://127.0.0.1:8765
python3 edit-specs/render.py <spec.json>
```

## How AI was used

AI agents run most of the pipeline under Jacob's rules in `AGENTS.md`. They find moments in transcripts, cut and render clips, write descriptions and schedule posts. Jacob approves every clip on the review page before it posts. The code itself was written with AI coding agents (Claude Code).
