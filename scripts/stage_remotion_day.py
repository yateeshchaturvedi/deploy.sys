"""Stage Remotion-rendered `@deploy.sys` Reels into `media/YYYY-MM-DD/` with 1080x1080 cover cards.

Bridges the Remotion + Python pipeline (`pipeline/output/<day>/`) with the repository's
existing GitHub raw-URL hosting layout and Instagram caption format.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from render_devops_post import render_post_card
from upload_to_github import build_raw_url, _get_github_target, stage_and_push_image


def build_reel_caption(topic: dict[str, Any]) -> str:
    """Use scripted Instagram caption with direct DevOpstick Reel link (no duplicates)."""
    custom = str(topic.get("instagram_caption", "")).strip()
    tags = str(topic.get("hashtags", "")).strip()
    tid = str(topic.get("id", "")).strip()
    site_url = str(topic.get("site_url", "")).strip() or (
        f"https://devopstick.cloudplatformlabs.dev/reel/{tid}" if tid else ""
    )
    if custom:
        body = custom
    else:
        points = "\n".join(f"→ {pt}" for pt in topic.get("points", []))
        body = (
            f"{topic['headline_top'].title()} {topic['headline_accent'].lower()}\n\n"
            f"{topic['subtitle']}.\n\n"
            f"{points}"
        ).strip()
    if site_url and site_url not in body:
        body = f"{body}\n\nFull deep-dive & code breakdown:\n{site_url}"
    return f"{body}\n\n{tags}".strip() if tags else body


def stage_remotion_day(
    day_json: Path,
    rendered_dir: Path,
    repo_root: Path,
    *,
    post_date: str | None = None,
    push: bool = False,
    commit: bool = False,
    url_branch: str | None = None,
) -> list[dict[str, Any]]:
    """Copy `<id>.mp4` into `media/<date>/<slug>_reel.mp4`, generate `<slug>_cover.jpg`, and return manifest."""
    topics = json.loads(day_json.read_text(encoding="utf-8"))
    if not isinstance(topics, list) or not topics:
        raise ValueError(f"Expected non-empty JSON array in {day_json}")

    day = post_date or date.today().isoformat()
    media_dir = repo_root / "media" / day
    media_dir.mkdir(parents=True, exist_ok=True)

    owner = repo = branch = None
    if (repo_root / ".git").exists():
        try:
            owner, repo, branch = _get_github_target(repo_root, "origin")
        except Exception:
            owner = repo = branch = None

    manifest: list[dict[str, Any]] = []
    for topic in topics:
        tid = str(topic["id"])
        src_mp4 = rendered_dir / f"{tid}.mp4"
        if not src_mp4.is_file():
            raise FileNotFoundError(f"Missing rendered MP4 for {tid}: {src_mp4}")

        slug = tid.replace("-", "_")
        dest_mp4 = media_dir / f"{slug}_reel.mp4"
        dest_cover = media_dir / f"{slug}_cover.jpg"

        if src_mp4.resolve() != dest_mp4.resolve():
            shutil.copy2(src_mp4, dest_mp4)
        render_post_card(topic, dest_cover)

        rel_mp4 = dest_mp4.relative_to(repo_root).as_posix()
        rel_cover = dest_cover.relative_to(repo_root).as_posix()

        if commit or push:
            raw_url = stage_and_push_image(dest_mp4, repo_root, post_date=day, push=False)
            cover_raw_url = stage_and_push_image(dest_cover, repo_root, post_date=day, push=False)
            if url_branch and owner and repo:
                raw_url = build_raw_url(owner, repo, url_branch, rel_mp4)
                cover_raw_url = build_raw_url(owner, repo, url_branch, rel_cover)
        elif owner and repo and branch:
            raw_url = build_raw_url(owner, repo, url_branch or branch, rel_mp4)
            cover_raw_url = build_raw_url(owner, repo, url_branch or branch, rel_cover)
        else:
            raw_url = rel_mp4
            cover_raw_url = rel_cover

        manifest.append(
            {
                "topic_id": tid,
                "date": day,
                "slot": topic.get("slot"),
                "recommended_post_time": topic.get("recommended_post_time"),
                "media_type": "REELS",
                "local_path": str(dest_mp4),
                "cover_local_path": str(dest_cover),
                "raw_url": raw_url,
                "cover_raw_url": cover_raw_url,
                "caption": build_reel_caption(topic),
            }
        )

    if push and manifest:
        from upload_to_github import _run_git

        _, _, target_branch = _get_github_target(repo_root, "origin")
        _run_git(repo_root, "push", "-u", "origin", target_branch)

    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage Remotion-rendered Reels into media/YYYY-MM-DD/ with 1080x1080 cover cards."
    )
    parser.add_argument("--input", required=True, type=Path, help="Day JSON path (e.g. content/reels_30_day_plan/day_01.json)")
    parser.add_argument("--rendered-dir", required=True, type=Path, help="Folder containing <id>.mp4 files (e.g. pipeline/output/day-01)")
    parser.add_argument("--date", dest="post_date", default=None, help="Target media folder date (YYYY-MM-DD)")
    parser.add_argument("--commit", action="store_true", help="Commit staged media files to git")
    parser.add_argument("--push", action="store_true", help="Commit and push staged media files to origin")
    parser.add_argument("--manifest-out", type=Path, default=None, help="Optional JSON output path for the manifest")
    parser.add_argument("--url-branch", default=None, help="Override branch name used in generated raw GitHub URLs (e.g. main)")
    args = parser.parse_args(argv)

    manifest = stage_remotion_day(
        args.input.resolve(),
        args.rendered_dir.resolve(),
        REPO_ROOT,
        post_date=args.post_date,
        commit=args.commit,
        push=args.push,
        url_branch=args.url_branch,
    )
    output_text = json.dumps(manifest, indent=2, ensure_ascii=False)
    if args.manifest_out:
        args.manifest_out.parent.mkdir(parents=True, exist_ok=True)
        args.manifest_out.write_text(output_text + "\n", encoding="utf-8")
        print(f"Staged {len(manifest)} Reel(s) and wrote manifest -> {args.manifest_out}")
    else:
        print(output_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
