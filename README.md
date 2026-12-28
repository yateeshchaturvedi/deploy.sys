# instapost

Automation workspace, Remotion + Python Reels production pipeline, and public media host for `@deploy.sys` Instagram posts.

## Repository Structure

```text
content/
  topics.json                 # Legacy 56-topic queue for scripts/prepare_daily_post.py
  history.json                # Published Instagram post history
  explanations/               # HTML deep-dive pages for devopstick.cloudplatformlabs.dev
  reels_30_day_plan/          # 30-day x 5-slot (150 unique Reels) JSON scripts, calendar & validator
pipeline/                     # Remotion (React/TS 1080x1920 60fps) + Python audio/TTS/VHS renderer
  assets/bgm/ & assets/sfx/   # Starter stereo WAV loops & 6 timed SFX clips
  python/                     # generate_audio.py, generate_vhs_tape.py, generate_assets.py
  scripts/render-day.mjs      # Batch CLI runner + companion day-XX-captions.txt exporter
  src/                        # Modular Remotion scene components & safe-zone word captions
scripts/
  prepare_daily_post.py       # Legacy queue prep, DevOpstick site publishing, and history recorder
  stage_remotion_day.py       # Bridges pipeline/output/<day>/ into media/YYYY-MM-DD/ + 1080x1080 cover cards
  render_devops_reel.py       # Legacy Python PIL Reel renderer
  render_devops_post.py       # 1080x1080 cover & image card renderer
  upload_to_github.py         # Git commit/push & raw.githubusercontent.com URL builder
media/YYYY-MM-DD/             # Public media hosted via GitHub raw URLs for Instagram Graph API
tests/                        # Unit tests for legacy pipeline and Remotion staging bridge
```

## Remotion + Python Reels Pipeline (`pipeline/`)

Setup (Node.js 20+, Python 3.11+):

```powershell
cd pipeline
npm install
python -m pip install -r requirements.txt
```

Render a full 5-Reel day (uses free `edge-tts` `en-US-AndrewNeural` when installed, or offline `pyttsx3` system voices with zero API keys, mixed with ducked BGM + timed SFX normalized to `-14 LUFS`):

```powershell
cd pipeline
node scripts/render-day.mjs --input ../content/reels_30_day_plan/day_01.json --out ./output/day-01
```

Validate all 150 scripted Reels:

```powershell
python content/reels_30_day_plan/validate_plan.py
```

Stage rendered Remotion MP4s + 1080×1080 cover cards into `media/YYYY-MM-DD/` (add `--commit` or `--push` when ready to host publicly on GitHub):

```powershell
python scripts/stage_remotion_day.py --input content/reels_30_day_plan/day_01.json --rendered-dir pipeline/output/day-01 --date 2026-12-28
```

See [pipeline/README.md](pipeline/README.md) for optional ElevenLabs, `faster-whisper`, and Charmbracelet `vhs` flags.

## Media Uploader (Legacy Queue)

Instagram's Graph API requires photos and Reels to be served from a public HTTPS URL.
This repository hosts post media under `media/YYYY-MM-DD/` and serves files via
`https://raw.githubusercontent.com/<owner>/<repo>/main/media/...`.

### Usage

```powershell
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format auto --count 5 --no-push  # render next 5 unposted topics locally
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format auto   # uses topic media_type (REELS or IMAGE)
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format reel   # force 9:16 animated Reel MP4 + 1:1 cover card JPG
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format image  # force 1:1 card JPG
.venv\Scripts\python.exe scripts/prepare_daily_post.py publish-site --count 5
.venv\Scripts\python.exe scripts/prepare_daily_post.py publish-site --topic-id <id> --cover-url <cover_raw_url>
.venv\Scripts\python.exe scripts/prepare_daily_post.py record --topic-id <id> --ig-media-id <id> --permalink <url> --media-url <raw_url> --media-type REELS --site-url <site_url>
```

For `REELS` topics, `prepare` renders both `<slug>_reel.mp4` (`raw_url`, variable concept-driven 25s+ duration) and a 1080x1080 `<slug>_cover.jpg` (`cover_raw_url`). Passing `--count 5` prepares or publishes the next 5 unposted topics in one batch (`publish-site --count 5` authenticates once and returns per-topic status + `caption` with `site_url`).

### Render a DevOps Reel

```powershell
.venv\Scripts\python.exe scripts/render_devops_reel.py --output media/2026-12-08/blue_green_deploy_reel.mp4
```

### Tests

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
