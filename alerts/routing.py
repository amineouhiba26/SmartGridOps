"""
The WebSocket equivalent of urls.py — but note this is imported by config/
asgi.py, NOT included in config/urls.py. HTTP and WebSocket requests are
routed through two completely separate systems that just happen to share one
Django project.
"""
from django.urls import re_path

from .consumers import AlertConsumer

websocket_urlpatterns = [
    # .as_asgi() turns the AlertConsumer CLASS into something ASGI-callable —
    # the WebSocket parallel to how a DRF class-based view needs .as_view().
    re_path(r'ws/alerts/$', AlertConsumer.as_asgi()),
]
