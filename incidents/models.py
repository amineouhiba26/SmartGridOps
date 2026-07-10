"""
incidents app: the human WORKFLOW layer on top of alerts' raw detections —
grouping related Alerts, tracking acknowledge/resolve status, and (via
IncidentAuditLog) who did what and when. See incidents/services.py for the
actual status-transition logic and its rules, and agents/tasks.py for how
Incident.summary (below) gets filled in.
"""
from django.conf import settings
from django.db import models

from alerts.models import Alert


class Incident(models.Model):
    """A supervisor's grouping of one or more related Alerts into one thing to track."""

    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        ACKNOWLEDGED = 'acknowledged', 'Acknowledged'
        RESOLVED = 'resolved', 'Resolved'

    # ManyToManyField (unlike the ForeignKeys used everywhere else in this
    # project) because the relationship goes both ways at once: one Incident
    # can group several Alerts, AND — at least in principle — the same Alert
    # could be referenced by more than one Incident. Django creates a hidden
    # third database table behind the scenes just to store which Alert IDs
    # go with which Incident IDs; alert.incidents.all() and
    # incident.alerts.all() both work, in either direction, because of it.
    alerts = models.ManyToManyField(Alert, related_name='incidents')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    # settings.AUTH_USER_MODEL (not accounts.User directly) is the documented Django
    # convention for FKs to the user model — keeps this working even if AUTH_USER_MODEL
    # ever changes, without editing every app that references it.
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='incidents',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    # Blank means "no summary yet" — either still pending (the Celery task hasn't
    # finished) or Ollama was unreachable and every retry failed. Either way the
    # Incident itself works fine; this field is purely supplementary (US-6.2).
    summary = models.TextField(blank=True, default='')

    def __str__(self):
        return f'Incident #{self.pk} ({self.get_status_display()})'


class IncidentAuditLog(models.Model):
    """Who changed an Incident's status, and when (US-5.3)."""

    class Action(models.TextChoices):
        ACKNOWLEDGED = 'acknowledged', 'Acknowledged'
        RESOLVED = 'resolved', 'Resolved'

    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='audit_logs')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=20, choices=Action.choices)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} {self.action} incident #{self.incident_id} at {self.timestamp:%Y-%m-%d %H:%M}'
