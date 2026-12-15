"""
Root URL configuration.

Three front ends over one application (C4 Level 2):
    /            patient web app
    /ussd/       USSD-style menu simulation
    /staff/      staff web app, reports and administration
"""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import path


def health(request):
    """
    Liveness endpoint used by monitoring to compute NFR-01 availability.
    Required by M4.
    """
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health", health, name="health"),
    path("admin/", admin.site.urls),
    # Wired up as the backlog is worked through:
    # path("", include("appointments.urls")),
    # path("ussd/", include("appointments.ussd_urls")),
    # path("staff/", include("clinic_queue.urls")),
    # path("staff/reports/", include("reporting.urls")),
    # path("staff/admin/", include("identity.urls")),
]
