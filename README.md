# instapost

Automation workspace and public media host for `@deploy.sys` Instagram posts.

## Image Uploader

Instagram's Graph API requires media to be served from a public HTTPS URL.
This repository hosts post images under `media/YYYY-MM-DD/` and serves them via
`https://raw.githubusercontent.com/<owner>/<repo>/main/media/...`.

### Usage

```powershell
python scripts/upload_to_github.py path/to/image.jpg
```

### Tests

```powershell
python -m unittest discover -s tests -v
```
