"""
RBAC (role-based access control) helpers, shared by every app's views.

WHAT IS A DRF "PERMISSION CLASS"? Django REST Framework calls
`permission.has_permission(request, view)` before your view's code runs at
all; if it returns False, DRF returns an HTTP 403 and your view never even
executes. It's a yes/no gate on "can this request reach this endpoint at
all" — IsSupervisorOrAdmin below is exactly that.

That's different from the two functions below it (scope_to_users_zone,
user_can_access_zone), which aren't permission classes — they don't reject a
request outright, they narrow WHAT DATA a request that's already allowed
through gets to see/act on. A list endpoint uses scope_to_users_zone inside
get_queryset() to filter rows; a detail/action endpoint uses
user_can_access_zone to check one specific object. Every app's views.py
(zones, sensors, readings, alerts, incidents) reuses these same two
functions rather than re-implementing zone-checking logic five times —
that's the whole point of putting them here instead of duplicating them.
"""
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
    on Zone itself, 'zone_id' on Sensor, 'sensor__zone_id' on Reading/Alert. This
    is Django's "double underscore" lookup syntax: it means "follow this
    relationship, then filter on that field" — e.g. zone_lookup='sensor__zone_id'
    on Reading.objects means "for each Reading, follow its `sensor` foreign key,
    then look at that Sensor's zone_id."

    Fails CLOSED: an Operator with no zone assigned yet (a real, supported state —
    accounts.User.zone is nullable) sees NOTHING, not everything. The
    alternative (falling through to "show it all") would mean a half-set-up
    account is temporarily more powerful than a fully-configured one, which is
    backwards for a permissions system.
    """
    if user.role == User.Role.OPERATOR:
        if not user.zone_id:
            # queryset.none() returns an empty queryset of the SAME model/type
            # as `queryset` — important because it keeps chaining .filter(),
            # .order_by() etc. on the result safe, unlike just returning [].
            return queryset.none()
        return queryset.filter(**{zone_lookup: user.zone_id}).distinct()
    return queryset


def user_can_access_zone(user, zone_id):
    """Single-object version of scope_to_users_zone, for detail views/actions
    (e.g. "can this Operator resolve THIS ONE alert?" rather than "which
    alerts should show up in this Operator's list view?").

    Same fail-closed rule: an Operator with no zone assigned can't access any zone.
    """
    if user.role == User.Role.OPERATOR:
        return user.zone_id is not None and user.zone_id == zone_id
    return True
