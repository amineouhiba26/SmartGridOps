from django.utils import timezone

from .models import Incident, IncidentAuditLog


def acknowledge_incident(incident, user):
    incident.status = Incident.Status.ACKNOWLEDGED
    incident.acknowledged_at = timezone.now()
    incident.save()
    IncidentAuditLog.objects.create(incident=incident, user=user, action=IncidentAuditLog.Action.ACKNOWLEDGED)
    return incident


def resolve_incident(incident, user):
    incident.status = Incident.Status.RESOLVED
    incident.resolved_at = timezone.now()
    incident.save()
    IncidentAuditLog.objects.create(incident=incident, user=user, action=IncidentAuditLog.Action.RESOLVED)
    return incident
