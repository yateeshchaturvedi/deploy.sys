"""Instagram Comment-to-DM automation bot for `@deploy.sys` using Meta Graph API Private Replies.

Polls comments on published Reels tracked in `content/history.json` (that have a `site_url`),
deduplicates replied comment IDs in `content/replied_comments.json`, and sends a direct message
containing the matching `https://devopstick.cloudplatformlabs.dev/reel/<slug>` link.

Required env vars (never hardcode secrets):
  - IG_ACCESS_TOKEN  (Meta Page/IG token with `instagram_basic`, `instagram_manage_comments`,
                      and `instagram_manage_messages` permissions)
  - IG_USER_ID       (Instagram Business Account ID; default: 17841442545710513)

Usage:
  python scripts/comment_dm_bot.py --dry-run            # preview replies without sending DMs
  python scripts/comment_dm_bot.py                      # run one poll & reply pass
  python scripts/comment_dm_bot.py --daemon --interval 60
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAPH_BASE = "https://graph.facebook.com/v21.0"
DEFAULT_IG_USER_ID = "17841442545710513"
DEFAULT_HISTORY_PATH = REPO_ROOT / "content" / "history.json"
DEFAULT_STATE_PATH = REPO_ROOT / "content" / "replied_comments.json"


def _load_state(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(cid) for cid in data.get("replied_comment_ids", [])}


def _save_state(path: Path, replied_ids: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"replied_comment_ids": sorted(replied_ids)}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _graph_get(url: str, token: str, params: dict[str, str]) -> dict[str, Any]:
    qs = urllib.parse.urlencode({**params, "access_token": token})
    req = urllib.request.Request(f"{url}?{qs}", method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _graph_post_private_reply(ig_user_id: str, token: str, comment_id: str, message_text: str) -> dict[str, Any]:
    url = f"{GRAPH_BASE}/{ig_user_id}/messages"
    body = json.dumps(
        {
            "recipient": {"comment_id": comment_id},
            "message": {"text": message_text},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _build_dm_message(site_url: str, topic_id: str) -> str:
    pretty = topic_id.replace("-", " ").title()
    return (
        f"Here's the full deep-dive, commands, and checklist for {pretty}:\n"
        f"{site_url}\n\n"
        "Save it for your next deploy — happy to answer any questions here."
    )


def _should_reply(comment_text: str, keywords: list[str] | None) -> bool:
    if not keywords:
        return bool(comment_text.strip())
    lowered = comment_text.lower()
    return any(kw.lower() in lowered for kw in keywords)


def process_once(
    *,
    ig_user_id: str,
    token: str,
    history_path: Path,
    state_path: Path,
    keywords: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, int]:
    history = json.loads(history_path.read_text(encoding="utf-8"))
    replied = _load_state(state_path)
    seen_media: dict[str, dict[str, Any]] = {}
    for entry in history.get("posted", []):
        if entry.get("ig_media_id") and entry.get("site_url"):
            seen_media[str(entry["ig_media_id"])] = entry

    stats = {"media_checked": 0, "comments_seen": 0, "dms_sent": 0, "errors": 0}
    for media_id, entry in seen_media.items():
        stats["media_checked"] += 1
        try:
            resp = _graph_get(
                f"{GRAPH_BASE}/{media_id}/comments",
                token,
                {"fields": "id,text,username,timestamp", "limit": "50"},
            )
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            print(f"[WARN] comments fetch failed for {media_id} ({entry['topic_id']}): HTTP {exc.code} {detail}")
            stats["errors"] += 1
            continue

        for comment in resp.get("data", []):
            cid = str(comment.get("id", ""))
            text = str(comment.get("text", ""))
            username = str(comment.get("username", "unknown"))
            if not cid or cid in replied:
                continue
            stats["comments_seen"] += 1
            if not _should_reply(text, keywords):
                continue

            dm_text = _build_dm_message(str(entry["site_url"]), str(entry["topic_id"]))
            if dry_run:
                print(f"[DRY-RUN] Would DM @{username} for comment {cid} ({entry['topic_id']}): {entry['site_url']}")
                stats["dms_sent"] += 1
                continue

            try:
                _graph_post_private_reply(ig_user_id, token, cid, dm_text)
                replied.add(cid)
                stats["dms_sent"] += 1
                print(f"[SENT] DM -> @{username} (comment {cid}, {entry['topic_id']})")
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                print(f"[ERROR] DM failed for comment {cid}: HTTP {exc.code} {detail}")
                stats["errors"] += 1

    if not dry_run:
        _save_state(state_path, replied)
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Send DevOpstick links via Instagram Private Reply DM to commenters.")
    parser.add_argument("--ig-user-id", default=os.environ.get("IG_USER_ID", DEFAULT_IG_USER_ID))
    parser.add_argument("--history", type=Path, default=DEFAULT_HISTORY_PATH)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE_PATH)
    parser.add_argument("--keywords", nargs="*", default=None, help="Optional trigger keywords (omit to reply to every comment)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--daemon", action="store_true", help="Continuously poll on --interval seconds")
    parser.add_argument("--interval", type=int, default=60, help="Seconds between polls when --daemon is set")
    args = parser.parse_args(argv)

    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "Missing IG_ACCESS_TOKEN env var. Set a Meta Page/Instagram token with "
            "instagram_basic, instagram_manage_comments, and instagram_manage_messages permissions."
        )

    while True:
        stats = process_once(
            ig_user_id=args.ig_user_id,
            token=token,
            history_path=args.history,
            state_path=args.state,
            keywords=args.keywords,
            dry_run=args.dry_run,
        )
        print(f"Pass summary: {stats}")
        if not args.daemon:
            break
        time.sleep(max(15, args.interval))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
