"""The site's routes."""

from django.conf import settings
from django.contrib import admin
from django.urls import path, re_path
from django.views.static import serve

from . import views

urlpatterns = [
    path("", views.index),
    path("healthz", views.healthz),
    path("admin/", admin.site.urls),
]

# Uploads. No web server sits in front of the application to serve them, so
# Django does — behind the CDN it is rarely asked. Only with somewhere to serve
# from: an empty MEDIA_ROOT is the current directory, and /media/ would hand
# out the project's own files.
if settings.MEDIA_ROOT:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
