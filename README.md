# instapost

Automation workspace and public media host for `@deploy.sys` Instagram posts.

## Media Uploader

Instagram's Graph API requires photos and Reels to be served from a public HTTPS URL.
This repository hosts post media under `media/YYYY-MM-DD/` and serves files via
`https://raw.githubusercontent.com/<owner>/<repo>/main/media/...`.

### Usage

```powershell
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format auto   # uses topic media_type (REELS or IMAGE)
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format reel   # force 9:16 animated Reel MP4
.venv\Scripts\python.exe scripts/prepare_daily_post.py prepare --format image  # force 1:1 card JPG
```

### Render a DevOps Reel

```powershell
.venv\Scripts\python.exe scripts/render_devops_reel.py --output media/2026-12-08/blue_green_deploy_reel.mp4
```

### Tests

```powershell
python -m unittest discover -s tests -v
```
