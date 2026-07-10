from django.contrib.gis.geos import Point, Polygon
from django.contrib.gis.measure import D
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APITestCase

from accounts.models import User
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


class SensorListViewPermissionTests(APITestCase):
    """DoD for E5: an Operator cannot see sensors outside their own zone via the API."""

    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=Polygon((
            (46.60, 24.65), (46.60, 24.70), (46.65, 24.70), (46.65, 24.65), (46.60, 24.65),
        )))
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.INDUSTRIAL, boundary=Polygon((
            (46.65, 24.70), (46.65, 24.75), (46.70, 24.75), (46.70, 24.70), (46.65, 24.70),
        )))
        self.sensor_a = Sensor.objects.create(zone=self.zone_a, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67))
        self.sensor_b = Sensor.objects.create(zone=self.zone_b, sensor_type=Sensor.SensorType.WATER, location=Point(46.67, 24.72))

    def test_operator_only_sees_sensors_in_their_own_zone(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_a)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/sensors/')

        ids = {s['id'] for s in response.data}
        self.assertEqual(ids, {self.sensor_a.id})

    def test_admin_sees_every_sensor(self):
        admin = User.objects.create_user('admin', password='x', role=User.Role.ADMIN)
        self.client.force_authenticate(admin)

        response = self.client.get('/api/sensors/')

        ids = {s['id'] for s in response.data}
        self.assertEqual(ids, {self.sensor_a.id, self.sensor_b.id})

    def test_operator_with_no_zone_assigned_sees_nothing(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/sensors/')

        self.assertEqual(response.data, [])
