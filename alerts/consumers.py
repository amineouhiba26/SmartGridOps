import json

from channels.generic.websocket import AsyncWebsocketConsumer

from accounts.models import User

from .groups import ALL_ZONES_GROUP, zone_group


class AlertConsumer(AsyncWebsocketConsumer):
    """WebSocket at /ws/alerts/ — pushes new Alerts to the browser as they happen.

    Which "group" a connection joins depends on the logged-in user's role:
    an Operator only joins their own zone's group, so they only ever see alerts
    from that zone. A Supervisor (or Admin) joins the all-zones group instead.
    """

    async def connect(self):
        user = self.scope['user']
        if not user.is_authenticated:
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

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def alert_message(self, event):
        """Handles messages sent via group_send(..., {'type': 'alert.message', ...})."""
        await self.send(text_data=json.dumps(event['alert']))
