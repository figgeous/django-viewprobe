from django.http import HttpResponse, HttpResponseRedirect, StreamingHttpResponse
from django.urls import include, path, re_path


def ok_view(request):
    return HttpResponse("all good")


def error_view(request):
    return HttpResponse("boom", status=500)


def redirect_view(request):
    return HttpResponseRedirect("/target/")


def streaming_view(request):
    return StreamingHttpResponse(["streamed ", "content"])


def dynamic_view(request, slug):
    return HttpResponse(f"slug {slug}")


nested_patterns = [
    path("leaf/", ok_view, name="nested-leaf"),
]


urlpatterns = [
    path("", ok_view, name="home"),
    path("health/", ok_view, name="health-check"),
    path("error/", error_view, name="broken"),
    path("target/", ok_view, name="target"),
    path("redirect/", redirect_view, name="redirect"),
    path("stream/", streaming_view, name="stream"),
    path("articles/<slug:slug>/", dynamic_view, name="article-detail"),
    re_path(r"^regex-static/$", ok_view, name="regex-static"),
    re_path(r"^regex-dynamic/(?P<slug>[-\\w]+)/$", dynamic_view, name="regex-dynamic"),
    path("nested/", include((nested_patterns, "nested"))),
]

