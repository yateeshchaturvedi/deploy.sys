"""Validate and publish Remotion 30-day Reel deep-dive pages to devopstick.cloudplatformlabs.dev."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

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


def publish_day_to_site(
    day_json: Path,
    repo_root: Path,
    *,
    manifest_path: Path | None = None,
    creds_path: Path = DEFAULT_CREDENTIALS_PATH,
    api_base: str = DEFAULT_API_BASE,
    site_url: str = DEFAULT_SITE_URL,
    update_history: bool = True,
) -> list[dict[str, Any]]:
    topics = json.loads(day_json.read_text(encoding="utf-8"))
    if not isinstance(topics, list) or not topics:
        raise ValueError(f"Expected non-empty JSON array in {day_json}")

    manifest_map: dict[str, dict[str, Any]] = {}
    manifest_data: list[dict[str, Any]] = []
    if manifest_path and manifest_path.is_file():
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_map = {str(e["topic_id"]): e for e in manifest_data}

    username, password = load_credentials(creds_path)
    token = login(api_base, username, password)

    results: list[dict[str, Any]] = []
    for topic in topics:
        tid = str(topic["id"])
        html_path = repo_root / "content" / "explanations" / f"{tid}.html"
        if not html_path.is_file():
            results.append({"topic_id": tid, "status": "error", "error": f"Missing {html_path}"})
            continue

        try:
            html_content = html_path.read_text(encoding="utf-8")
            wc = validate_explanation_html(html_content, min_words=350, max_words=800)
            cover_url = manifest_map.get(tid, {}).get("cover_raw_url")
            payload = build_reel_topic_payload(topic, html_content, cover_url)
            upserted = upsert_reel_topic(api_base, token, payload)
            slug = str(upserted.get("slug") or payload["slug"])
            public_url = verify_public_page(site_url, slug)
            if tid in manifest_map:
                manifest_map[tid]["site_url"] = public_url
            results.append(
                {
                    "topic_id": tid,
                    "status": "ok",
                    "slug": slug,
                    "site_url": public_url,
                    "word_count": wc,
                    "cover_url": cover_url,
                }
            )
        except Exception as exc:
            results.append({"topic_id": tid, "status": "error", "error": str(exc)})

    if manifest_path and manifest_data:
        manifest_path.write_text(json.dumps(manifest_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if update_history:
        history_path = repo_root / "content" / "history.json"
        if history_path.is_file():
            history = json.loads(history_path.read_text(encoding="utf-8"))
            url_by_id = {r["topic_id"]: r["site_url"] for r in results if r.get("status") == "ok"}
            changed = False
            for entry in history.get("posted", []):
                tid = entry.get("topic_id")
                if tid in url_by_id and entry.get("site_url") != url_by_id[tid]:
                    entry["site_url"] = url_by_id[tid]
                    changed = True
            if changed:
                history_path.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")

    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish a day's Remotion Reels deep-dives to DevOpstick.")
    parser.add_argument("--input", required=True, type=Path, help="e.g. content/reels_30_day_plan/day_01.json")
    parser.add_argument("--manifest", type=Path, default=None, help="e.g. content/reels_30_day_plan/day_01_manifest.json")
    parser.add_argument("--creds", type=Path, default=DEFAULT_CREDENTIALS_PATH)
    parser.add_argument("--no-history-update", action="store_true")
    args = parser.parse_args(argv)

    results = publish_day_to_site(
        args.input.resolve(),
        REPO_ROOT,
        manifest_path=args.manifest.resolve() if args.manifest else None,
        creds_path=args.creds,
        update_history=not args.no_history_update,
    )
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0 if all(r.get("status") == "ok" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
