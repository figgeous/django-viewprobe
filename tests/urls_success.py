from django.urls import include, path, re_path

from .urls import nested_patterns, ok_view, redirect_view, streaming_view


urlpatterns = [
    path("", ok_view, name="home"),
    path("health/", ok_view, name="health-check"),
    path("target/", ok_view, name="target"),
    path("redirect/", redirect_view, name="redirect"),
    path("stream/", streaming_view, name="stream"),
    re_path(r"^regex-static/$", ok_view, name="regex-static"),
    path("nested/", include((nested_patterns, "nested"))),
]

