"""
The project's top-level URL configuration.

WHAT IS THIS FILE? Every incoming HTTP request hits this file first (Django
finds it because settings.ROOT_URLCONF points here). `urlpatterns` is a list
of (path pattern -> what handles it) rules, checked top to bottom until one
matches. When a request comes in for e.g. "/api/readings/", Django walks this
list, finds the `path('api/', include('readings.urls'))` entry, strips off
the 'api/' prefix, and hands the REST of the URL ('readings/') to
readings/urls.py to figure out from there. This "include another file's URL
patterns" pattern is how a Django project stays organized as it grows — each
app owns its own urls.py, and this file just mounts them all under a shared
'api/' prefix.

Note there's no versioning prefix (e.g. '/api/v1/') — reasonable for a
learning project with one consumer (Sprint 7's Angular app), but worth
knowing as a real-world gap: a public API generally wants one from day one,
since changing URL structure later breaks every existing client.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),  # Django's auto-generated admin site
    path('api/', include('readings.urls')),
    path('api/', include('alerts.urls')),
    path('api/', include('zones.urls')),
    path('api/', include('sensors.urls')),
    path('api/', include('incidents.urls')),
    # Note: WebSocket routing (/ws/alerts/) is NOT here — HTTP and WebSocket
    # requests are routed completely separately. See config/asgi.py.
]
