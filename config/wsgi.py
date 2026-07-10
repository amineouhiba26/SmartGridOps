"""
WSGI entry point — kept for compatibility, but NOT what actually serves this
project. Since Sprint 4 added Channels (which needs WebSocket support that
plain WSGI can't provide), config/asgi.py is the real entry point `runserver`
uses. This file is Django's default scaffolding, left in place only because
some hosting platforms/tools still expect a wsgi.py to exist even if it's
never actually invoked.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
