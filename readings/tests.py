from datetime import timedelta

from django.contrib.gis.geos import Point, Polygon
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from sensors.models import Sensor
from zones.models import Zone

from .models import Reading

TEST_BOUNDARY = Polygon((
    (46.60, 24.65), (46.60, 24.80), (46.75, 24.80), (46.75, 24.65), (46.60, 24.65),
))
TEST_INGEST_KEY = 'test-ingest-key'


@override_settings(INGEST_API_KEY=TEST_INGEST_KEY)
class ReadingIngestionTests(APITestCase):
    """US-2.1: POST /api/readings/ accepts a reading, validates the sensor."""

    def setUp(self):
        zone = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
        self.active_sensor = Sensor.objects.create(
            zone=zone, sensor_type=Sensor.SensorType.TRAFFIC,
            location=Point(46.6753, 24.7136), status=Sensor.Status.ACTIVE,
        )
        self.inactive_sensor = Sensor.objects.create(
            zone=zone, sensor_type=Sensor.SensorType.TRAFFIC,
            location=Point(46.6753, 24.7136), status=Sensor.Status.INACTIVE,
        )

    def post_reading(self, data, key=TEST_INGEST_KEY):
        headers = {'X-Ingest-Key': key} if key is not None else {}
        return self.client.post('/api/readings/', data, headers=headers)

    def test_valid_reading_is_created(self):
        response = self.post_reading({'sensor_id': self.active_sensor.id, 'value': 42.5})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Reading.objects.count(), 1)

    def test_timestamp_defaults_to_now_when_omitted(self):
        response = self.post_reading({'sensor_id': self.active_sensor.id, 'value': 10})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(Reading.objects.get().timestamp)

    def test_nonexistent_sensor_is_rejected(self):
        response = self.post_reading({'sensor_id': 99999, 'value': 10})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_sensor_is_rejected(self):
        response = self.post_reading({'sensor_id': self.inactive_sensor.id, 'value': 10})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_ingest_key_is_rejected(self):
        response = self.post_reading({'sensor_id': self.active_sensor.id, 'value': 10}, key=None)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Reading.objects.count(), 0)

    def test_wrong_ingest_key_is_rejected(self):
        response = self.post_reading({'sensor_id': self.active_sensor.id, 'value': 10}, key='not-the-real-key')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Reading.objects.count(), 0)

    @override_settings(INGEST_API_KEY='')
    def test_unconfigured_ingest_key_fails_closed(self):
        """If INGEST_API_KEY was never set in .env, ingestion should refuse
        everything rather than silently accepting unauthenticated requests."""
        response = self.post_reading({'sensor_id': self.active_sensor.id, 'value': 10}, key='')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class RecentReadingsQueryTests(APITestCase):
    """US-2.3: recent readings for a sensor, filtered by a time window."""

    def setUp(self):
        self.zone = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
        self.sensor = Sensor.objects.create(
            zone=self.zone, sensor_type=Sensor.SensorType.WATER, location=Point(46.6753, 24.7136),
        )
        now = timezone.now()
        self.recent = Reading.objects.create(sensor=self.sensor, value=1, timestamp=now - timedelta(minutes=5))
        self.old = Reading.objects.create(sensor=self.sensor, value=2, timestamp=now - timedelta(hours=2))
        self.supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)

    def test_only_recent_readings_are_returned(self):
        self.client.force_authenticate(self.supervisor)
        response = self.client.get(f'/api/sensors/{self.sensor.id}/readings/?minutes=10')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        values = [r['value'] for r in response.data]
        self.assertIn(self.recent.value, values)
        self.assertNotIn(self.old.value, values)

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.get(f'/api/sensors/{self.sensor.id}/readings/?minutes=10')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_operator_from_another_zone_is_blocked(self):
        other_zone = Zone.objects.create(name='Zone C', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=Polygon((
            (46.90, 24.90), (46.90, 24.95), (46.95, 24.95), (46.95, 24.90), (46.90, 24.90),
        )))
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=other_zone)
        self.client.force_authenticate(operator)

        response = self.client.get(f'/api/sensors/{self.sensor.id}/readings/?minutes=10')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_operator_with_no_zone_assigned_is_blocked(self):
        """Fail-closed check: an Operator account with no zone yet shouldn't see
        MORE than a fully-configured one — it should see nothing at all."""
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR)
        self.client.force_authenticate(operator)

        response = self.client.get(f'/api/sensors/{self.sensor.id}/readings/?minutes=10')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_non_numeric_minutes_returns_400_not_500(self):
        self.client.force_authenticate(self.supervisor)
        response = self.client.get(f'/api/sensors/{self.sensor.id}/readings/?minutes=not-a-number')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
