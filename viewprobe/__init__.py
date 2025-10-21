"""Public package interface for django-viewprobe."""

from .discovery import SimpleRoute, iter_static_gettable_patterns
from .testing import ViewProbeTestCase

__all__ = ["SimpleRoute", "ViewProbeTestCase", "iter_static_gettable_patterns"]
__version__ = "0.1.0"

