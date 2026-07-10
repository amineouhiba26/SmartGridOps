from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.gis.geos import Point, Polygon
from django.test import TransactionTestCase, override_settings

from accounts.models import User
from sensors.models import Sensor
from zones.models import Zone

from .consumers import AlertConsumer
from .models import Alert
from .realtime import broadcast_alert

TEST_BOUNDARY_A = Polygon((
    (46.60, 24.65), (46.60, 24.70), (46.65, 24.70), (46.65, 24.65), (46.60, 24.65),
))
TEST_BOUNDARY_B = Polygon((
    (46.65, 24.70), (46.65, 24.75), (46.70, 24.75), (46.70, 24.70), (46.65, 24.70),
))

# Consumer tests need a channel layer, but talking to the real Redis one is
# unnecessary here — the in-memory backend behaves the same for this purpose
# and keeps tests from leaking group state between runs.
IN_MEMORY_CHANNEL_LAYERS = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}


@override_settings(CHANNEL_LAYERS=IN_MEMORY_CHANNEL_LAYERS)
class AlertConsumerTests(TransactionTestCase):
    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY_A)
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY_B)
        self.sensor_a = Sensor.objects.create(
            zone=self.zone_a, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67),
        )
        self.operator_a = User.objects.create_user(
            'operator_a', password='x', role=User.Role.OPERATOR, zone=self.zone_a,
        )
        self.operator_b = User.objects.create_user(
            'operator_b', password='x', role=User.Role.OPERATOR, zone=self.zone_b,
        )
        self.supervisor = User.objects.create_user(
            'supervisor', password='x', role=User.Role.SUPERVISOR,
        )

    async def connect_as(self, user):
        communicator = WebsocketCommunicator(AlertConsumer.as_asgi(), '/ws/alerts/')
        communicator.scope['user'] = user
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        return communicator

    async def test_anonymous_connection_is_rejected(self):
        from django.contrib.auth.models import AnonymousUser

        communicator = WebsocketCommunicator(AlertConsumer.as_asgi(), '/ws/alerts/')
        communicator.scope['user'] = AnonymousUser()
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    async def test_operator_with_no_zone_assigned_is_rejected(self):
        """Fail-closed: a half-set-up Operator account (no zone yet) shouldn't
        fall through to the all-zones group — it should get no group at all."""
        operator_no_zone = await sync_to_async(User.objects.create_user)(
            'operator_no_zone', password='x', role=User.Role.OPERATOR,
        )
        communicator = WebsocketCommunicator(AlertConsumer.as_asgi(), '/ws/alerts/')
        communicator.scope['user'] = operator_no_zone
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    async def test_operator_only_sees_alerts_from_their_own_zone(self):
        operator_a_socket = await self.connect_as(self.operator_a)
        operator_b_socket = await self.connect_as(self.operator_b)

        alert = await sync_to_async(Alert.objects.create)(
            sensor=self.sensor_a, severity=Alert.Severity.HIGH, z_score=9.5,
        )
        await sync_to_async(broadcast_alert)(alert)

        # Zone A's operator gets it — the alert is on a Zone A sensor.
        message = await operator_a_socket.receive_json_from(timeout=1)
        self.assertEqual(message['id'], alert.id)

        # Zone B's operator does not, even though they're logged in at the same time.
        self.assertTrue(await operator_b_socket.receive_nothing(timeout=0.5))

        await operator_a_socket.disconnect()
        await operator_b_socket.disconnect()

    async def test_supervisor_sees_alerts_from_every_zone(self):
        supervisor_socket = await self.connect_as(self.supervisor)

        alert = await sync_to_async(Alert.objects.create)(
            sensor=self.sensor_a, severity=Alert.Severity.HIGH, z_score=9.5,
        )
        await sync_to_async(broadcast_alert)(alert)

        message = await supervisor_socket.receive_json_from(timeout=1)
        self.assertEqual(message['id'], alert.id)
        self.assertEqual(message['zone_id'], self.zone_a.id)

        await supervisor_socket.disconnect()
