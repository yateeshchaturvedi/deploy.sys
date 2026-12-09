"""Mocked unit tests for scripts/devopstick_client.py."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import devopstick_client as client


class _FakeHTTPResponse:
    def __init__(self, payload: dict | str, status: int = 200) -> None:
        self.status = status
        if isinstance(payload, dict):
            self._raw = json.dumps(payload).encode("utf-8")
        else:
            self._raw = payload.encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def getcode(self) -> int:
        return self.status

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def _make_http_error(url: str, code: int, body: dict | str) -> urllib.error.HTTPError:
    raw = json.dumps(body).encode("utf-8") if isinstance(body, dict) else body.encode("utf-8")
    return urllib.error.HTTPError(url, code, f"HTTP {code}", hdrs={}, fp=io.BytesIO(raw))


def _make_valid_html(word_count: int) -> str:
    words = " ".join(f"word{i}" for i in range(word_count))
    return (
        "<h2>Why This Breaks in Prod</h2>"
        f"<p>{words}</p>"
        '<pre><code>kubectl get pods &amp;&amp; echo &lt;ok&gt;</code></pre>'
    )


class DevOpstickClientTests(unittest.TestCase):
    def test_default_constants(self) -> None:
        self.assertEqual(client.DEFAULT_API_BASE, "https://news-blog-api-mzxq.onrender.com/api")
        self.assertEqual(client.DEFAULT_SITE_URL, "https://devopstick.cloudplatformlabs.dev")
        self.assertEqual(
            client.DEFAULT_CREDENTIALS_PATH,
            Path(r"D:\Yateesh New\DevOpstick\credentials.env"),
        )

    def test_load_credentials_parses_env_without_logging_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            creds_file = Path(tmp) / "credentials.env"
            creds_file.write_text(
                '# DevOpstick admin creds\n'
                'export ADMIN_USERNAME="admin_user"\n'
                "ADMIN_PASSWORD='super-secret-password!'\n"
                "OTHER_KEY=ignored\n",
                encoding="utf-8",
            )
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
                username, password = client.load_credentials(creds_file)

            self.assertEqual((username, password), ("admin_user", "super-secret-password!"))
            self.assertEqual(stdout_buf.getvalue(), "")
            self.assertEqual(stderr_buf.getvalue(), "")

    def test_load_credentials_missing_file_or_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.env"
            with self.assertRaises(FileNotFoundError):
                client.load_credentials(missing)

            incomplete = Path(tmp) / "incomplete.env"
            incomplete.write_text("ADMIN_USERNAME=only_user\n", encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                client.load_credentials(incomplete)
            self.assertNotIn("only_user", str(ctx.exception))

    def test_count_words_from_html_strips_tags_and_unescapes(self) -> None:
        html = (
            "<h2>Title</h2>"
            "<p>Hello <strong>world</strong>!</p>"
            "<p>Check &lt;tag&gt; &amp; entities.</p>"
            "<!-- hidden comment words -->"
            "<script>var ignored = 'should not count';</script>"
        )
        # Words: Title, Hello, world, !, Check, <tag>, &, entities. => 8
        self.assertEqual(client.count_words_from_html(html), 8)
        self.assertEqual(client.count_words_from_html("   "), 0)

    def test_validate_explanation_html_accepts_all_allowed_tags_and_bounds(self) -> None:
        filler = " ".join(f"term{i}" for i in range(360))
        html = (
            "<h1>H1</h1><h2>H2</h2><h3>H3</h3><h4>H4</h4><h5>H5</h5><h6>H6</h6>"
            "<p>Text <b>b</b> <strong>s</strong> <em>e</em> <i>i</i> <u>u</u> <s>s</s><br/></p>"
            "<blockquote>Quote</blockquote>"
            "<pre><code>echo &lt;ok&gt;</code></pre>"
            "<ul><li>one</li></ul><ol><li>two</li></ol><hr/>"
            '<a href="https://devopstick.cloudplatformlabs.dev/courses">Courses</a>'
            '<img src="https://raw.githubusercontent.com/o/r/main/img.jpg" alt="cover"/>'
            "<table><thead><tr><th>K</th></tr></thead><tbody><tr><td>V</td></tr></tbody></table>"
            f"<p>{filler}</p>"
        )
        count = client.validate_explanation_html(html)
        self.assertGreaterEqual(count, 350)
        self.assertLessEqual(count, 800)

        # Boundary checks: exact 350 and exact 800
        exact_350 = "<p>" + " ".join(f"w{i}" for i in range(350)) + "</p>"
        exact_800 = "<p>" + " ".join(f"w{i}" for i in range(800)) + "</p>"
        self.assertEqual(client.validate_explanation_html(exact_350), 350)
        self.assertEqual(client.validate_explanation_html(exact_800), 800)

    def test_validate_explanation_html_rejects_word_count_and_forbidden_tags(self) -> None:
        too_short = _make_valid_html(330)
        with self.assertRaises(ValueError):
            client.validate_explanation_html(too_short)

        too_long = _make_valid_html(805)
        with self.assertRaises(ValueError):
            client.validate_explanation_html(too_long)

        for bad_tag in ("<script>alert(1)</script>", "<style>body{}</style>", '<iframe src="x"></iframe>', "<div>bad</div>"):
            with self.assertRaises(ValueError):
                client.validate_explanation_html(_make_valid_html(390) + bad_tag)

        with self.assertRaises(ValueError):
            client.validate_explanation_html(_make_valid_html(390) + '<p onclick="evil()">hi</p>')

        with self.assertRaises(ValueError):
            client.validate_explanation_html(_make_valid_html(390) + '<a href="javascript:alert(1)">x</a>')

    def test_login_posts_credentials_and_returns_token(self) -> None:
        captured: dict = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["body"] = json.loads(req.data.decode("utf-8"))
            captured["headers"] = {k.lower(): v for k, v in req.header_items()}
            captured["timeout"] = timeout
            return _FakeHTTPResponse({"token": "jwt-abc-123"})

        with patch("devopstick_client.urllib.request.urlopen", side_effect=fake_urlopen):
            token = client.login("https://api.example.com/api/", "admin", "secret-pw")

        self.assertEqual(token, "jwt-abc-123")
        self.assertEqual(captured["url"], "https://api.example.com/api/auth/login")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["body"], {"username": "admin", "password": "secret-pw"})
        self.assertEqual(captured["headers"]["content-type"], "application/json")

    def test_login_error_never_leaks_password(self) -> None:
        err = _make_http_error("https://api.example.com/api/auth/login", 400, {"msg": "Invalid credentials"})
        with patch("devopstick_client.urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RuntimeError) as ctx:
                client.login("https://api.example.com/api", "admin", "TOP_SECRET_PASS")
        self.assertNotIn("TOP_SECRET_PASS", str(ctx.exception))
        self.assertIn("400", str(ctx.exception))

    def test_build_reel_topic_payload_matches_api_schema(self) -> None:
        topic = {
            "id": "k8s-liveness-vs-readiness",
            "pillar": "KUBERNETES",
            "headline_top": "LIVENESS VS",
            "headline_accent": "READINESS PROBES",
            "subtitle": "Stop killing healthy pods under startup or downstream load",
            "command": "readinessProbe: /readyz  |  livenessProbe: /healthz",
        }
        payload = client.build_reel_topic_payload(
            topic,
            "<h2>Deep Dive</h2><p>Body</p>",
            cover_image_url="https://raw.githubusercontent.com/o/r/main/cover.jpg",
        )
        self.assertEqual(
            payload,
            {
                "title": "Liveness Vs Readiness Probes",
                "slug": "k8s-liveness-vs-readiness",
                "description": "Stop killing healthy pods under startup or downstream load",
                "content": "<h2>Deep Dive</h2><p>Body</p>",
                "code_snippet": "readinessProbe: /readyz  |  livenessProbe: /healthz",
                "cover_image_url": "https://raw.githubusercontent.com/o/r/main/cover.jpg",
                "tag": "KUBERNETES",
                "cta_label": "Explore DevOps Courses",
                "cta_url": "/courses",
                "is_published": True,
                "is_sponsored": False,
            },
        )

    def test_upsert_reel_topic_creates_on_201(self) -> None:
        calls: list[tuple[str, str, dict | None]] = []

        def fake_urlopen(req, timeout=None):
            body = json.loads(req.data.decode("utf-8")) if req.data else None
            calls.append((req.get_method(), req.full_url, body))
            self.assertEqual(req.get_header("Authorization"), "Bearer tok-1")
            return _FakeHTTPResponse({"id": 42, "slug": "k8s-liveness-vs-readiness"}, status=201)

        payload = {"title": "Test", "slug": "k8s-liveness-vs-readiness"}
        with patch("devopstick_client.urllib.request.urlopen", side_effect=fake_urlopen):
            res = client.upsert_reel_topic("https://api.example.com/api", "tok-1", payload)

        self.assertEqual(res["id"], 42)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:2], ("POST", "https://api.example.com/api/reel-topics/"))

    def test_upsert_reel_topic_updates_on_400_duplicate_slug(self) -> None:
        calls: list[tuple[str, str]] = []

        def fake_urlopen(req, timeout=None):
            method = req.get_method()
            calls.append((method, req.full_url))
            if method == "POST":
                raise _make_http_error(
                    req.full_url,
                    400,
                    {"msg": "Slug already exists, please choose a different slug."},
                )
            if method == "GET":
                return _FakeHTTPResponse({"id": 77, "slug": "k8s-liveness-vs-readiness"})
            if method == "PUT":
                self.assertEqual(req.get_header("Authorization"), "Bearer tok-1")
                return _FakeHTTPResponse({"id": 77, "slug": "k8s-liveness-vs-readiness", "updated": True})
            raise AssertionError(f"Unexpected method {method}")

        payload = {"title": "Updated", "slug": "k8s-liveness-vs-readiness"}
        with patch("devopstick_client.urllib.request.urlopen", side_effect=fake_urlopen):
            res = client.upsert_reel_topic("https://api.example.com/api/", "tok-1", payload)

        self.assertEqual(res["id"], 77)
        self.assertTrue(res["updated"])
        self.assertEqual(
            calls,
            [
                ("POST", "https://api.example.com/api/reel-topics/"),
                ("GET", "https://api.example.com/api/reel-topics/k8s-liveness-vs-readiness"),
                ("PUT", "https://api.example.com/api/reel-topics/77"),
            ],
        )

    def test_upsert_reel_topic_raises_on_non_duplicate_400(self) -> None:
        err = _make_http_error("https://api.example.com/api/reel-topics/", 400, {"msg": "Title is required"})
        with patch("devopstick_client.urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RuntimeError) as ctx:
                client.upsert_reel_topic("https://api.example.com/api", "tok-1", {"slug": "abc"})
        self.assertIn("Title is required", str(ctx.exception))

    def test_verify_public_page_returns_canonical_url_or_raises(self) -> None:
        with patch("devopstick_client.urllib.request.urlopen", return_value=_FakeHTTPResponse("<html></html>", 200)):
            url = client.verify_public_page("https://devopstick.cloudplatformlabs.dev/", "k8s-liveness-vs-readiness")
        self.assertEqual(url, "https://devopstick.cloudplatformlabs.dev/reel/k8s-liveness-vs-readiness")

        err = _make_http_error("https://devopstick.cloudplatformlabs.dev/reel/missing", 404, "Not Found")
        with patch("devopstick_client.urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RuntimeError):
                client.verify_public_page("https://devopstick.cloudplatformlabs.dev", "missing")


if __name__ == "__main__":
    unittest.main()
