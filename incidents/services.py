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
