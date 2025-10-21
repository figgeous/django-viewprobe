from __future__ import annotations

import unittest

from django.test import TestCase

from .discovery import SimpleRoute, iter_static_gettable_patterns


class ViewProbeTestCase(TestCase):
    """
    Subclass this to automatically run GET probes against all parameter-less routes.
    """

    __test__ = False  # Prevent Django/pytest from collecting this base test case.

    body_snippet_limit: int = 500

    @classmethod
    def setUpClass(cls):
        if cls is ViewProbeTestCase:
            raise unittest.SkipTest("ViewProbeTestCase is a template; subclass it to run probes.")
        super().setUpClass()

    def test_all_gettable_routes(self) -> None:
        """
        Issue GET requests to every static route and fail fast on HTTP errors.
        """
        for route in iter_static_gettable_patterns():
            response = self.client.get(route.path, follow=False)
            if response.status_code >= 400:
                message = self._format_failure(route, response)
                self.fail(message)

    def _format_failure(self, route: SimpleRoute, response) -> str:
        name_display = f"'{route.name}'" if route.name else "<unnamed>"
        snippet = _response_snippet(response, self.body_snippet_limit)
        header = f"HTTP {response.status_code} from {name_display} at {route.path}"
        if snippet:
            return f"{header}\nBody (first {self.body_snippet_limit} chars):\n{snippet}"
        return header


def _response_snippet(response, limit: int) -> str:
    if limit <= 0:
        return ""

    if getattr(response, "streaming", False):
        parts = []
        total = 0
        charset = getattr(response, "charset", None)
        for raw in response.streaming_content:
            text = _ensure_text(raw, charset)
            if not text:
                continue
            parts.append(text)
            total += len(text)
            if total >= limit:
                break
        return "".join(parts)[:limit]

    content = getattr(response, "content", b"")
    if not content:
        return ""

    charset = getattr(response, "charset", None) or "utf-8"
    try:
        text = content.decode(charset, errors="replace")
    except (LookupError, AttributeError):
        text = content.decode("utf-8", errors="replace")
    return text[:limit]


def _ensure_text(part, charset: str | None) -> str:
    if isinstance(part, str):
        return part
    encoding = charset or "utf-8"
    try:
        return part.decode(encoding, errors="replace")
    except (LookupError, AttributeError):
        return part.decode("utf-8", errors="replace")


__all__ = ["ViewProbeTestCase"]
