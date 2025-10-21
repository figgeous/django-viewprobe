# django-viewprobe

Probe every parameter-less URL in your Django project with anonymous GET requests and fail fast when a view responds with an HTTP error. Use it as a smoke-test to spot broken pages before deploying.

## Installation

```bash
pip install django-viewprobe
```

## Quick start

Create a smoke test that inherits from `viewprobe.testing.ViewProbeTestCase`:

```python
from viewprobe.testing import ViewProbeTestCase


class TestAllViews(ViewProbeTestCase):
    """Runs GET requests against every static route discovered in ROOT_URLCONF."""
    pass
```

### Authenticated probes (optional)

Override `prepare_probe_data()` to create shared users once per class, and `prepare_probe_client()` to log in before probing:

```python
from django.contrib.auth import get_user_model
from viewprobe.testing import ViewProbeTestCase


class StaffViewsProbe(ViewProbeTestCase):
    @classmethod
    def prepare_probe_data(cls):
        super().prepare_probe_data()
        cls.user = get_user_model().objects.create_user(
            username="probe-staff",
            password="probe-password",
            is_staff=True,
        )

    def prepare_probe_client(self):
        client = super().prepare_probe_client()
        client.force_login(type(self).user)
        return client
```

`cleanup_probe_client()` logs the client out by default; override it if you need extra teardown.

Run the Django test runner:

```bash
python manage.py test
```

If any static route returns an HTTP status code >= 400 the test fails with contextual details:

```
FAIL: test_all_gettable_routes (tests.test_viewprobe_smoke.TestAllViews)
----------------------------------------------------------------------
AssertionError: HTTP 500 from 'health-check' at /health/
Body (first 500 chars):
Traceback (most recent call last): ...
```

## How it works

- Discovers URL patterns via `django.urls.get_resolver()`.
- Filters to `URLPattern` instances backed by `RoutePattern` without converters and `RegexPattern` instances with zero groups.
- Normalises paths (always leading with `/`) and issues anonymous `GET` requests with `follow=False`.
- Treats 2xx and 3xx responses as success; 4xx and 5xx responses trigger an assertion that includes the route name and a 500 character response-body snippet.

## Limitations (v0.1.0)

- Authenticated probes require subclass hooks; no built-in multi-persona helpers yet.
- Dynamic routes that require path parameters are skipped entirely.
- Redirects pass without being followed.
- Streaming responses are truncated to the first 500 decoded characters when reporting failures.

## Future plans

- Configurable behaviour for redirects, failure thresholds, and response snippet length.
- Auth helpers to exercise views that require login or staff access.
- Pluggable data providers so parameterised routes can be probed safely.
- Optional summary outputs and CLI entry points for CI-friendly reports.

## Development

The test suite uses Django's built-in test runner:

```bash
export DJANGO_SETTINGS_MODULE=tests.settings
python -m django test
```

For contributors who prefer pytest, install the optional test extra:

```bash
pip install -e .[test]
pytest
```

See `CHANGELOG.md` for roadmap highlights.
