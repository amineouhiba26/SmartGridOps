from django.contrib.gis.geos import Point, Polygon
from django.test import TestCase
from rest_framework.test import APITestCase

from accounts.models import User

from .models import Zone


class ZoneContainsPointTests(TestCase):
    """US-1.3: 'which zone contains point X'"""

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

    def test_zone_containing_point_is_found(self):
        point_inside = Point(46.6753, 24.7136)
        zone = Zone.objects.get(boundary__contains=point_inside)
        self.assertEqual(zone, self.zone)

    def test_no_zone_contains_a_far_away_point(self):
        point_outside = Point(0, 0)
        self.assertFalse(Zone.objects.filter(boundary__contains=point_outside).exists())


class ZoneListViewPermissionTests(APITestCase):
    """DoD for E5: an Operator cannot see zones outside their own via the API."""

    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=Polygon((
            (46.60, 24.65), (46.60, 24.70), (46.65, 24.70), (46.65, 24.65), (46.60, 24.65),
        )))
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.INDUSTRIAL, boundary=Polygon((
            (46.65, 24.70), (46.65, 24.75), (46.70, 24.75), (46.70, 24.70), (46.65, 24.70),
        )))

    def test_operator_only_sees_their_own_zone(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_a)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/zones/')

        ids = {z['id'] for z in response.data}
        self.assertEqual(ids, {self.zone_a.id})

    def test_supervisor_sees_every_zone(self):
        supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(supervisor)

        response = self.client.get('/api/zones/')

        ids = {z['id'] for z in response.data}
        self.assertEqual(ids, {self.zone_a.id, self.zone_b.id})

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.get('/api/zones/')
        self.assertEqual(response.status_code, 403)

    def test_operator_with_no_zone_assigned_sees_nothing(self):
        """Fail-closed check: a half-set-up Operator account shouldn't see MORE
        than a fully-configured one — it should see zero zones, not every zone."""
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/zones/')

        self.assertEqual(response.data, [])
