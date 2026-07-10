from django.contrib.gis.geos import Point, Polygon
from django.test import TestCase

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
