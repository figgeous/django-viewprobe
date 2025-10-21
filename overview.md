````markdown
# django-viewprobe — Project Specification (Prototype)

## 1) Name
**PyPI distribution:** `django-viewprobe`  
**Python import/package:** `viewprobe`  

---

## 2) Purpose & Scope (MVP)
Automatically verify that all **parameter-less** URLs in a Django project respond to a simple **GET** without returning an HTTP error.

**Core MVP behavior**
1. Discover all registered URL patterns.
2. Select only routes that need **no path parameters**.
3. Issue `GET` (anonymous, `follow=False`) to each.
4. **Fail** (assert) when status **≥ 400**, with a concise message naming the URL (by `url_name` if present), path, status, and a short response body snippet.

**Defer to later iterations**
- Richer authenticated scenarios (multiple personas, helper mixins).
- Excluding specific URL names/paths.
- Generating parameters/fixtures for dynamic routes.
- Redirect policy options, summaries/CLI, async probing.

---

## 3) Packaging & Dependencies
**Do _not_ vendor Django.** Instead:
- Declare a runtime dependency: **`Django>=5.0`** in `pyproject.toml`.
- The package runs _inside_ a user’s Django project (as typical for Django add-ons).

**Why this is standard**
- Third-party Django apps depend on Django rather than bundling it.
- Keeps security updates and versioning aligned with the host project.
- Minimizes wheel size; avoids licensing/maintenance pitfalls.

---

## 4) Supported Environment
- **Python:** 3.11, 3.12, 3.13
- **Django:** 5.0, 5.1+
- **OS:** Any (CI on Linux; macOS/Windows optional)
- **Databases:** None required for MVP; works with any configured DB.

---

## 5) User Experience (MVP)
### Installation
```bash
pip install django-viewprobe
````

### Minimal usage (unittest / Django test runner)

Create `tests/test_viewprobe_smoke.py` in your project:

```python
from viewprobe.testing import ViewProbeTestCase

class TestAllViews(ViewProbeTestCase):
    pass  # the inherited test method probes all parameter-less URLs
```

Run your tests:

```bash
python manage.py test
```

**Failure example**

```
FAIL: GET /health/ (name='health-check')
AssertionError: HTTP 500 from 'health-check' at /health/
Body (first 500 chars):
Traceback (most recent call last): ...
```

---

## 6) Public API (MVP)

```python
# viewprobe/testing.py
class ViewProbeTestCase(django.test.TestCase):
    """
    Subclass this to automatically run GET probes against all parameter-less routes.
    Defines one test: test_all_gettable_routes
    """

# viewprobe/discovery.py
@dataclass(frozen=True)
class SimpleRoute:
    name: str | None   # URL name or None
    path: str          # absolute path starting with '/'

def iter_static_gettable_patterns() -> Iterator[SimpleRoute]:
    """
    Yields all URL patterns that require no path kwargs (parameter-less routes).
    """
```

**MVP behavior details**

* Discovery uses `django.urls.get_resolver()`; recursively flattens `URLResolver` trees.
* Includes only `URLPattern` with:

  * `RoutePattern` where `pattern.converters` is empty.
  * `RegexPattern` with **zero groups** (MVP keeps this conservative).
* Normalizes `path` as `"/" + str(pattern).lstrip("^/").rstrip("$")`.
* GET with `follow=False`. Status 3xx is treated as **pass** (configurable later).
* For failures, include URL name, path, status, and first 500 chars of response.

---

## 7) Implementation Sketch (concise)

```python
# viewprobe/discovery.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator, List
from django.urls import get_resolver, URLPattern, URLResolver
from django.urls.resolvers import RoutePattern, RegexPattern

@dataclass(frozen=True)
class SimpleRoute:
    name: str | None
    path: str

def _flatten(patterns) -> List[URLPattern]:
    out: List[URLPattern] = []
    for p in patterns:
        if isinstance(p, URLResolver):
            out.extend(_flatten(p.url_patterns))
        elif isinstance(p, URLPattern):
            out.append(p)
    return out

def _is_paramless(pat: RoutePattern | RegexPattern) -> bool:
    if isinstance(pat, RoutePattern):
        return not pat.converters  # no <slug:...> segments
    if isinstance(pat, RegexPattern):
        return getattr(pat.regex, "groups", 0) == 0
    return False

def iter_static_gettable_patterns() -> Iterator[SimpleRoute]:
    resolver = get_resolver()
    patterns = _flatten(resolver.url_patterns)
    patterns.sort(key=lambda p: ((p.name or ""), str(p.pattern)))
    for p in patterns:
        if _is_paramless(p.pattern):
            path = "/" + str(p.pattern).lstrip("^/").rstrip("$")
            yield SimpleRoute(name=p.name, path=path)
```

```python
# viewprobe/testing.py
from __future__ import annotations
from django.test import TestCase, Client
from .discovery import iter_static_gettable_patterns

_SNIPPET = 500

class ViewProbeTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Hook for future: seed data, auth bootstrap, etc.
        pass

    def test_all_gettable_routes(self):
        client = Client()
        for route in iter_static_gettable_patterns():
            with self.subTest(name=route.name, path=route.path):
                resp = client.get(route.path, follow=False)
                if resp.status_code >= 400:
                    body = (resp.content or b"")[:_SNIPPET].decode(errors="replace")
                    raise AssertionError(
                        f"HTTP {resp.status_code} from {route.name!r} at {route.path}\n"
                        f"Body (first {_SNIPPET} chars):\n{body}"
                    )
```

---

## 8) Project Layout

```
django-viewprobe/
├─ viewprobe/
│  ├─ __init__.py
│  ├─ discovery.py
│  └─ testing.py
├─ tests/                     # for testing this package itself
│  ├─ __init__.py
│  ├─ settings.py             # minimal Django settings for package tests
│  ├─ urls.py                 # sample urlconfs (static, param, redirect, error)
│  └─ test_integration.py     # asserts probe behavior with Django runner
├─ pyproject.toml
├─ README.md
├─ LICENSE
└─ CHANGELOG.md
```

---

## 9) Testing the **package itself** (minimize dependencies)

**Default approach (no pytest):** Use Django’s built-in test discovery with `unittest`.

* Provide `tests/settings.py` (minimal INSTALLED_APPS with `"viewprobe"`, `ROOT_URLCONF="tests.urls"`, required middleware/templates).
* Run tests via Django’s runner:

```bash
# inside the repo
export DJANGO_SETTINGS_MODULE=tests.settings
python -m django test
```

This avoids extra dependencies and uses the standard Django test framework.

**Optional (popular in ecosystem):** Offer a `test` extra that enables `pytest` + `pytest-django` for contributors who prefer it, but keep it **optional**.

---

## 10) pyproject.toml (sketch)

```toml
[build-system]
requires = ["hatchling>=1.21.0"]
build-backend = "hatchling.build"

[project]
name = "django-viewprobe"
version = "0.1.0"
description = "Probe all parameter-less Django URLs with GET and fail on HTTP errors."
readme = "README.md"
license = { text = "MIT" }
requires-python = ">=3.11"
authors = [{ name = "Your Name" }]
dependencies = [
  "Django>=5.0",
]
classifiers = [
  "Framework :: Django",
  "Framework :: Django :: 5",
  "License :: OSI Approved :: MIT License",
  "Programming Language :: Python :: 3",
  "Programming Language :: Python :: 3 :: Only",
  "Programming Language :: Python :: 3.11",
  "Programming Language :: Python :: 3.12",
  "Programming Language :: Python :: 3.13",
  "Intended Audience :: Developers",
  "Topic :: Software Development :: Testing",
]

[project.optional-dependencies]
test = [
  "pytest>=8",
  "pytest-django>=4.8",
]

[tool.hatch.build.targets.wheel]
packages = ["viewprobe"]
```

---

## 11) CI (GitHub Actions) – minimal

* Matrix: Python 3.11/3.12/3.13 × Django 5.0/5.1
* Command (no pytest):

```yaml
- run: pip install -e . "Django==5.0.*"
- run: python - <<'PY'
import os, sys, django
os.environ["DJANGO_SETTINGS_MODULE"]="tests.settings"
django.setup()
from django.core.management import call_command
sys.exit(call_command("test"))
PY
```

(Repeat across Django versions in matrix.)

---

## 12) Documentation (README.md outline)

* What it does (one paragraph).
* Install & quick start (copy-paste subclass).
* How failures are reported.
* Limitations (no auth, param routes skipped, redirects considered success).
* Roadmap and how to opt into optional pytest workflow.

---

## 13) License

MIT.

---

## 14) Risks & Mitigations

* **Regex URL rendering**: MVP includes only zero-group regexes to avoid unsafe path synthesis. Documented; broaden later.
* **Auth-gated views**: Will fail with 403/302 depending on site config; acceptable for MVP and clarified in docs.
* **Middleware/CSRF**: Anonymous GET should generally pass; document exceptions until auth support is added.

---

## 15) Roadmap

* **v0.1.0 (MVP):** Param-less GET probe, clear failures, Django runner only.
* **v0.2.0:** Exclusions by name/path; config: treat 3xx as fail or follow redirects; configurable snippet length.
* **v0.3.0:** Simple auth modes (login as callable/superuser fixture).
* **v0.4.0:** Param providers per URL name (factories/fixtures); limited DB setup hooks.
* **v0.5.0:** Summary output & optional JUnit XML; CLI `python -m viewprobe`.
