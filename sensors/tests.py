from django.contrib.gis.geos import Point, Polygon
from django.contrib.gis.measure import D
from django.core.exceptions import ValidationError
from django.test import TestCase

from zones.models import Zone

from .models import Sensor


class SensorZoneValidationTests(TestCase):
    """US-1.2: a sensor's location must fall within its assigned zone."""

    def setUp(self):
        self.zone = Zone.objects.create(
            name='Test Zone',
            zone_type=Zone.ZoneType.RESIDENTIAL,
            boundary=Polygon((
                (46.60, 24.65),
                (46.60, 24.80),
                (46.75, 24.80),
                (46.75, 24.65),
                (46.60, 24.65),
            )),
        )

    def test_sensor_inside_zone_is_saved(self):
        sensor = Sensor.objects.create(
            zone=self.zone, sensor_type=Sensor.SensorType.WATER,
            location=Point(46.6753, 24.7136),
        )
        self.assertIsNotNone(sensor.pk)

    def test_sensor_outside_zone_is_rejected(self):
        with self.assertRaises(ValidationError):
            Sensor.objects.create(
                zone=self.zone, sensor_type=Sensor.SensorType.WATER,
                location=Point(0, 0),
            )


class SensorsWithinDistanceTests(TestCase):
    """US-1.3: 'which sensors are within N meters of a point'"""

    def setUp(self):
        zone = Zone.objects.create(
            name='Test Zone',
            zone_type=Zone.ZoneType.RESIDENTIAL,
            boundary=Polygon((
                (46.60, 24.65),
                (46.60, 24.80),
                (46.75, 24.80),
                (46.75, 24.65),
                (46.60, 24.65),
            )),
        )
        self.reference_point = Point(46.6753, 24.7136)
        # About 90m north of the reference point.
        self.near_sensor = Sensor.objects.create(
            zone=zone, sensor_type=Sensor.SensorType.TRAFFIC,
            location=Point(46.6753, 24.7145),
        )
        # About 7.7km away — same zone, but far from the reference point.
        self.far_sensor = Sensor.objects.create(
            zone=zone, sensor_type=Sensor.SensorType.ENERGY,
            location=Point(46.70, 24.78),
        )

    def test_finds_only_the_nearby_sensor(self):
        nearby = Sensor.objects.filter(location__distance_lte=(self.reference_point, D(m=500)))
        self.assertIn(self.near_sensor, nearby)
        self.assertNotIn(self.far_sensor, nearby)
