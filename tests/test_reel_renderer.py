"""Tests for deep multi-scene, variable-duration DevOps Reel rendering."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import imageio_ffmpeg

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from reel_scenes import FontSet, HEIGHT, WIDTH, build_base_background
from reel_storyboards import STORYBOARD_BUILDERS, build_storyboard
from render_devops_reel import render_topic_reel


class ReelRendererTests(unittest.TestCase):
    def test_upcoming_topics_have_variable_duration_storyboards(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        history = json.loads((REPO_ROOT / "content" / "history.json").read_text(encoding="utf-8"))
        posted = {e.get("topic_id") for e in history.get("posted", [])}
        remaining = [t for t in topics if t.get("id") not in posted]

        durations: set[float] = set()
        for topic in remaining:
            tid = topic["id"]
            self.assertIn(tid, STORYBOARD_BUILDERS, f"Missing custom storyboard for {tid}")
            sb = build_storyboard(topic, repo_root=REPO_ROOT)
            self.assertGreaterEqual(len(sb.scenes), 5, f"{tid} should have >= 5 scenes")
            self.assertGreaterEqual(sb.total_duration, 25.0, f"{tid} should be >= 25s")
            durations.add(round(sb.total_duration, 2))

        plan_path = REPO_ROOT / "content" / "reels_30_day_plan" / "all_150_reels.json"
        if plan_path.is_file():
            plan_topics = json.loads(plan_path.read_text(encoding="utf-8"))
            plan_remaining = [t for t in plan_topics if t.get("id") not in posted]
            self.assertGreater(len(remaining) + len(plan_remaining), 0)
            for topic in plan_remaining:
                self.assertGreaterEqual(len(topic.get("scenes", [])), 8, f"{topic['id']} should have >= 8 scenes")
                self.assertGreaterEqual(float(topic.get("target_duration_sec", 0)), 25.0)
                durations.add(round(float(topic["target_duration_sec"]), 2))
            self.assertGreaterEqual(len(durations), 2, "Durations should vary across reel archetypes")
        else:
            self.assertGreater(len(remaining), 0)
            self.assertGreater(len(durations), 3, "Durations should vary with topic depth, not stay fixed")

    def test_all_storyboards_render_midpoints_without_errors(self) -> None:
        import reel_scenes

        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        base_bg = build_base_background()
        fonts = FontSet()

        orig_fit = reel_scenes.fit_text
        truncated: list[tuple[str, str]] = []
        current_tid = ""

        def spy_fit(draw, text, font, max_width):  # type: ignore[no-untyped-def]
            res = orig_fit(draw, text, font, max_width)
            if res != text:
                truncated.append((current_tid, text))
            return res

        reel_scenes.fit_text = spy_fit
        try:
            for topic in topics:
                if topic["id"] not in STORYBOARD_BUILDERS:
                    continue
                current_tid = topic["id"]
                sb = build_storyboard(topic, repo_root=REPO_ROOT)
                starts = sb.scene_starts
                bounds = starts + [sb.total_duration]
                for idx in range(len(starts)):
                    mid_t = (bounds[idx] + bounds[idx + 1]) / 2.0
                    frame = sb.render_frame(base_bg, fonts, mid_t)
                    self.assertEqual(frame.size, (WIDTH, HEIGHT))
                    self.assertEqual(frame.mode, "RGB")
        finally:
            reel_scenes.fit_text = orig_fit

        self.assertEqual(truncated, [], f"Unexpected text truncation: {truncated}")

    def test_fallback_storyboard_and_duration_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "content" / "explanations").mkdir(parents=True)
            html_body = (
                "<h2>Why This Breaks in Prod</h2>"
                "<p>Unbounded retries saturate Postgres connections during brownouts.</p>"
                "<h2>Production Config</h2>"
                "<pre><code>max_retries: 3\nbackoff: exponential\njitter: full</code></pre>"
                "<h2>Common Pitfalls</h2>"
                "<ul><li><strong>Retrying 4xx:</strong> Wastes quota on client bugs.</li></ul>"
                "<h2>Pre-Deploy Checklist</h2>"
                "<ol><li>Require idempotency keys on all POST retries.</li></ol>"
            )
            (repo / "content" / "explanations" / "custom-topic.html").write_text(html_body, encoding="utf-8")

            topic = {
                "id": "custom-topic",
                "pillar": "RESILIENCE",
                "headline_top": "CUSTOM TOPIC",
                "headline_accent": "DEEP DIVE",
                "subtitle": "Ensure fallback storyboards still render deep multi-scene Reels",
                "command": "retry --backoff exponential --jitter full",
                "points": ["Rule one", "Rule two", "Rule three"],
            }
            sb_default = build_storyboard(topic, repo_root=repo)
            self.assertEqual(len(sb_default.scenes), 5)
            self.assertGreaterEqual(sb_default.total_duration, 25.0)

            sb_scaled = build_storyboard(topic, repo_root=repo, duration=29.5)
            self.assertAlmostEqual(sb_scaled.total_duration, 29.5, places=3)

    def test_render_topic_reel_outputs_valid_mp4_and_previews(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        topic = next(t for t in topics if t["id"] == "graceful-shutdown-sigterm")

        with tempfile.TemporaryDirectory() as tmp:
            out_mp4 = Path(tmp) / "graceful_shutdown.mp4"
            previews = Path(tmp) / "previews"
            render_topic_reel(topic, out_mp4, preview_dir=previews, repo_root=REPO_ROOT)

            self.assertTrue(out_mp4.is_file())
            self.assertGreater(out_mp4.stat().st_size, 500_000)

            saved_pngs = sorted(previews.glob("scene_*.png"))
            self.assertEqual(len(saved_pngs), 6)

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            probe = subprocess.run([ffmpeg, "-i", str(out_mp4)], capture_output=True, text=True)
            self.assertIn("Duration: 00:00:32.0", probe.stderr)
            self.assertRegex(probe.stderr, re.compile(r"Video: h264.*1080x1920.*30 fps"))
            self.assertIn("Audio: aac", probe.stderr)


if __name__ == "__main__":
    unittest.main()
