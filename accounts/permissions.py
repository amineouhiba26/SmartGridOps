from rest_framework.permissions import BasePermission

from .models import User


class IsSupervisorOrAdmin(BasePermission):
    """For actions Operators shouldn't be able to do at all (e.g. creating an Incident)."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in (User.Role.SUPERVISOR, User.Role.ADMIN))


def scope_to_users_zone(user, queryset, zone_lookup):
    """Filter a queryset down to one zone for Operators; everyone else sees it all.

    zone_lookup is the ORM path from the queryset's model to a zone id — e.g. 'id'
    on Zone itself, 'zone_id' on Sensor, 'sensor__zone_id' on Reading/Alert.

    Fails CLOSED: an Operator with no zone assigned yet (a real, supported state —
    Sprint 1's Sensor/Zone models allow it) sees NOTHING, not everything. The
    alternative (falling through to "show it all") would mean a half-set-up
    account is temporarily more powerful than a fully-configured one, which is
    backwards for a permissions system.
    """
    if user.role == User.Role.OPERATOR:
        if not user.zone_id:
            return queryset.none()
        return queryset.filter(**{zone_lookup: user.zone_id}).distinct()
    return queryset


def user_can_access_zone(user, zone_id):
    """Single-object version of scope_to_users_zone, for detail views/actions.

    Same fail-closed rule: an Operator with no zone assigned can't access any zone.
    """
    if user.role == User.Role.OPERATOR:
        return user.zone_id is not None and user.zone_id == zone_id
    return True
