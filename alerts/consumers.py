"""
WHAT IS A CHANNELS "CONSUMER"? The WebSocket equivalent of a Django view —
where a view handles one HTTP request and returns, a consumer handles one
WebSocket CONNECTION, which can stay open for minutes/hours and have
multiple events happen on it over that time (connect, receive messages,
disconnect). AsyncWebsocketConsumer's methods (connect/disconnect/receive)
are the hooks Channels calls automatically at each of those points — you
never call them yourself.

Routed here from config/asgi.py -> alerts/routing.py, NOT from config/
urls.py — WebSocket connections never go through Django's normal URL
resolver/view/middleware pipeline at all.
"""
import json

from channels.generic.websocket import AsyncWebsocketConsumer

from accounts.models import User

from .groups import ALL_ZONES_GROUP, zone_group


class AlertConsumer(AsyncWebsocketConsumer):
    """WebSocket at /ws/alerts/ — pushes new Alerts to the browser as they happen.

    Which "group" a connection joins depends on the logged-in user's role:
    an Operator only joins their own zone's group, so they only ever see alerts
    from that zone. A Supervisor (or Admin) joins the all-zones group instead.

    A "group" is Channels' pub/sub concept — many connections can be members
    of the same named group, and one call to channel_layer.group_send(name,
    ...) (see alerts/realtime.py) delivers that message to every one of them
    at once. Groups are created implicitly the first time something joins
    them (group_add below) — there's no group model/table anywhere.
    """

    async def connect(self):
        # Called once, automatically, the moment a client opens the
        # WebSocket — this is where we decide "let this connection in or
        # not" and "which group does it belong to."
        user = self.scope['user']
        if not user.is_authenticated:
            # AuthMiddlewareStack (config/asgi.py) still calls connect() even
            # for a logged-out visitor — it just sets scope['user'] to
            # Django's AnonymousUser instead of a real User. Rejecting here
            # is our job, same as an IsAuthenticated permission class would
            # do for an ordinary DRF view.
            await self.close()
            return

        if user.role == User.Role.OPERATOR:
            # Fails closed, matching accounts.permissions.scope_to_users_zone: an
            # Operator with no zone assigned yet gets no group at all, not the
            # all-zones one. Falling through to ALL_ZONES_GROUP here would mean a
            # half-set-up account sees more than a fully-configured Operator does.
            if not user.zone_id:
                await self.close()
                return
            self.group_name = zone_group(user.zone_id)
        else:
            self.group_name = ALL_ZONES_GROUP

        # group_add: "starting now, this specific connection (self.channel_name
        # — a unique ID Channels assigned it) is a member of self.group_name."
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        # accept(): completes the WebSocket handshake. Nothing sent before
        # this actually reaches the browser — calling close() instead (as
        # above) makes the browser see the connection attempt fail outright.
        await self.accept()

    async def disconnect(self, close_code):
        # Called automatically when the connection closes for any reason
        # (browser tab closed, network drop, we called close() ourselves).
        # Without this, a group would keep growing forever with dead
        # connections Channels can no longer actually deliver to.
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def alert_message(self, event):
        """Handles messages sent via group_send(..., {'type': 'alert.message', ...}).

        The method name isn't arbitrary — Channels derives it from the 'type'
        key in whatever dict alerts/realtime.py's broadcast_alert() sends
        (dots become underscores: 'alert.message' -> alert_message). This is
        the ONE place actual bytes go out over the wire to the browser."""
        await self.send(text_data=json.dumps(event['alert']))
