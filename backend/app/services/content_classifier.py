from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class ContentClassification:
    content_type: str
    is_url: bool
    normalized_url: str | None


def classify_content(content: str | None) -> ContentClassification:
    if content is None or not content.strip():
        return ContentClassification("empty", False, None)

    value = content.strip()

    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
    except ValueError:
        return ContentClassification("text", False, None)

    if parsed.scheme.lower() in ("http", "https") and hostname:
        return ContentClassification("url", True, value)

    if parsed.scheme:
        return ContentClassification("other_uri", False, None)

    return ContentClassification("text", False, None)
