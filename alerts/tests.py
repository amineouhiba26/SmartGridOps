from datetime import timedelta

from django.contrib.gis.geos import Point, Polygon
from django.test import TestCase
from django.utils import timezone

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
