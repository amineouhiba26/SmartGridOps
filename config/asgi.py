"""
ASGI entry point — the thing that actually gets run to serve the project.

WHAT IS THIS FILE? `manage.py runserver` (with `daphne` first in
INSTALLED_APPS, see settings.py) and any real deployment both ultimately
start up whatever `application` points to here. ASGI (Asynchronous Server
Gateway Interface) is the modern successor to WSGI — the difference that
actually matters for this project is that ASGI can handle a connection that
stays open indefinitely, which plain HTTP request/response can't. That's
exactly what a WebSocket is (see alerts/consumers.py), so Channels (Sprint 4)
requires ASGI.

`application` is a ProtocolTypeRouter — literally "look at what protocol this
connection is (http vs websocket) and route accordingly":
  - a normal HTTP request goes to Django exactly like it always has — same
    urls.py, same views, nothing about that path changes.
  - a WebSocket connection (URL starting with ws:// instead of http://) skips
    Django's normal view system entirely and goes to a Channels "consumer"
    instead (alerts/consumers.py's AlertConsumer, via alerts/routing.py).
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# get_asgi_application() is what loads Django's app registry (INSTALLED_APPS,
# every app's models). It MUST run before we import anything of ours below —
# alerts.routing imports alerts.consumers, which imports models, and those
# imports would fail if Django's app registry isn't ready yet. This ordering
# requirement is the one genuinely fiddly part of wiring Channels up.
django_asgi_app = get_asgi_application()

from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

from alerts.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    # AuthMiddlewareStack reads the same session cookie a normal Django login
    # sets, and populates self.scope['user'] inside the consumer with it — the
    # WebSocket equivalent of how AuthenticationMiddleware (settings.py)
    # populates request.user for ordinary views. Without this wrapper,
    # self.scope['user'] wouldn't exist at all.
    'websocket': AuthMiddlewareStack(URLRouter(websocket_urlpatterns)),
})
