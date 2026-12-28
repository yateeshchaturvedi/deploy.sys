"""Unit tests for scripts/comment_dm_bot.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import comment_dm_bot as bot


class CommentDmBotTests(unittest.TestCase):
    def test_keyword_matching_and_default_all_comments(self) -> None:
        self.assertTrue(bot._should_reply("SYN please!", ["syn"]))
        self.assertFalse(bot._should_reply("nice post!", ["syn"]))
        self.assertTrue(bot._should_reply("nice post!", None))
        self.assertFalse(bot._should_reply("   ", None))

    def test_process_once_deduplicates_and_sends_private_reply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            history_path = root / "history.json"
            state_path = root / "replied.json"
            history_path.write_text(
                json.dumps(
                    {
                        "posted": [
                            {
                                "topic_id": "tcp-three-way-handshake-syn-backlog",
                                "ig_media_id": "123",
                                "site_url": "https://devopstick.cloudplatformlabs.dev/reel/tcp-three-way-handshake-syn-backlog",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            state_path.write_text(json.dumps({"replied_comment_ids": ["c_old"]}), encoding="utf-8")

            fake_comments = {
                "data": [
                    {"id": "c_old", "text": "SYN", "username": "alice"},
                    {"id": "c_new", "text": "Send SYN guide", "username": "bob"},
                    {"id": "c_skip", "text": "cool video", "username": "carol"},
                ]
            }
            with (
                patch.object(bot, "_graph_get", return_value=fake_comments),
                patch.object(bot, "_graph_post_private_reply", return_value={"message_id": "m1"}) as post_mock,
            ):
                stats = bot.process_once(
                    ig_user_id="999",
                    token="tok",
                    history_path=history_path,
                    state_path=state_path,
                    keywords=["syn"],
                    dry_run=False,
                )

            self.assertEqual(stats["dms_sent"], 1)
            self.assertEqual(stats["errors"], 0)
            post_mock.assert_called_once()
            sent_args = post_mock.call_args.args
            self.assertEqual(sent_args[2], "c_new")
            self.assertIn("https://devopstick.cloudplatformlabs.dev/reel/tcp-three-way-handshake-syn-backlog", sent_args[3])
            saved = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["replied_comment_ids"], ["c_new", "c_old"])


if __name__ == "__main__":
    unittest.main()
