from django.contrib.gis.geos import Polygon
from django.test import TestCase

from zones.models import Zone

from .models import User

TEST_BOUNDARY = Polygon((
    (46.60, 24.65), (46.60, 24.70), (46.65, 24.70), (46.65, 24.65), (46.60, 24.65),
))


class UserRoleAndZoneTests(TestCase):
    """role/zone were added in Sprint 4 (ahead of Sprint 5's RBAC work) — every
    permission check in the project depends on these two fields behaving
    correctly, so they're worth testing directly rather than only incidentally
    through other apps' permission tests."""

    def test_default_role_is_operator(self):
        user = User.objects.create_user('someone', password='x')
        self.assertEqual(user.role, User.Role.OPERATOR)

    def test_zone_is_optional(self):
        user = User.objects.create_user('someone', password='x')
        self.assertIsNone(user.zone)

    def test_role_choices_are_exactly_operator_supervisor_admin(self):
        values = {choice for choice, _label in User.Role.choices}
        self.assertEqual(values, {'operator', 'supervisor', 'admin'})

    def test_deleting_a_zone_clears_it_from_assigned_users_instead_of_deleting_them(self):
        """zone uses on_delete=SET_NULL — deleting a Zone shouldn't take an
        Operator's whole account down with it, just unassign them."""
        zone = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=zone)

        zone.delete()
        operator.refresh_from_db()

        self.assertIsNotNone(operator.pk)  # the user still exists
        self.assertIsNone(operator.zone)  # just unassigned
