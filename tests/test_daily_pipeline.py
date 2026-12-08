"""Unit tests for daily DevOps topic selection, card rendering, and history tracking."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from prepare_daily_post import build_caption, load_history, pick_next_topic, prepare_daily_post, record_posted
from render_devops_post import render_post_card


class DailyPipelineTests(unittest.TestCase):
    def test_topics_queue_covers_at_least_30_upcoming_days(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        history = load_history(REPO_ROOT / "content" / "history.json")
        ids = [t["id"] for t in topics]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate topic IDs found in topics.json")

        posted_ids = {entry.get("topic_id") for entry in history.get("posted", [])}
        remaining = [t for t in topics if t["id"] not in posted_ids]
        self.assertGreaterEqual(len(remaining), 30)
        self.assertTrue(any(t.get("media_type") == "REELS" for t in remaining))
        self.assertTrue(any(t.get("media_type") == "IMAGE" for t in remaining))

        font_h1 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size=66)
        font_reel_h1 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", size=76)
        dummy_draw = ImageDraw.Draw(Image.new("RGB", (1080, 1080)))
        for topic in topics:
            self.assertIn(topic.get("media_type"), {"IMAGE", "REELS"})
            self.assertEqual(len(topic["points"]), 3, f"Topic {topic['id']} must have 3 points")
            self.assertLessEqual(
                dummy_draw.textlength(topic["headline_top"], font=font_h1),
                944,
                f"headline_top too wide for {topic['id']}",
            )
            self.assertLessEqual(
                dummy_draw.textlength(topic["headline_accent"], font=font_h1),
                944,
                f"headline_accent too wide for {topic['id']}",
            )
            self.assertLessEqual(
                dummy_draw.textlength(topic["headline_top"], font=font_reel_h1),
                960,
                f"Reel headline_top too wide for {topic['id']}",
            )
            self.assertLessEqual(
                dummy_draw.textlength(topic["headline_accent"], font=font_reel_h1),
                960,
                f"Reel headline_accent too wide for {topic['id']}",
            )

    def test_pick_next_topic_skips_already_posted(self) -> None:
        topics = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        history = {"posted": [{"topic_id": "a"}]}
        self.assertEqual(pick_next_topic(topics, history)["id"], "b")

    def test_render_post_card_creates_1080x1080_jpeg(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "card.jpg"
            render_post_card(topics[0], out)
            self.assertTrue(out.is_file())
            with Image.open(out) as im:
                self.assertEqual(im.size, (1080, 1080))
                self.assertEqual(im.format, "JPEG")

    def test_build_caption_includes_hashtags_and_points(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        cap = build_caption(topics[0])
        self.assertIn("#DeploySys", cap)
        self.assertIn(topics[0]["points"][0], cap)

    def test_prepare_and_record_end_to_end_without_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            repo.mkdir()
            (repo / "content").mkdir()
            shutil.copy2(REPO_ROOT / "content" / "topics.json", repo / "content" / "topics.json")
            (repo / "content" / "history.json").write_text('{"posted": []}\n', encoding="utf-8")

            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/octocat/deploy.sys.git"],
                cwd=repo,
                check=True,
            )

            result = prepare_daily_post(repo, post_date="2026-12-09", push=False)
            self.assertEqual(result["topic_id"], "docker-multistage-builds")
            self.assertEqual(
                result["raw_url"],
                "https://raw.githubusercontent.com/octocat/deploy.sys/main/media/2026-12-09/docker_multistage_builds.jpg",
            )
            self.assertTrue(Path(result["local_path"]).is_file())

            hist_path = repo / "content" / "history.json"
            record_posted(
                hist_path,
                topic_id=result["topic_id"],
                post_date="2026-12-09",
                ig_media_id="999",
                permalink="https://www.instagram.com/p/test/",
                media_url=result["raw_url"],
            )
            hist = json.loads(hist_path.read_text(encoding="utf-8"))
            self.assertEqual(len(hist["posted"]), 1)
            self.assertEqual(hist["posted"][0]["topic_id"], "docker-multistage-builds")

    def test_prepare_reel_end_to_end_without_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            repo.mkdir()
            (repo / "content").mkdir()
            shutil.copy2(REPO_ROOT / "content" / "topics.json", repo / "content" / "topics.json")
            (repo / "content" / "history.json").write_text(
                '{"posted": [{"topic_id": "docker-multistage-builds"}]}\n',
                encoding="utf-8",
            )

            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/octocat/deploy.sys.git"],
                cwd=repo,
                check=True,
            )

            result = prepare_daily_post(repo, post_date="2026-12-09", push=False, output_format="reel")
            self.assertEqual(result["topic_id"], "k8s-liveness-vs-readiness")
            self.assertEqual(result["media_type"], "REELS")
            self.assertTrue(result["raw_url"].endswith("/k8s_liveness_vs_readiness_reel.mp4"))
            vid = Path(result["local_path"])
            self.assertTrue(vid.is_file())
            self.assertGreater(vid.stat().st_size, 500_000)


if __name__ == "__main__":
    unittest.main()
