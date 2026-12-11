"""Select the next unposted DevOps topic, render its card, push to GitHub, and record history."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from render_devops_post import render_post_card
from upload_to_github import resolve_github_raw_url, stage_and_push_image

VALID_FORMATS = {"auto", "image", "reel"}


def load_topics(topics_path: Path) -> list[dict[str, Any]]:
    return json.loads(topics_path.read_text(encoding="utf-8"))


def load_history(history_path: Path) -> dict[str, Any]:
    if not history_path.exists():
        return {"posted": []}
    return json.loads(history_path.read_text(encoding="utf-8"))


def pick_next_topics(
    topics: list[dict[str, Any]],
    history: dict[str, Any],
    count: int = 1,
) -> list[dict[str, Any]]:
    """Select the next `count` unposted topics in queue order (cycling cleanly if needed)."""
    if count < 1:
        raise ValueError(f"count must be >= 1, got {count}")
    if not topics:
        raise ValueError("No topics available in content/topics.json")

    posted_ids = {entry.get("topic_id") for entry in history.get("posted", [])}
    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for topic in topics:
        tid = str(topic.get("id"))
        if tid not in posted_ids and tid not in seen_ids:
            selected.append(topic)
            seen_ids.add(tid)
            if len(selected) == count:
                return selected

    # Fewer than `count` unposted topics left: cycle cleanly without repeating within one batch if possible
    start_idx = len(history.get("posted", [])) % len(topics)
    for offset in range(len(topics)):
        if len(selected) >= count:
            break
        candidate = topics[(start_idx + offset) % len(topics)]
        tid = str(candidate.get("id"))
        if tid not in seen_ids:
            selected.append(candidate)
            seen_ids.add(tid)

    while len(selected) < count:
        selected.append(topics[(start_idx + len(selected)) % len(topics)])
    return selected


def pick_next_topic(topics: list[dict[str, Any]], history: dict[str, Any]) -> dict[str, Any]:
    return pick_next_topics(topics, history, count=1)[0]


def build_caption(topic: dict[str, Any], site_url: str | None = None) -> str:
    points = "\n".join(f"→ {pt}" for pt in topic["points"])
    site_section = (
        f"\n\nFull deep-dive & code breakdown:\n{site_url.strip()}"
        if site_url and site_url.strip()
        else ""
    )
    return (
        f"{topic['headline_top'].title()} {topic['headline_accent'].lower()} 🚀\n\n"
        f"{topic['subtitle']}.\n\n"
        f"{points}\n\n"
        f"💻 Quick reference:\n{topic['command']}"
        f"{site_section}\n\n"
        f"Save this post for your next deploy and drop your go-to tip below 👇\n\n"
        f"{topic['hashtags']}"
    )


def _prepare_single_topic(
    repo_root: Path,
    topic: dict[str, Any],
    *,
    day: str,
    push: bool,
    fmt_choice: str,
    duration: float | None,
) -> dict[str, Any]:
    """Render and commit media for one topic dict."""
    if fmt_choice == "reel":
        media_type = "REELS"
    elif fmt_choice == "image":
        media_type = "IMAGE"
    else:
        media_type = str(topic.get("media_type", "IMAGE")).upper()

    slug = str(topic["id"]).replace("-", "_")
    cover_media: Path | None = None
    if media_type == "REELS":
        from render_devops_reel import render_topic_reel

        out_media = repo_root / "media" / day / f"{slug}_reel.mp4"
        render_topic_reel(topic, out_media, duration=duration, repo_root=repo_root)
        cover_media = repo_root / "media" / day / f"{slug}_cover.jpg"
        render_post_card(topic, cover_media)
    else:
        media_type = "IMAGE"
        out_media = repo_root / "media" / day / f"{slug}.jpg"
        render_post_card(topic, out_media)

    raw_url = stage_and_push_image(out_media, repo_root, post_date=day, push=push)
    result: dict[str, Any] = {
        "topic_id": topic["id"],
        "date": day,
        "media_type": media_type,
        "local_path": str(out_media),
        "raw_url": raw_url,
        "caption": build_caption(topic),
    }
    if cover_media is not None:
        cover_raw_url = stage_and_push_image(cover_media, repo_root, post_date=day, push=push)
        result["cover_local_path"] = str(cover_media)
        result["cover_raw_url"] = cover_raw_url
    return result


def prepare_daily_post(
    repo_root: Path,
    *,
    post_date: str | None = None,
    push: bool = True,
    output_format: str = "auto",
    duration: float | None = None,
    topic_id: str | None = None,
) -> dict[str, Any]:
    fmt_choice = output_format.lower()
    if fmt_choice not in VALID_FORMATS:
        raise ValueError(f"Unsupported format {output_format!r}; expected one of {sorted(VALID_FORMATS)}")

    day = post_date or date.today().isoformat()
    topics = load_topics(repo_root / "content" / "topics.json")
    if topic_id is not None:
        topic = next((t for t in topics if t.get("id") == topic_id), None)
        if topic is None:
            raise ValueError(f"Topic ID {topic_id!r} not found in content/topics.json")
    else:
        history = load_history(repo_root / "content" / "history.json")
        topic = pick_next_topic(topics, history)

    return _prepare_single_topic(
        repo_root,
        topic,
        day=day,
        push=push,
        fmt_choice=fmt_choice,
        duration=duration,
    )


def prepare_daily_batch(
    repo_root: Path,
    *,
    count: int = 5,
    post_date: str | None = None,
    push: bool = True,
    output_format: str = "auto",
    duration: float | None = None,
) -> list[dict[str, Any]]:
    """Render and stage the next `count` unposted topics, pushing once at the end if requested."""
    fmt_choice = output_format.lower()
    if fmt_choice not in VALID_FORMATS:
        raise ValueError(f"Unsupported format {output_format!r}; expected one of {sorted(VALID_FORMATS)}")

    day = post_date or date.today().isoformat()
    topics = load_topics(repo_root / "content" / "topics.json")
    history = load_history(repo_root / "content" / "history.json")
    selected = pick_next_topics(topics, history, count=count)

    results = [
        _prepare_single_topic(
            repo_root,
            topic,
            day=day,
            push=False,
            fmt_choice=fmt_choice,
            duration=duration,
        )
        for topic in selected
    ]
    if push and results:
        from upload_to_github import _get_github_target, _run_git

        _, _, branch = _get_github_target(repo_root, "origin")
        _run_git(repo_root, "push", "-u", "origin", branch)
    return results


def _resolve_cover_url(
    repo_root: Path,
    topic: dict[str, Any],
    *,
    post_date: str | None = None,
) -> str | None:
    """Resolve the public GitHub raw URL for a prepared topic cover/image card if present."""
    if not (repo_root / ".git").exists():
        return None

    media_root = repo_root / "media"
    if not media_root.is_dir():
        return None

    slug = str(topic["id"]).replace("-", "_")
    filenames = (f"{slug}_cover.jpg", f"{slug}.jpg")
    day_dir = media_root / (post_date or date.today().isoformat())
    search_dirs = [day_dir]
    if post_date is None:
        search_dirs.extend(
            sorted((p for p in media_root.iterdir() if p.is_dir() and p != day_dir), reverse=True)
        )

    for folder in search_dirs:
        for name in filenames:
            candidate = folder / name
            if candidate.is_file():
                return resolve_github_raw_url(candidate, repo_root)
    return None


def _publish_single_topic_to_site(
    repo_root: Path,
    topic: dict[str, Any],
    *,
    cover_url: str | None = None,
    post_date: str | None = None,
    token: str | None = None,
    creds_path: Path | None = None,
    api_base: str | None = None,
    site_base_url: str | None = None,
) -> dict[str, Any]:
    """Validate explanation HTML, publish/update one topic on DevOpstick, and verify its URL."""
    from devopstick_client import (
        DEFAULT_API_BASE,
        DEFAULT_CREDENTIALS_PATH,
        DEFAULT_SITE_URL,
        build_reel_topic_payload,
        load_credentials,
        login,
        upsert_reel_topic,
        validate_explanation_html,
        verify_public_page,
    )

    resolved_topic_id = str(topic["id"])
    explanation_path = repo_root / "content" / "explanations" / f"{resolved_topic_id}.html"
    if not explanation_path.is_file():
        raise FileNotFoundError(f"Explanation HTML not found: {explanation_path}")
    explanation_html = explanation_path.read_text(encoding="utf-8")
    word_count = validate_explanation_html(explanation_html, min_words=350, max_words=800)

    resolved_cover_url = (
        cover_url if cover_url is not None else _resolve_cover_url(repo_root, topic, post_date=post_date)
    )

    resolved_api_base = api_base or DEFAULT_API_BASE
    if token is None:
        resolved_creds = creds_path if creds_path is not None else DEFAULT_CREDENTIALS_PATH
        username, password = load_credentials(resolved_creds)
        token = login(resolved_api_base, username, password)

    payload = build_reel_topic_payload(topic, explanation_html, resolved_cover_url)
    upserted = upsert_reel_topic(resolved_api_base, token, payload)

    slug = str(upserted.get("slug") or payload.get("slug") or resolved_topic_id)
    resolved_site_url = site_base_url or DEFAULT_SITE_URL
    public_url = verify_public_page(resolved_site_url, slug)

    return {
        "topic_id": resolved_topic_id,
        "slug": slug,
        "cover_url": resolved_cover_url,
        "site_url": public_url,
        "word_count": word_count,
        "caption": build_caption(topic, site_url=public_url),
    }


def publish_topic_to_site(
    repo_root: Path,
    *,
    topic_id: str | None = None,
    cover_url: str | None = None,
    post_date: str | None = None,
    creds_path: Path | None = None,
    api_base: str | None = None,
    site_base_url: str | None = None,
) -> dict[str, Any]:
    """Validate explanation HTML, publish/update the topic on DevOpstick, and verify its public URL."""
    topics = load_topics(repo_root / "content" / "topics.json")
    if topic_id is None:
        history = load_history(repo_root / "content" / "history.json")
        topic = pick_next_topic(topics, history)
    else:
        topic = next((t for t in topics if t.get("id") == topic_id), None)
        if topic is None:
            raise ValueError(f"Topic ID {topic_id!r} not found in content/topics.json")

    return _publish_single_topic_to_site(
        repo_root,
        topic,
        cover_url=cover_url,
        post_date=post_date,
        creds_path=creds_path,
        api_base=api_base,
        site_base_url=site_base_url,
    )


def publish_batch_to_site(
    repo_root: Path,
    *,
    count: int = 5,
    post_date: str | None = None,
    creds_path: Path | None = None,
    api_base: str | None = None,
    site_base_url: str | None = None,
) -> list[dict[str, Any]]:
    """Validate and publish the next `count` unposted topics to DevOpstick using one login."""
    from devopstick_client import (
        DEFAULT_API_BASE,
        DEFAULT_CREDENTIALS_PATH,
        load_credentials,
        login,
    )

    topics = load_topics(repo_root / "content" / "topics.json")
    history = load_history(repo_root / "content" / "history.json")
    selected = pick_next_topics(topics, history, count=count)

    resolved_creds = creds_path if creds_path is not None else DEFAULT_CREDENTIALS_PATH
    username, password = load_credentials(resolved_creds)
    resolved_api_base = api_base or DEFAULT_API_BASE
    token = login(resolved_api_base, username, password)

    results: list[dict[str, Any]] = []
    for topic in selected:
        tid = str(topic["id"])
        try:
            res = _publish_single_topic_to_site(
                repo_root,
                topic,
                post_date=post_date,
                token=token,
                creds_path=resolved_creds,
                api_base=resolved_api_base,
                site_base_url=site_base_url,
            )
            res["status"] = "ok"
            results.append(res)
        except Exception as exc:
            results.append({"topic_id": tid, "status": "error", "error": str(exc)})
    return results


def record_posted(
    history_path: Path,
    *,
    topic_id: str,
    post_date: str,
    ig_media_id: str,
    permalink: str,
    media_url: str,
    media_type: str = "IMAGE",
    site_url: str | None = None,
) -> None:
    history = load_history(history_path)
    entry: dict[str, Any] = {
        "topic_id": topic_id,
        "date": post_date,
        "media_type": media_type,
        "ig_media_id": ig_media_id,
        "permalink": permalink,
        "media_url": media_url,
    }
    if site_url:
        entry["site_url"] = site_url
    history.setdefault("posted", []).append(entry)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare or record daily DevOps Instagram posts.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    prep = sub.add_parser("prepare", help="Render next topic card or Reel and stage/push to GitHub")
    prep.add_argument("--date", help="Override YYYY-MM-DD folder")
    prep.add_argument("--no-push", action="store_true", help="Commit locally without pushing")
    prep.add_argument(
        "--format",
        choices=sorted(VALID_FORMATS),
        default="auto",
        help="Media format: auto (use topic media_type), image, or reel",
    )
    prep.add_argument(
        "--duration",
        type=float,
        default=None,
        help="Optional target Reel duration in seconds (defaults to topic storyboard duration)",
    )
    prep.add_argument(
        "--topic-id",
        default=None,
        help="Optional specific topic ID from content/topics.json",
    )
    prep.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of unposted topics to prepare (default: 1)",
    )

    pub = sub.add_parser("publish-site", help="Publish topic explanation to DevOpstick and verify live URL")
    pub.add_argument(
        "--topic-id",
        default=None,
        help="Topic ID from content/topics.json (defaults to next unposted topic)",
    )
    pub.add_argument(
        "--cover-url",
        default=None,
        help="Public cover image URL (auto-resolved from media/ when omitted)",
    )
    pub.add_argument(
        "--date",
        default=None,
        help="Optional YYYY-MM-DD media folder when auto-resolving cover image",
    )
    pub.add_argument("--creds-path", type=Path, default=None, help="Override DevOpstick credentials.env path")
    pub.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of unposted topics to publish to DevOpstick (default: 1)",
    )

    rec = sub.add_parser("record", help="Record a published post in content/history.json")
    rec.add_argument("--topic-id", required=True)
    rec.add_argument("--date", default=date.today().isoformat())
    rec.add_argument("--ig-media-id", required=True)
    rec.add_argument("--permalink", required=True)
    rec.add_argument("--media-url", required=True)
    rec.add_argument("--media-type", default="IMAGE")
    rec.add_argument("--site-url", default=None, help="Canonical DevOpstick article URL")

    args = parser.parse_args(argv)
    if args.cmd == "prepare":
        if args.count > 1 and args.topic_id is None:
            items = prepare_daily_batch(
                REPO_ROOT,
                count=args.count,
                post_date=args.date,
                push=not args.no_push,
                output_format=args.format,
                duration=args.duration,
            )
            print(json.dumps({"count": len(items), "items": items}, indent=2))
        else:
            payload = prepare_daily_post(
                REPO_ROOT,
                post_date=args.date,
                push=not args.no_push,
                output_format=args.format,
                duration=args.duration,
                topic_id=args.topic_id,
            )
            print(json.dumps(payload, indent=2))
    elif args.cmd == "publish-site":
        if args.count > 1 and args.topic_id is None:
            items = publish_batch_to_site(
                REPO_ROOT,
                count=args.count,
                post_date=args.date,
                creds_path=args.creds_path,
            )
            print(json.dumps({"count": len(items), "items": items}, indent=2))
            if items and all(item.get("status") == "error" for item in items):
                return 1
        else:
            payload = publish_topic_to_site(
                REPO_ROOT,
                topic_id=args.topic_id,
                cover_url=args.cover_url,
                post_date=args.date,
                creds_path=args.creds_path,
            )
            print(json.dumps(payload, indent=2))
    elif args.cmd == "record":
        record_posted(
            REPO_ROOT / "content" / "history.json",
            topic_id=args.topic_id,
            post_date=args.date,
            ig_media_id=args.ig_media_id,
            permalink=args.permalink,
            media_url=args.media_url,
            media_type=args.media_type,
            site_url=args.site_url,
        )
        print("Recorded post in content/history.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
