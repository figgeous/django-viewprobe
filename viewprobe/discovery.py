from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from django.urls import URLPattern, URLResolver, get_resolver
from django.urls.resolvers import RegexPattern, RoutePattern


@dataclass(frozen=True)
class SimpleRoute:
    """Lightweight representation of a static, GET-able route."""

    name: str | None
    path: str


def iter_static_gettable_patterns() -> Iterator[SimpleRoute]:
    """
    Yield all URL patterns that require no path parameters.
    """
    resolver = get_resolver()
    yield from _iter_patterns(resolver, prefix="")


def _iter_patterns(resolver: URLResolver, prefix: str) -> Iterator[SimpleRoute]:
    for pattern in resolver.url_patterns:
        if isinstance(pattern, URLPattern):
            if _is_static_pattern(pattern.pattern):
                full_path = _normalize_path(_join_raw(prefix, pattern.pattern))
                yield SimpleRoute(name=pattern.name, path=full_path)
        elif isinstance(pattern, URLResolver):
            if _is_static_pattern(pattern.pattern):
                new_prefix = _join_raw(prefix, pattern.pattern)
                yield from _iter_patterns(pattern, new_prefix)


def _is_static_pattern(pattern: RoutePattern | RegexPattern) -> bool:
    if isinstance(pattern, RoutePattern):
        return not pattern.converters
    if isinstance(pattern, RegexPattern):
        return pattern.regex.groups == 0
    return False


def _join_raw(prefix: str, pattern: RoutePattern | RegexPattern) -> str:
    fragment = _pattern_text(pattern)
    if not prefix:
        return fragment
    return prefix + fragment


def _normalize_path(raw: str) -> str:
    trimmed = raw.lstrip("^")
    trimmed = trimmed.lstrip("/")
    trimmed = trimmed.rstrip("$")
    if not trimmed:
        return "/"
    return "/" + trimmed


def _pattern_text(pattern: RoutePattern | RegexPattern) -> str:
    if isinstance(pattern, RoutePattern):
        return getattr(pattern, "_route", str(pattern))
    if isinstance(pattern, RegexPattern):
        return pattern.regex.pattern
    return str(pattern)


__all__ = ["SimpleRoute", "iter_static_gettable_patterns"]
