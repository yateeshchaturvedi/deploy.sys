"""Unit tests for scripts/upload_to_github.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from upload_to_github import build_raw_url, parse_github_remote, resolve_github_raw_url, stage_and_push_image


class UploadToGitHubTests(unittest.TestCase):
    def test_parse_https_remote_with_git_suffix(self) -> None:
        self.assertEqual(
            parse_github_remote("https://github.com/octocat/instapost.git"),
            ("octocat", "instapost"),
        )

    def test_parse_https_remote_without_git_suffix(self) -> None:
        self.assertEqual(
            parse_github_remote("https://github.com/octocat/instapost/"),
            ("octocat", "instapost"),
        )

    def test_parse_ssh_remote(self) -> None:
        self.assertEqual(
            parse_github_remote("git@github.com:octocat/instapost.git"),
            ("octocat", "instapost"),
        )

    def test_parse_invalid_remote_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_github_remote("https://gitlab.com/octocat/instapost.git")

    def test_build_raw_url(self) -> None:
        url = build_raw_url("octocat", "instapost", "main", "media/2026-12-08/my post.jpg")
        self.assertEqual(
            url,
            "https://raw.githubusercontent.com/octocat/instapost/main/media/2026-12-08/my%20post.jpg",
        )

    def test_stage_image_commits_locally_and_returns_raw_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/octocat/instapost.git"],
                cwd=repo,
                check=True,
            )

            sample_img = tmp_path / "cicd post.jpg"
            sample_img.write_bytes(b"\xff\xd8\xff\xe0dummy-jpeg")

            url = stage_and_push_image(
                sample_img,
                repo,
                post_date="2026-12-08",
                push=False,
            )
            self.assertEqual(
                url,
                "https://raw.githubusercontent.com/octocat/instapost/main/media/2026-12-08/cicd_post.jpg",
            )
            self.assertTrue((repo / "media" / "2026-12-08" / "cicd_post.jpg").is_file())

    def test_stage_video_commits_locally_and_returns_raw_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/octocat/instapost.git"],
                cwd=repo,
                check=True,
            )

            sample_vid = tmp_path / "deploy reel.mp4"
            sample_vid.write_bytes(b"\x00\x00\x00\x18ftypmp42")

            url = stage_and_push_image(
                sample_vid,
                repo,
                post_date="2026-12-08",
                push=False,
            )
            self.assertEqual(
                url,
                "https://raw.githubusercontent.com/octocat/instapost/main/media/2026-12-08/deploy_reel.mp4",
            )
            self.assertTrue((repo / "media" / "2026-12-08" / "deploy_reel.mp4").is_file())

    def test_resolve_github_raw_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/octocat/instapost.git"],
                cwd=repo,
                check=True,
            )
            media = repo / "media" / "2026-12-09" / "cover.jpg"
            media.parent.mkdir(parents=True)
            media.write_bytes(b"jpg")
            self.assertEqual(
                resolve_github_raw_url(media, repo),
                "https://raw.githubusercontent.com/octocat/instapost/main/media/2026-12-09/cover.jpg",
            )

    def test_rejects_unsupported_extension(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bad_file = tmp_path / "notes.txt"
            bad_file.write_text("hello", encoding="utf-8")
            with self.assertRaises(ValueError):
                stage_and_push_image(bad_file, tmp_path, push=False)


if __name__ == "__main__":
    unittest.main()
