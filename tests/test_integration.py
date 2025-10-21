import unittest

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from viewprobe.discovery import iter_static_gettable_patterns
from viewprobe.testing import ViewProbeTestCase


class DiscoveryTests(SimpleTestCase):
    def test_iter_static_gettable_patterns(self):
        routes = list(iter_static_gettable_patterns())
        names_and_paths = {(route.name, route.path) for route in routes}

        expected = {
            ("home", "/"),
            ("health-check", "/health/"),
            ("target", "/target/"),
            ("redirect", "/redirect/"),
            ("stream", "/stream/"),
            ("regex-static", "/regex-static/"),
            ("nested-leaf", "/nested/leaf/"),
        }

        for item in expected:
            self.assertIn(item, names_and_paths)

        unexpected_names = {"article-detail", "regex-dynamic"}
        self.assertTrue(unexpected_names.isdisjoint({name for name, _ in names_and_paths}))


class ProbeCaseTests(TestCase):
    @override_settings(ROOT_URLCONF="tests.urls_success")
    def test_probe_passes_when_all_routes_are_healthy(self):
        probe_case = type("HealthyProbe", (ViewProbeTestCase,), {})
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(probe_case)
        result = unittest.TestResult()
        suite.run(result)
        self.assertFalse(result.failures)
        self.assertFalse(result.errors)

    def test_probe_failure_includes_status_and_body_snippet(self):
        probe_case = type("FailingProbe", (ViewProbeTestCase,), {})
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(probe_case)
        result = unittest.TestResult()
        suite.run(result)

        self.assertEqual(len(result.failures), 1)
        failure_output = result.failures[0][1]
        self.assertIn("HTTP 500 from 'broken' at /error/", failure_output)
        self.assertIn("Body (first 500 chars):", failure_output)
        self.assertIn("boom", failure_output)
        self.assertFalse(result.errors)

    @override_settings(ROOT_URLCONF="tests.urls_auth")
    def test_probe_can_force_login_via_hooks(self):
        user_model = get_user_model()

        class StaffProbe(ViewProbeTestCase):
            @classmethod
            def prepare_probe_data(cls):
                super().prepare_probe_data()
                cls.user = user_model.objects.create_user(
                    username="staff", password="pass", is_staff=True
                )

            def prepare_probe_client(self):
                client = super().prepare_probe_client()
                client.force_login(type(self).user)
                return client

        suite = unittest.defaultTestLoader.loadTestsFromTestCase(StaffProbe)
        result = unittest.TestResult()
        suite.run(result)
        self.assertFalse(result.failures)
        self.assertFalse(result.errors)
