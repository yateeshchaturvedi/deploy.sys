# instapost

Automation workspace and public media host for `@deploy.sys` Instagram posts.

## Media Uploader

Instagram's Graph API requires photos and Reels to be served from a public HTTPS URL.
This repository hosts post media under `media/YYYY-MM-DD/` and serves files via
`https://raw.githubusercontent.com/<owner>/<repo>/main/media/...`.

### Usage

```powershell
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format auto   # uses topic media_type (REELS or IMAGE)
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format reel   # force 9:16 animated Reel MP4 + 1:1 cover card JPG
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format image  # force 1:1 card JPG
.venv\Scripts\python.exe scripts/prepare_daily_post.py publish-site
.venv\Scripts\python.exe scripts/prepare_daily_post.py publish-site --topic-id <id> --cover-url <cover_raw_url>
.venv\Scripts\python.exe scripts/prepare_daily_post.py record --topic-id <id> --ig-media-id <id> --permalink <url> --media-url <raw_url> --media-type REELS --site-url <site_url>
```

For `REELS` topics, `prepare` renders both `<slug>_reel.mp4` (`raw_url`) and a 1080x1080 `<slug>_cover.jpg` (`cover_raw_url`). `publish-site` (with no arguments, it auto-selects the next unposted topic and resolves its cover URL from `media/`) validates `content/explanations/<topic_id>.html` (350–800 words), upserts the topic on DevOpstick, verifies the public `/reel/<slug>` page returns HTTP 200, and outputs JSON containing the updated Instagram `caption` with `site_url`.

### Render a DevOps Reel

```powershell
.venv\Scripts\python.exe scripts/render_devops_reel.py --output media/2026-12-08/blue_green_deploy_reel.mp4
```

### Tests

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
