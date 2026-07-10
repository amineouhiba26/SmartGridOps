from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .groups import ALL_ZONES_GROUP, zone_group


def broadcast_alert(alert):
    """Push a newly created Alert to the WebSocket group(s) that should see it.

    Called from detection.py, which runs inside a Celery task (plain sync code) —
    async_to_sync bridges that into the async Channels world.
    """
    channel_layer = get_channel_layer()
    message = {
        'type': 'alert.message',  # Channels maps this to the alert_message() consumer method
        'alert': {
            'id': alert.id,
            'sensor_id': alert.sensor_id,
            'zone_id': alert.sensor.zone_id,
            'severity': alert.severity,
            'z_score': round(alert.z_score, 2),
            'created_at': alert.created_at.isoformat(),
        },
    }
    async_to_sync(channel_layer.group_send)(zone_group(alert.sensor.zone_id), message)
    async_to_sync(channel_layer.group_send)(ALL_ZONES_GROUP, message)
