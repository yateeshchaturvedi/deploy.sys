"""Stage an image in this repository, push to GitHub, and print its raw HTTPS URL."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".ico"}
SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".mov"}
SUPPORTED_EXTENSIONS = SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_VIDEO_EXTENSIONS
_HTTPS_REMOTE_RE = re.compile(
    r"^https?://(?:[^@/]+@)?github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$"
)
_SSH_REMOTE_RE = re.compile(r"^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$")


def parse_github_remote(remote_url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub HTTPS or SSH remote URL."""
    cleaned = remote_url.strip()
    for pattern in (_HTTPS_REMOTE_RE, _SSH_REMOTE_RE):
        match = pattern.match(cleaned)
        if match:
            return match.group(1), match.group(2)
    raise ValueError(f"Unsupported GitHub remote URL: {remote_url!r}")


def build_raw_url(owner: str, repo: str, branch: str, rel_path: str) -> str:
    """Build a public raw.githubusercontent.com URL for a committed file."""
    normalized = rel_path.replace("\\", "/").lstrip("/")
    encoded_path = "/".join(quote(part) for part in normalized.split("/"))
    return f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{encoded_path}"


def _run_git(repo_root: Path, *args: str) -> str:
    """Run a git command inside repo_root and return stripped stdout."""
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _sanitize_filename(name: str) -> str:
    """Replace spaces and unsafe characters so URLs stay clean."""
    stem = Path(name).stem
    suffix = Path(name).suffix.lower()
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("_") or "post"
    return f"{safe_stem}{suffix}"


def _get_github_target(repo_root: Path, remote: str = "origin") -> tuple[str, str, str]:
    """Return (owner, repo, branch) for repo_root's GitHub remote."""
    try:
        branch = _run_git(repo_root, "symbolic-ref", "--short", "HEAD")
    except subprocess.CalledProcessError:
        branch = _run_git(repo_root, "rev-parse", "--abbrev-ref", "HEAD")
    remote_url = _run_git(repo_root, "remote", "get-url", remote)
    owner, repo = parse_github_remote(remote_url)
    return owner, repo, branch


def resolve_github_raw_url(file_path: Path, repo_root: Path, *, remote: str = "origin") -> str:
    """Compute the public GitHub raw URL for a file inside repo_root."""
    resolved_root = repo_root.resolve()
    rel_posix = file_path.resolve().relative_to(resolved_root).as_posix()
    owner, repo, branch = _get_github_target(resolved_root, remote)
    return build_raw_url(owner, repo, branch, rel_posix)


def stage_and_push_image(
    image_path: Path,
    repo_root: Path,
    *,
    post_date: str | None = None,
    remote: str = "origin",
    push: bool = True,
) -> str:
    """Copy image or video into media/<date>/, commit, optionally push, and return its raw URL."""
    src = image_path.resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Media file not found: {src}")
    if src.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported media extension {src.suffix!r}; "
            f"expected one of {sorted(SUPPORTED_EXTENSIONS)}"
        )

    day_folder = post_date or date.today().isoformat()
    dest_dir = repo_root / "media" / day_folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = dest_dir / _sanitize_filename(src.name)
    if src != dest_file.resolve():
        shutil.copy2(src, dest_file)

    rel_posix = dest_file.relative_to(repo_root).as_posix()
    _run_git(repo_root, "add", rel_posix)

    staged = _run_git(repo_root, "diff", "--cached", "--name-only")
    if staged:
        _run_git(repo_root, "commit", "-m", f"Add post media {rel_posix}")

    owner, repo, branch = _get_github_target(repo_root, remote)

    if push:
        _run_git(repo_root, "push", "-u", remote, branch)

    return build_raw_url(owner, repo, branch, rel_posix)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Upload an Instagram post image via GitHub and print its raw HTTPS URL."
    )
    parser.add_argument("image", type=Path, help="Path to the image file to upload")
    parser.add_argument("--date", help="Override YYYY-MM-DD folder under media/")
    parser.add_argument("--remote", default="origin", help="Git remote name (default: origin)")
    parser.add_argument("--no-push", action="store_true", help="Commit locally without pushing")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent.parent
    url = stage_and_push_image(
        args.image,
        repo_root,
        post_date=args.date,
        remote=args.remote,
        push=not args.no_push,
    )
    print(url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
