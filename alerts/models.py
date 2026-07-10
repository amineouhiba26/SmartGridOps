from django.db import models

from sensors.models import Sensor


class Alert(models.Model):
    """An anomaly flagged on a sensor by the periodic scan."""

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

    def __str__(self):
        return f'{self.get_severity_display()} alert on {self.sensor} (z={self.z_score:.1f})'
