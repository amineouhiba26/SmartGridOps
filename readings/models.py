from django.db import models
from django.utils import timezone

from sensors.models import Sensor


class Reading(models.Model):
    """One value reported by a sensor at a point in time."""

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='readings')
    value = models.FloatField()
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            # Queries always filter/sort by (sensor, timestamp) together — e.g. "last
            # 10 minutes of readings for sensor X" — so that's what we index on.
            models.Index(fields=['sensor', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.sensor} @ {self.timestamp:%Y-%m-%d %H:%M:%S}: {self.value}'
