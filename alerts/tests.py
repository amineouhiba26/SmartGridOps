from datetime import timedelta

from django.contrib.gis.geos import Point, Polygon
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from readings.models import Reading
from sensors.models import Sensor
from zones.models import Zone

from .detection import run_anomaly_scan, scan_sensor_for_anomaly
from .models import Alert

TEST_BOUNDARY = Polygon((
    (46.60, 24.65), (46.60, 24.80), (46.75, 24.80), (46.75, 24.65), (46.60, 24.65),
))

# A calm baseline (small noise around 3.5) with one deliberate spike as the most
# recent reading — this is what --inject-anomaly produces, just with fixed numbers
# so the test doesn't depend on wall-clock time or randomness.
BASELINE_VALUES = [3.4, 3.6, 3.5, 3.4, 3.6, 3.5, 3.4, 3.6, 3.5]
SPIKE_VALUE = 60.0


class AnomalyDetectionTests(TestCase):
    """US-3.1/US-3.2: spike detection + duplicate suppression."""

    def setUp(self):
        zone = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
        self.sensor = Sensor.objects.create(
            zone=zone, sensor_type=Sensor.SensorType.WATER, location=Point(46.6753, 24.7136),
        )
        self.now = timezone.now()

    def seed_baseline(self, values):
        # Oldest first, spaced 5 minutes apart, all well inside the last hour.
        for i, value in enumerate(reversed(values), start=1):
            Reading.objects.create(sensor=self.sensor, value=value, timestamp=self.now - timedelta(minutes=5 * i))

    def test_spike_creates_exactly_one_alert(self):
        self.seed_baseline(BASELINE_VALUES)
        Reading.objects.create(sensor=self.sensor, value=SPIKE_VALUE, timestamp=self.now)

        alert = scan_sensor_for_anomaly(self.sensor)

        self.assertIsNotNone(alert)
        self.assertEqual(Alert.objects.filter(sensor=self.sensor).count(), 1)
        self.assertEqual(alert.status, Alert.Status.OPEN)

    def test_second_scan_does_not_duplicate_the_alert(self):
        self.seed_baseline(BASELINE_VALUES)
        Reading.objects.create(sensor=self.sensor, value=SPIKE_VALUE, timestamp=self.now)

        scan_sensor_for_anomaly(self.sensor)
        second_result = scan_sensor_for_anomaly(self.sensor)

        self.assertIsNone(second_result)
        self.assertEqual(Alert.objects.filter(sensor=self.sensor).count(), 1)

    def test_normal_reading_creates_no_alert(self):
        self.seed_baseline(BASELINE_VALUES)
        Reading.objects.create(sensor=self.sensor, value=3.5, timestamp=self.now)

        alert = scan_sensor_for_anomaly(self.sensor)

        self.assertIsNone(alert)
        self.assertEqual(Alert.objects.count(), 0)

    def test_not_enough_history_creates_no_alert(self):
        Reading.objects.create(sensor=self.sensor, value=3.5, timestamp=self.now - timedelta(minutes=1))
        Reading.objects.create(sensor=self.sensor, value=999.0, timestamp=self.now)

        alert = scan_sensor_for_anomaly(self.sensor)

        self.assertIsNone(alert)

    def test_run_anomaly_scan_skips_inactive_sensors(self):
        self.sensor.status = Sensor.Status.INACTIVE
        self.sensor.save()
        self.seed_baseline(BASELINE_VALUES)
        Reading.objects.create(sensor=self.sensor, value=SPIKE_VALUE, timestamp=self.now)

        new_alerts = run_anomaly_scan()

        self.assertEqual(new_alerts, [])

    def test_database_rejects_a_second_open_alert_for_the_same_sensor(self):
        """The real guarantee behind duplicate suppression is this DB constraint,
        not just detection.py's Python-level check — see alerts/models.py's Meta.
        This proves the constraint itself exists and works, independent of
        whichever Python code path happens to call Alert.objects.create()."""
        Alert.objects.create(sensor=self.sensor, severity=Alert.Severity.HIGH, z_score=5.0)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Alert.objects.create(sensor=self.sensor, severity=Alert.Severity.HIGH, z_score=5.0)

    def test_resolved_alerts_dont_block_a_new_open_one(self):
        """The unique constraint only applies to status='open' — a sensor that
        already had an alert resolved can get a fresh one."""
        old = Alert.objects.create(sensor=self.sensor, severity=Alert.Severity.HIGH, z_score=5.0)
        old.status = Alert.Status.RESOLVED
        old.save()

        new = Alert.objects.create(sensor=self.sensor, severity=Alert.Severity.HIGH, z_score=5.0)

        self.assertIsNotNone(new.pk)


class AlertListViewTests(APITestCase):
    """US-4.3 groundwork: the same role/zone scoping the WebSocket groups use,
    available as a plain REST endpoint for initial load / polling fallback."""

    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.INDUSTRIAL, boundary=Polygon((
            (46.75, 24.65), (46.75, 24.80), (46.90, 24.80), (46.90, 24.65), (46.75, 24.65),
        )))
        sensor_a = Sensor.objects.create(zone=self.zone_a, sensor_type=Sensor.SensorType.WATER, location=Point(46.6753, 24.7136))
        sensor_b = Sensor.objects.create(zone=self.zone_b, sensor_type=Sensor.SensorType.WATER, location=Point(46.8, 24.7))
        self.alert_a = Alert.objects.create(sensor=sensor_a, severity=Alert.Severity.HIGH, z_score=8.0)
        self.alert_b = Alert.objects.create(sensor=sensor_b, severity=Alert.Severity.HIGH, z_score=9.0)

    def test_operator_only_sees_their_zones_alerts(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_a)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/alerts/')

        ids = {a['id'] for a in response.data}
        self.assertEqual(ids, {self.alert_a.id})

    def test_supervisor_sees_every_zones_alerts(self):
        supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(supervisor)

        response = self.client.get('/api/alerts/')

        ids = {a['id'] for a in response.data}
        self.assertEqual(ids, {self.alert_a.id, self.alert_b.id})

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.get('/api/alerts/')
        self.assertEqual(response.status_code, 403)


class AlertResolveViewTests(APITestCase):
    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.INDUSTRIAL, boundary=Polygon((
            (46.75, 24.65), (46.75, 24.80), (46.90, 24.80), (46.90, 24.65), (46.75, 24.65),
        )))
        sensor_a = Sensor.objects.create(zone=self.zone_a, sensor_type=Sensor.SensorType.WATER, location=Point(46.6753, 24.7136))
        self.alert = Alert.objects.create(sensor=sensor_a, severity=Alert.Severity.HIGH, z_score=8.0)

    def test_operator_can_resolve_an_alert_in_their_own_zone(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_a)
        self.client.force_authenticate(operator)

        response = self.client.post(f'/api/alerts/{self.alert.id}/resolve/')

        self.assertEqual(response.status_code, 200)
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.status, Alert.Status.RESOLVED)

    def test_operator_cannot_resolve_an_alert_in_another_zone(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_b)
        self.client.force_authenticate(operator)

        response = self.client.post(f'/api/alerts/{self.alert.id}/resolve/')

        self.assertEqual(response.status_code, 403)
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.status, Alert.Status.OPEN)
