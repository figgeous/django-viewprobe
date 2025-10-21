from django.http import HttpResponse
from django.urls import path

from . import urls_success as base_urls


def staff_only_view(request):
    if request.user.is_staff:
        return HttpResponse("staff ok")
    return HttpResponse("forbidden", status=403)


urlpatterns = list(base_urls.urlpatterns) + [
    path("staff-only/", staff_only_view, name="staff-only"),
]
