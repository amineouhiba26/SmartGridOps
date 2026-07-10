"""
The sync-to-async bridge between "an Alert got created" (plain, ordinary
Django/Celery code) and "tell every relevant open WebSocket connection about
it" (Channels' async world). See alerts/consumers.py for the other half —
who actually receives what gets sent here, and how "which group" gets
decided when a connection first opens.
"""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .groups import ALL_ZONES_GROUP, zone_group


def broadcast_alert(alert):
    """Push a newly created Alert to the WebSocket group(s) that should see it.

    Called from detection.py, which runs inside a Celery task (plain sync code) —
    async_to_sync bridges that into the async Channels world. Channels'
    channel_layer.group_send() is itself an `async def` function; calling it
    directly from sync code would fail (or silently do nothing, depending on
    context) — async_to_sync wraps it so it can be called like a normal
    function and blocks until the send actually completes.
    """
    channel_layer = get_channel_layer()
    message = {
        # 'type': 'alert.message' isn't arbitrary — Channels takes this
        # string, replaces '.' with '_', and calls that method name on every
        # consumer in the target group(s). So this dict, sent to a group,
        # results in AlertConsumer.alert_message(self, event) being called on
        # every connection currently in that group — see alerts/consumers.py.
        'type': 'alert.message',
        'alert': {
            'id': alert.id,
            'sensor_id': alert.sensor_id,
            'zone_id': alert.sensor.zone_id,
            'severity': alert.severity,
            'z_score': round(alert.z_score, 2),
            'created_at': alert.created_at.isoformat(),
        },
    }
    # Sent to BOTH groups every time: the alert's own zone group (so an
    # Operator watching that zone sees it) AND the all-zones group (so every
    # Supervisor/Admin sees it too, regardless of which zone it's from) —
    # see alerts/groups.py and alerts/consumers.py for how a connection ends
    # up in one group or the other in the first place.
    async_to_sync(channel_layer.group_send)(zone_group(alert.sensor.zone_id), message)
    async_to_sync(channel_layer.group_send)(ALL_ZONES_GROUP, message)
