"""
ASGI config for config project.

Routes plain HTTP requests to Django as usual, and WebSocket connections
(currently just /ws/alerts/) to Channels consumers instead.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Must run before importing anything that touches models (routing -> consumers ->
# models) — this is what populates Django's app registry.
django_asgi_app = get_asgi_application()

from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

from alerts.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    # AuthMiddlewareStack reads the Django session cookie, so consumers can use
    # self.scope['user'] the same way a view uses request.user.
    'websocket': AuthMiddlewareStack(URLRouter(websocket_urlpatterns)),
})
