"""alerts app: anomaly DETECTION (Celery, alerts/detection.py) and live DELIVERY
(Channels, alerts/consumers.py) of the Alert model defined below."""
from django.db import models

from sensors.models import Sensor


class Alert(models.Model):
    """An anomaly flagged on a sensor by the periodic scan (alerts/detection.py)."""

    class Severity(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'

    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        RESOLVED = 'resolved', 'Resolved'

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='alerts')
    severity = models.CharField(max_length=10, choices=Severity.choices)
    z_score = models.FloatField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Enforces "one ongoing anomaly = one alert" (US-3.2) at the database
            # level, not just in detection.py's Python code. Without this, two
            # overlapping scans (e.g. a slow scan still running when the next
            # Celery Beat tick fires) could both pass detection.py's "does an open
            # alert already exist?" check before either had inserted its row —
            # a classic check-then-act race. The database is the only thing that
            # can enforce this atomically; Python-level checks alone can't.
            models.UniqueConstraint(
                fields=['sensor'],
                condition=models.Q(status='open'),
                name='one_open_alert_per_sensor',
            ),
        ]

    def __str__(self):
        return f'{self.get_severity_display()} alert on {self.sensor} (z={self.z_score:.1f})'
