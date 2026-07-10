"""
The status-transition rules for an Incident (open -> acknowledged ->
resolved), kept separate from incidents/views.py on purpose — this is the
same "business logic lives in its own plain-function module, views.py just
calls it" pattern as alerts/detection.py. Two payoffs: incidents/tests.py can
test these rules directly without going through HTTP at all, and if a second
way to trigger an acknowledge/resolve ever existed (a management command, a
different endpoint), it would call these same two functions rather than
re-implementing the rules.
"""
from django.utils import timezone

from .models import Incident, IncidentAuditLog


class InvalidIncidentTransition(Exception):
    """Raised when a status change doesn't make sense given the Incident's current
    status — e.g. resolving something that's already resolved. Kept as a plain
    Exception subclass (not a DRF exception) so this module has no dependency on
    DRF at all; the view layer is what translates it into an HTTP 400."""


def acknowledge_incident(incident, user):
    if incident.status == Incident.Status.RESOLVED:
        raise InvalidIncidentTransition('A resolved incident cannot be acknowledged.')
    if incident.status == Incident.Status.ACKNOWLEDGED:
        raise InvalidIncidentTransition('This incident is already acknowledged.')

    incident.status = Incident.Status.ACKNOWLEDGED
    incident.acknowledged_at = timezone.now()
    incident.save()
    IncidentAuditLog.objects.create(incident=incident, user=user, action=IncidentAuditLog.Action.ACKNOWLEDGED)
    return incident


def resolve_incident(incident, user):
    if incident.status == Incident.Status.RESOLVED:
        raise InvalidIncidentTransition('This incident is already resolved.')

    incident.status = Incident.Status.RESOLVED
    incident.resolved_at = timezone.now()
    incident.save()
    IncidentAuditLog.objects.create(incident=incident, user=user, action=IncidentAuditLog.Action.RESOLVED)
    return incident
