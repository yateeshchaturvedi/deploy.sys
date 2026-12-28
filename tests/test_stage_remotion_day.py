"""Unit tests for staging Remotion-rendered Reels into media/YYYY-MM-DD/."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from stage_remotion_day import build_reel_caption, stage_remotion_day


class StageRemotionDayTests(unittest.TestCase):
    def test_build_reel_caption_prefers_scripted_caption_and_tags(self) -> None:
        topic = {
            "instagram_caption": "Line one.\nLine two.",
            "hashtags": "#DevOps #DeploySys",
            "headline_top": "IGNORED",
            "headline_accent": "IGNORED",
            "subtitle": "Ignored",
            "points": ["a", "b", "c"],
        }
        cap = build_reel_caption(topic)
        self.assertEqual(cap, "Line one.\nLine two.\n\n#DevOps #DeploySys")

    def test_stage_remotion_day_copies_mp4_and_renders_cover(self) -> None:
        day1 = json.loads((REPO_ROOT / "content" / "reels_30_day_plan" / "day_01.json").read_text(encoding="utf-8"))
        sample_topic = day1[0]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            day_json = tmp_root / "day.json"
            day_json.write_text(json.dumps([sample_topic]), encoding="utf-8")

            rendered_dir = tmp_root / "rendered"
            rendered_dir.mkdir()
            fake_mp4 = rendered_dir / f"{sample_topic['id']}.mp4"
            fake_mp4.write_bytes(b"fake-mp4-bytes")

            manifest = stage_remotion_day(
                day_json,
                rendered_dir,
                tmp_root,
                post_date="2026-12-28",
                commit=False,
                push=False,
            )
            self.assertEqual(len(manifest), 1)
            entry = manifest[0]
            self.assertEqual(entry["topic_id"], sample_topic["id"])
            self.assertEqual(entry["media_type"], "REELS")
            self.assertEqual(entry["recommended_post_time"], "09:00")
            self.assertTrue(Path(entry["local_path"]).is_file())
            cover_path = Path(entry["cover_local_path"])
            self.assertTrue(cover_path.is_file())
            with Image.open(cover_path) as im:
                self.assertEqual(im.size, (1080, 1080))
                self.assertEqual(im.format, "JPEG")


if __name__ == "__main__":
    unittest.main()
