"""readings app: owns the Reading model — the raw time-series data everything else is built on."""
from django.db import models
from django.utils import timezone

from sensors.models import Sensor


class Reading(models.Model):
    """One value reported by a sensor at a point in time.

    This is the highest-volume table in the project by far — every sensor
    reports every few seconds (see readings/management/commands/
    simulate_sensors.py), so this table is the one place query performance
    was actually measured rather than assumed (see Meta.indexes below, and
    HOW_IT_WORKS.md for the EXPLAIN ANALYZE results).
    """

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='readings')
    value = models.FloatField()

    # default=timezone.now (a FUNCTION reference, no parentheses) means
    # "call timezone.now() fresh at the moment each Reading is created."
    # Writing default=timezone.now() instead (WITH parentheses) would be a
    # classic Django bug: that calls it once, at server startup, and every
    # Reading ever created afterwards would get that same frozen timestamp.
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-timestamp']  # most recent first, by default, for every query
        indexes = [
            # WHY THIS INDEX: every real query against this table filters by
            # one sensor AND a time window (e.g. "sensor 42's last 10
            # minutes" — readings/views.py's RecentReadingsView, or the
            # anomaly detector's "sensor's last hour" — alerts/detection.py).
            # A composite index on (sensor, timestamp) lets Postgres jump
            # straight to the relevant rows instead of scanning the whole
            # table and filtering afterwards. This was actually verified, not
            # just assumed: with 120k rows seeded, EXPLAIN ANALYZE confirmed
            # Postgres uses this index (a "Bitmap Index Scan", not a
            # sequential scan) and the query ran in under 1ms — see
            # HOW_IT_WORKS.md for the full walkthrough of how to check that
            # yourself.
            models.Index(fields=['sensor', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.sensor} @ {self.timestamp:%Y-%m-%d %H:%M:%S}: {self.value}'
