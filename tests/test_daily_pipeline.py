"""Unit tests for daily DevOps topic selection, card rendering, and history tracking."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import prepare_daily_post as pdp
from prepare_daily_post import (
    build_caption,
    load_history,
    main as cli_main,
    pick_next_topic,
    pick_next_topics,
    prepare_daily_batch,
    prepare_daily_post,
    publish_batch_to_site,
    publish_topic_to_site,
    record_posted,
)
from render_devops_post import render_post_card


class DailyPipelineTests(unittest.TestCase):
    def test_topics_queue_covers_at_least_30_upcoming_days(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        history = load_history(REPO_ROOT / "content" / "history.json")
        ids = [t["id"] for t in topics]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate topic IDs found in topics.json")

        posted_ids = {entry.get("topic_id") for entry in history.get("posted", [])}
        remaining = [t for t in topics if t["id"] not in posted_ids]
        plan_path = REPO_ROOT / "content" / "reels_30_day_plan" / "all_150_reels.json"
        plan_remaining: list[dict] = []
        if plan_path.is_file():
            plan_topics = json.loads(plan_path.read_text(encoding="utf-8"))
            plan_ids = [t["id"] for t in plan_topics]
            self.assertEqual(len(plan_ids), len(set(plan_ids)), "Duplicate IDs in all_150_reels.json")
            self.assertEqual(len(set(ids) & set(plan_ids)), 0, "30-day plan must not duplicate legacy topics")
            plan_remaining = [t for t in plan_topics if t["id"] not in posted_ids]
            for topic in plan_topics:
                self.assertEqual(topic.get("media_type"), "REELS")
                self.assertEqual(len(topic["points"]), 3, f"Reel {topic['id']} must have 3 points")

        combined_remaining = remaining + plan_remaining
        self.assertGreaterEqual(len(combined_remaining), 30)
        self.assertTrue(all(t.get("media_type") == "REELS" for t in combined_remaining))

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
        self.assertNotIn("Full deep-dive", cap)

    def test_build_caption_with_site_url_stays_under_limit(self) -> None:
        topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))
        for topic in topics:
            url = f"https://devopstick.cloudplatformlabs.dev/reel/{topic['id']}"
            cap = build_caption(topic, site_url=url)
            self.assertIn(url, cap)
            self.assertIn("Full deep-dive & code breakdown:", cap)
            self.assertLessEqual(len(cap), 2200)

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
            self.assertNotIn("cover_local_path", result)
            self.assertNotIn("cover_raw_url", result)

            hist_path = repo / "content" / "history.json"
            record_posted(
                hist_path,
                topic_id=result["topic_id"],
                post_date="2026-12-09",
                ig_media_id="999",
                permalink="https://www.instagram.com/p/test/",
                media_url=result["raw_url"],
                site_url="https://devopstick.cloudplatformlabs.dev/reel/docker-multistage-builds",
            )
            hist = json.loads(hist_path.read_text(encoding="utf-8"))
            self.assertEqual(len(hist["posted"]), 1)
            self.assertEqual(hist["posted"][0]["topic_id"], "docker-multistage-builds")
            self.assertEqual(
                hist["posted"][0]["site_url"],
                "https://devopstick.cloudplatformlabs.dev/reel/docker-multistage-builds",
            )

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
            self.assertTrue(result["cover_raw_url"].endswith("/k8s_liveness_vs_readiness_cover.jpg"))
            vid = Path(result["local_path"])
            self.assertTrue(vid.is_file())
            self.assertGreater(vid.stat().st_size, 500_000)

            cover = Path(result["cover_local_path"])
            self.assertTrue(cover.is_file())
            with Image.open(cover) as im:
                self.assertEqual(im.size, (1080, 1080))
                self.assertEqual(im.format, "JPEG")

    def test_publish_topic_to_site_and_cli_mocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            (repo / "content" / "explanations").mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "content" / "topics.json", repo / "content" / "topics.json")
            creds_file = Path(tmp) / "credentials.env"
            creds_file.write_text("ADMIN_USERNAME=u\nADMIN_PASSWORD=p\n", encoding="utf-8")

            topic_id = "k8s-liveness-vs-readiness"
            html_body = "<p>" + " ".join(["probe"] * 420) + "</p>"
            (repo / "content" / "explanations" / f"{topic_id}.html").write_text(html_body, encoding="utf-8")

            fake_client = types.ModuleType("devopstick_client")
            fake_client.DEFAULT_API_BASE = "https://news-blog-api-mzxq.onrender.com/api"
            fake_client.DEFAULT_SITE_URL = "https://devopstick.cloudplatformlabs.dev"
            fake_client.DEFAULT_CREDENTIALS_PATH = creds_file
            fake_client.load_credentials = MagicMock(return_value=("admin", "secret"))
            fake_client.validate_explanation_html = MagicMock(return_value=420)
            fake_client.login = MagicMock(return_value="jwt-token")
            fake_client.build_reel_topic_payload = MagicMock(
                return_value={"slug": topic_id, "title": "Liveness vs Readiness"}
            )
            fake_client.upsert_reel_topic = MagicMock(return_value={"id": 1, "slug": topic_id})
            canonical = f"https://devopstick.cloudplatformlabs.dev/reel/{topic_id}"
            fake_client.verify_public_page = MagicMock(return_value=canonical)

            cover_url = "https://raw.githubusercontent.com/octocat/deploy.sys/main/media/2026-12-09/cover.jpg"
            with patch.dict(sys.modules, {"devopstick_client": fake_client}):
                res = publish_topic_to_site(
                    repo,
                    topic_id=topic_id,
                    cover_url=cover_url,
                    creds_path=creds_file,
                )

            self.assertEqual(res["topic_id"], topic_id)
            self.assertEqual(res["slug"], topic_id)
            self.assertEqual(res["site_url"], canonical)
            self.assertEqual(res["word_count"], 420)
            self.assertIn(canonical, res["caption"])
            self.assertLessEqual(len(res["caption"]), 2200)

            fake_client.validate_explanation_html.assert_called_once_with(html_body, min_words=350, max_words=800)
            fake_client.load_credentials.assert_called_once_with(creds_file)
            fake_client.login.assert_called_once_with(fake_client.DEFAULT_API_BASE, "admin", "secret")
            fake_client.upsert_reel_topic.assert_called_once()
            fake_client.verify_public_page.assert_called_once_with(fake_client.DEFAULT_SITE_URL, topic_id)

            buf = StringIO()
            with patch.dict(sys.modules, {"devopstick_client": fake_client}), patch.object(
                pdp, "REPO_ROOT", repo
            ), redirect_stdout(buf):
                rc = cli_main(
                    [
                        "publish-site",
                        "--topic-id",
                        topic_id,
                        "--cover-url",
                        cover_url,
                        "--creds-path",
                        str(creds_file),
                    ]
                )
            self.assertEqual(rc, 0)
            printed = json.loads(buf.getvalue())
            self.assertEqual(printed["site_url"], canonical)
            self.assertEqual(printed["word_count"], 420)

    def test_publish_topic_to_site_missing_topic_or_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            (repo / "content" / "explanations").mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "content" / "topics.json", repo / "content" / "topics.json")
            fake_client = types.ModuleType("devopstick_client")
            for name in (
                "DEFAULT_API_BASE",
                "DEFAULT_SITE_URL",
                "DEFAULT_CREDENTIALS_PATH",
                "load_credentials",
                "validate_explanation_html",
                "login",
                "build_reel_topic_payload",
                "upsert_reel_topic",
                "verify_public_page",
            ):
                setattr(fake_client, name, MagicMock())

            with patch.dict(sys.modules, {"devopstick_client": fake_client}):
                with self.assertRaises(ValueError):
                    publish_topic_to_site(repo, topic_id="nonexistent-topic")
                with self.assertRaises(FileNotFoundError):
                    publish_topic_to_site(repo, topic_id="k8s-liveness-vs-readiness")

    def test_record_cli_persists_site_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            (repo / "content").mkdir(parents=True)
            (repo / "content" / "history.json").write_text('{"posted": []}\n', encoding="utf-8")

            with patch.object(pdp, "REPO_ROOT", repo), redirect_stdout(StringIO()):
                rc = cli_main(
                    [
                        "record",
                        "--topic-id",
                        "k8s-liveness-vs-readiness",
                        "--date",
                        "2026-12-09",
                        "--ig-media-id",
                        "12345",
                        "--permalink",
                        "https://www.instagram.com/reel/abc/",
                        "--media-url",
                        "https://raw.githubusercontent.com/octocat/deploy.sys/main/media/2026-12-09/reel.mp4",
                        "--media-type",
                        "REELS",
                        "--site-url",
                        "https://devopstick.cloudplatformlabs.dev/reel/k8s-liveness-vs-readiness",
                    ]
                )
            self.assertEqual(rc, 0)
            hist = json.loads((repo / "content" / "history.json").read_text(encoding="utf-8"))
            self.assertEqual(
                hist["posted"][0]["site_url"],
                "https://devopstick.cloudplatformlabs.dev/reel/k8s-liveness-vs-readiness",
            )

    def test_publish_topic_to_site_with_real_client_validation(self) -> None:
        import devopstick_client

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            (repo / "content" / "explanations").mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "content" / "topics.json", repo / "content" / "topics.json")
            creds_file = Path(tmp) / "credentials.env"
            creds_file.write_text("ADMIN_USERNAME=tester\nADMIN_PASSWORD=secretpw\n", encoding="utf-8")

            topic_id = "k8s-liveness-vs-readiness"
            html_body = "<h2>Overview</h2><p>" + " ".join(["kubernetes"] * 400) + "</p>"
            (repo / "content" / "explanations" / f"{topic_id}.html").write_text(html_body, encoding="utf-8")

            with patch.object(devopstick_client, "login", return_value="jwt-real") as mock_login, patch.object(
                devopstick_client, "upsert_reel_topic", return_value={"id": 42, "slug": topic_id}
            ) as mock_upsert, patch.object(
                devopstick_client,
                "verify_public_page",
                return_value=f"https://devopstick.cloudplatformlabs.dev/reel/{topic_id}",
            ):
                res = publish_topic_to_site(
                    repo,
                    topic_id=topic_id,
                    cover_url="https://raw.githubusercontent.com/octocat/deploy.sys/main/media/2026-12-09/cover.jpg",
                    creds_path=creds_file,
                )

            mock_login.assert_called_once_with(devopstick_client.DEFAULT_API_BASE, "tester", "secretpw")
            sent_payload = mock_upsert.call_args.args[2]
            self.assertEqual(sent_payload["slug"], topic_id)
            self.assertEqual(sent_payload["tag"], "KUBERNETES")
            self.assertEqual(res["word_count"], 401)
            self.assertEqual(res["site_url"], f"https://devopstick.cloudplatformlabs.dev/reel/{topic_id}")

    def test_publish_topic_to_site_auto_resolves_next_topic_and_cover_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            (repo / "content" / "explanations").mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "content" / "topics.json", repo / "content" / "topics.json")
            (repo / "content" / "history.json").write_text(
                '{"posted": [{"topic_id": "docker-multistage-builds"}]}\n',
                encoding="utf-8",
            )
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/octocat/deploy.sys.git"],
                cwd=repo,
                check=True,
            )

            topic_id = "k8s-liveness-vs-readiness"
            html_body = "<p>" + " ".join(["probe"] * 400) + "</p>"
            (repo / "content" / "explanations" / f"{topic_id}.html").write_text(html_body, encoding="utf-8")
            cover = repo / "media" / "2026-12-09" / "k8s_liveness_vs_readiness_cover.jpg"
            cover.parent.mkdir(parents=True)
            cover.write_bytes(b"jpg")

            creds_file = Path(tmp) / "credentials.env"
            creds_file.write_text("ADMIN_USERNAME=u\nADMIN_PASSWORD=p\n", encoding="utf-8")

            fake_client = types.ModuleType("devopstick_client")
            fake_client.DEFAULT_API_BASE = "https://news-blog-api-mzxq.onrender.com/api"
            fake_client.DEFAULT_SITE_URL = "https://devopstick.cloudplatformlabs.dev"
            fake_client.DEFAULT_CREDENTIALS_PATH = creds_file
            fake_client.load_credentials = MagicMock(return_value=("admin", "secret"))
            fake_client.validate_explanation_html = MagicMock(return_value=400)
            fake_client.login = MagicMock(return_value="jwt-token")
            fake_client.build_reel_topic_payload = MagicMock(
                return_value={"slug": topic_id, "title": "Liveness vs Readiness"}
            )
            fake_client.upsert_reel_topic = MagicMock(return_value={"id": 1, "slug": topic_id})
            canonical = f"https://devopstick.cloudplatformlabs.dev/reel/{topic_id}"
            fake_client.verify_public_page = MagicMock(return_value=canonical)

            buf = StringIO()
            with patch.dict(sys.modules, {"devopstick_client": fake_client}), patch.object(
                pdp, "REPO_ROOT", repo
            ), redirect_stdout(buf):
                rc = cli_main(["publish-site", "--creds-path", str(creds_file)])

            self.assertEqual(rc, 0)
            expected_cover_url = (
                "https://raw.githubusercontent.com/octocat/deploy.sys/main/"
                "media/2026-12-09/k8s_liveness_vs_readiness_cover.jpg"
            )
            fake_client.build_reel_topic_payload.assert_called_once()
            self.assertEqual(fake_client.build_reel_topic_payload.call_args.args[2], expected_cover_url)
            printed = json.loads(buf.getvalue())
            self.assertEqual(printed["topic_id"], topic_id)
            self.assertEqual(printed["cover_url"], expected_cover_url)
            self.assertEqual(printed["site_url"], canonical)

    def test_pick_next_topics_returns_batch_and_wraps_cleanly(self) -> None:
        topics = [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]
        history = {"posted": [{"topic_id": "a"}]}
        picked = pick_next_topics(topics, history, count=3)
        self.assertEqual([t["id"] for t in picked], ["b", "c", "d"])

        wrapped = pick_next_topics(topics, {"posted": [{"topic_id": "a"}, {"topic_id": "b"}]}, count=3)
        self.assertEqual([t["id"] for t in wrapped], ["c", "d", "a"])

    def test_prepare_and_publish_batch_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "instapost"
            (repo / "content" / "explanations").mkdir(parents=True)
            all_topics = json.loads((REPO_ROOT / "content" / "topics.json").read_text(encoding="utf-8"))[:3]
            (repo / "content" / "topics.json").write_text(json.dumps(all_topics), encoding="utf-8")
            (repo / "content" / "history.json").write_text('{"posted": []}\n', encoding="utf-8")
            for t in all_topics:
                (repo / "content" / "explanations" / f"{t['id']}.html").write_text(
                    "<p>" + " ".join(["devops"] * 400) + "</p>",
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

            def fake_render_reel(topic, out_path, **_kwargs):
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(b"mp4bytes")
                return out_path

            fake_reel_mod = types.ModuleType("render_devops_reel")
            fake_reel_mod.render_topic_reel = fake_render_reel

            buf = StringIO()
            with patch.dict(sys.modules, {"render_devops_reel": fake_reel_mod}), patch.object(
                pdp, "REPO_ROOT", repo
            ), redirect_stdout(buf):
                rc = cli_main(["prepare", "--no-push", "--count", "2", "--date", "2026-12-11"])
            self.assertEqual(rc, 0)
            prep_out = json.loads(buf.getvalue())
            self.assertEqual(prep_out["count"], 2)
            self.assertEqual([i["topic_id"] for i in prep_out["items"]], [all_topics[0]["id"], all_topics[1]["id"]])

            creds_file = Path(tmp) / "credentials.env"
            creds_file.write_text("ADMIN_USERNAME=u\nADMIN_PASSWORD=p\n", encoding="utf-8")
            fake_client = types.ModuleType("devopstick_client")
            fake_client.DEFAULT_API_BASE = "https://news-blog-api-mzxq.onrender.com/api"
            fake_client.DEFAULT_SITE_URL = "https://devopstick.cloudplatformlabs.dev"
            fake_client.DEFAULT_CREDENTIALS_PATH = creds_file
            fake_client.load_credentials = MagicMock(return_value=("admin", "secret"))
            fake_client.validate_explanation_html = MagicMock(return_value=400)
            fake_client.login = MagicMock(return_value="jwt-token")
            fake_client.build_reel_topic_payload = lambda t, _h, cover: {"slug": t["id"], "cover_image_url": cover}
            fake_client.upsert_reel_topic = MagicMock(
                side_effect=[
                    {"id": 1, "slug": all_topics[0]["id"]},
                    RuntimeError("HTTP 403 WAF"),
                    {"id": 3, "slug": all_topics[2]["id"]},
                ]
            )
            fake_client.verify_public_page = lambda base, slug: f"{base}/reel/{slug}"

            pub_buf = StringIO()
            with patch.dict(sys.modules, {"devopstick_client": fake_client}), patch.object(
                pdp, "REPO_ROOT", repo
            ), redirect_stdout(pub_buf):
                rc2 = cli_main(["publish-site", "--count", "3", "--creds-path", str(creds_file)])
            self.assertEqual(rc2, 0)
            pub_out = json.loads(pub_buf.getvalue())
            self.assertEqual(pub_out["count"], 3)
            self.assertEqual([i["status"] for i in pub_out["items"]], ["ok", "error", "ok"])
            fake_client.login.assert_called_once()


if __name__ == "__main__":
    unittest.main()
