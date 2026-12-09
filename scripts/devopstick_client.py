"""Pure-stdlib client for publishing DevOps Reel deep-dive pages to DevOpstick."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

DEFAULT_API_BASE = "https://news-blog-api-mzxq.onrender.com/api"
DEFAULT_SITE_URL = "https://devopstick.cloudplatformlabs.dev"
DEFAULT_CREDENTIALS_PATH = Path(r"D:\Yateesh New\DevOpstick\credentials.env")
DEFAULT_TIMEOUT_SECONDS = 45.0
USER_AGENT = "DevOpstick-Client/1.0"

# Mirrors DevOpstick-API/utils/sanitizeRichText.js allowedTags.
ALLOWED_HTML_TAGS: frozenset[str] = frozenset(
    {
        "p",
        "br",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "blockquote",
        "pre",
        "code",
        "ul",
        "ol",
        "li",
        "strong",
        "b",
        "em",
        "i",
        "u",
        "s",
        "hr",
        "a",
        "img",
        "table",
        "thead",
        "tbody",
        "tr",
        "th",
        "td",
    }
)

_UNSAFE_URL_SCHEMES = ("javascript:", "vbscript:", "data:", "//")
_IGNORED_TEXT_TAGS = frozenset({"script", "style"})
_DUPLICATE_SLUG_MARKERS = ("slug", "already exists", "duplicate", "23505")


class _HtmlTextExtractor(HTMLParser):
    """Extract visible text from HTML while ignoring script/style bodies."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []
        self._ignored_tag: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        if self._ignored_tag is None and tag_lower in _IGNORED_TEXT_TAGS:
            self._ignored_tag = tag_lower
        self._chunks.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self._ignored_tag == tag.lower():
            self._ignored_tag = None
        self._chunks.append(" ")

    def handle_data(self, data: str) -> None:
        if self._ignored_tag is None:
            self._chunks.append(data)

    def get_text(self) -> str:
        return "".join(self._chunks)


class _HtmlTagValidator(HTMLParser):
    """Collect disallowed HTML tags, event handlers, and unsafe URL schemes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.disallowed_tags: list[str] = []
        self.unsafe_attrs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        if tag_lower not in ALLOWED_HTML_TAGS:
            self.disallowed_tags.append(tag_lower)
        for name, value in attrs:
            attr_lower = name.lower()
            if attr_lower.startswith("on"):
                self.unsafe_attrs.append(f"{tag_lower}[{attr_lower}]")
            if attr_lower in {"href", "src"} and value is not None:
                normalized = "".join(value.split()).lower()
                if normalized.startswith(_UNSAFE_URL_SCHEMES):
                    self.unsafe_attrs.append(f"{tag_lower}[{attr_lower}]")

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower not in ALLOWED_HTML_TAGS:
            self.disallowed_tags.append(tag_lower)


def _strip_matching_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def load_credentials(creds_path: Path = DEFAULT_CREDENTIALS_PATH) -> tuple[str, str]:
    """Load ADMIN_USERNAME and ADMIN_PASSWORD from an env file without logging secrets."""
    path = Path(creds_path)
    if not path.is_file():
        raise FileNotFoundError(f"Credentials file not found: {path}")

    parsed: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        value = _strip_matching_quotes(value.strip())
        if key:
            parsed[key] = value

    username = parsed.get("ADMIN_USERNAME", "").strip()
    password = parsed.get("ADMIN_PASSWORD", "").strip()
    if not username or not password:
        raise ValueError("Credentials file must define non-empty ADMIN_USERNAME and ADMIN_PASSWORD")
    return username, password


def count_words_from_html(html_content: str) -> int:
    """Strip HTML tags and return the number of whitespace-delimited words."""
    if not isinstance(html_content, str):
        raise TypeError("html_content must be a str")
    if not html_content.strip():
        return 0
    extractor = _HtmlTextExtractor()
    extractor.feed(html_content)
    extractor.close()
    return len(extractor.get_text().split())


def validate_explanation_html(
    html_content: str,
    *,
    min_words: int = 350,
    max_words: int = 800,
) -> int:
    """Validate allowed HTML tags/attributes and enforce [min_words, max_words] range."""
    if not isinstance(html_content, str):
        raise TypeError("html_content must be a str")
    if min_words < 0 or max_words < min_words:
        raise ValueError(f"Invalid word count bounds: min_words={min_words}, max_words={max_words}")
    if not html_content.strip():
        raise ValueError("Explanation HTML must not be empty")

    validator = _HtmlTagValidator()
    validator.feed(html_content)
    validator.close()

    if validator.disallowed_tags:
        unique_tags = ", ".join(sorted(set(validator.disallowed_tags)))
        raise ValueError(f"Disallowed HTML tag(s) found: {unique_tags}")
    if validator.unsafe_attrs:
        unique_attrs = ", ".join(sorted(set(validator.unsafe_attrs)))
        raise ValueError(f"Disallowed HTML attribute(s) or URL scheme(s) found: {unique_attrs}")

    word_count = count_words_from_html(html_content)
    if word_count < min_words or word_count > max_words:
        raise ValueError(
            f"Explanation word count {word_count} is outside allowed range [{min_words}, {max_words}]"
        )
    return word_count


def _extract_http_error_detail(exc: urllib.error.HTTPError) -> str:
    try:
        raw = exc.read().decode("utf-8", errors="replace").strip()
    except Exception:
        return str(exc.reason or "")
    if not raw:
        return str(exc.reason or "")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return raw
    if isinstance(parsed, dict):
        for key in ("msg", "message", "error"):
            val = parsed.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return raw


def _request_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    token: str | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> Any:
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    body: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw) if raw.strip() else {}


def login(api_base: str, username: str, password: str) -> str:
    """Authenticate against POST /auth/login and return the JWT token."""
    if not username or not password:
        raise ValueError("username and password must be non-empty")

    url = f"{api_base.rstrip('/')}/auth/login"
    try:
        data = _request_json(
            url,
            method="POST",
            payload={"username": username, "password": password},
        )
    except urllib.error.HTTPError as exc:
        detail = _extract_http_error_detail(exc)
        raise RuntimeError(f"Login failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Login request failed: {exc.reason}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("token"), str) or not data["token"].strip():
        raise RuntimeError("Login response did not contain a valid 'token'")
    return data["token"]


def build_reel_topic_payload(
    topic: dict[str, Any],
    explanation_html: str,
    cover_image_url: str | None = None,
) -> dict[str, Any]:
    """Build the DevOpstick /api/reel-topics payload from a topics.json entry."""
    slug = str(topic["id"]).strip()
    if not slug:
        raise ValueError("topic['id'] must be non-empty")

    raw_title = topic.get("title")
    if isinstance(raw_title, str) and raw_title.strip():
        title = raw_title.strip()
    else:
        title = f"{topic['headline_top']} {topic['headline_accent']}".strip().title()

    description = str(topic.get("description") or topic["subtitle"]).strip()
    return {
        "title": title,
        "slug": slug,
        "description": description,
        "content": explanation_html,
        "code_snippet": topic["command"],
        "cover_image_url": cover_image_url,
        "tag": topic["pillar"],
        "cta_label": "Explore DevOps Courses",
        "cta_url": "/courses",
        "is_published": True,
        "is_sponsored": False,
    }


def upsert_reel_topic(api_base: str, token: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Create a reel topic via POST /reel-topics/, or update via GET+PUT on duplicate slug 400."""
    if not token or not token.strip():
        raise ValueError("token must be non-empty")

    base = api_base.rstrip("/")
    post_url = f"{base}/reel-topics/"
    try:
        created = _request_json(post_url, method="POST", payload=payload, token=token)
        if not isinstance(created, dict):
            raise RuntimeError("Unexpected non-object JSON response from POST /reel-topics/")
        return created
    except urllib.error.HTTPError as exc:
        detail = _extract_http_error_detail(exc)
        lowered = detail.lower()
        is_duplicate_slug = exc.code == 400 and (
            not lowered.strip() or any(marker in lowered for marker in _DUPLICATE_SLUG_MARKERS)
        )
        if not is_duplicate_slug:
            raise RuntimeError(f"POST {post_url} failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"POST {post_url} failed: {exc.reason}") from exc

    slug = str(payload.get("slug") or "").strip()
    if not slug:
        raise ValueError("payload must include a non-empty 'slug' when updating an existing reel topic")

    get_url = f"{base}/reel-topics/{urllib.parse.quote(slug, safe='')}"
    try:
        existing = _request_json(get_url, method="GET", token=token)
    except urllib.error.HTTPError as exc:
        detail = _extract_http_error_detail(exc)
        raise RuntimeError(f"GET {get_url} failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GET {get_url} failed: {exc.reason}") from exc

    if not isinstance(existing, dict) or existing.get("id") is None:
        raise RuntimeError(f"GET {get_url} response missing topic 'id'")

    put_url = f"{base}/reel-topics/{urllib.parse.quote(str(existing['id']), safe='')}"
    try:
        updated = _request_json(put_url, method="PUT", payload=payload, token=token)
    except urllib.error.HTTPError as exc:
        detail = _extract_http_error_detail(exc)
        raise RuntimeError(f"PUT {put_url} failed with HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"PUT {put_url} failed: {exc.reason}") from exc

    if not isinstance(updated, dict):
        raise RuntimeError("Unexpected non-object JSON response from PUT /reel-topics/{id}")
    return updated


def verify_public_page(site_url: str, slug: str) -> str:
    """Verify GET {site_url}/reel/{slug} returns HTTP 200 OK and return its canonical URL."""
    clean_site = site_url.rstrip("/")
    clean_slug = str(slug).strip()
    if not clean_site or not clean_slug:
        raise ValueError("site_url and slug must be non-empty")

    canonical_url = f"{clean_site}/reel/{urllib.parse.quote(clean_slug, safe='')}"
    req = urllib.request.Request(
        canonical_url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT_SECONDS) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Public page verification failed for {canonical_url} with HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Public page verification failed for {canonical_url}: {exc.reason}") from exc

    if status != 200:
        raise RuntimeError(f"Expected HTTP 200 for {canonical_url}, got {status}")
    return canonical_url
