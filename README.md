# instapost

Automation workspace and public media host for `@deploy.sys` Instagram posts.

## Media Uploader

Instagram's Graph API requires photos and Reels to be served from a public HTTPS URL.
This repository hosts post media under `media/YYYY-MM-DD/` and serves files via
`https://raw.githubusercontent.com/<owner>/<repo>/main/media/...`.

### Usage

```powershell
python scripts/upload_to_github.py path/to/image_or_video.mp4
```

### Render a DevOps Reel

```powershell
.venv\Scripts\python.exe scripts/render_devops_reel.py --output media/2026-12-08/blue_green_deploy_reel.mp4
```

### Tests

```powershell
python -m unittest discover -s tests -v
```
