"""A page, and the health check the deploy waits for."""

import os

from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache


@never_cache
def healthz(request):
    """What the deploy waits for (health.path). It asks the database: a check
    that passes because the process is alive is a green tick that means
    nothing."""
    try:
        connection.ensure_connection()
    except Exception:  # noqa: BLE001 - any failure is unhealthy
        return JsonResponse({"status": "database unreachable"}, status=503)
    return JsonResponse({"status": "ok"})


def index(request):
    return HttpResponse(
        "Hello from %s\n" % os.environ.get("VALLIC_ENVIRONMENT", "a laptop"),
        content_type="text/plain; charset=utf-8",
    )
