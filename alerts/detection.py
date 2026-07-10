"""
The anomaly detection algorithm (US-3.1) — plain numpy statistics, no
machine learning model. This module has NO Celery/Django-view code in it at
all on purpose: alerts/tasks.py (the Celery task) and
alerts/management/commands/scan_anomalies.py (the manual-trigger command)
both just call run_anomaly_scan() from here. One real implementation, two
different ways to trigger it — see those files for the "when does this run"
half of the story; this file is purely the "how do we decide something's
wrong" half.

THE ALGORITHM, IN PLAIN TERMS: for one sensor, look at its last hour of
readings. Set aside the single most recent reading, and compute the mean and
standard deviation ("how spread out are the values, typically") of
everything ELSE in that hour — that's the sensor's recent "normal" baseline.
Then ask: how many standard deviations away from that baseline is the most
recent reading? That count is the "z-score". A z-score of 0 means "exactly
average"; a z-score of 3 means "3 standard deviations above/below normal" —
statistically rare enough (well under 1% of normal, random fluctuation would
ever be that far out) to treat as a genuine anomaly rather than noise.
"""
from datetime import timedelta

import numpy as np
from django.db import IntegrityError, transaction
from django.utils import timezone

from readings.models import Reading
from sensors.models import Sensor

from .models import Alert
from .realtime import broadcast_alert

WINDOW_MINUTES = 60  # how far back we look for a sensor's "normal" behaviour
MIN_BASELINE_POINTS = 5  # need at least this many prior readings to trust mean/std
Z_SCORE_THRESHOLD = 3  # AC: z-score > 3 is anomalous


def severity_for_z_score(z_score):
    """How far past the threshold determines how severe we call it — a
    reading barely past z=3 is worth flagging, but a reading at z=750 (an
    actual example seen in Sprint 6's live test — see README) is a
    dramatically bigger deal, and the severity should reflect that."""
    magnitude = abs(z_score)
    if magnitude >= 6:
        return Alert.Severity.HIGH
    if magnitude >= 4:
        return Alert.Severity.MEDIUM
    return Alert.Severity.LOW


def scan_sensor_for_anomaly(sensor):
    """Check one sensor's latest reading against its own recent history.

    Returns the new Alert if the latest reading is anomalous, otherwise None.
    """
    cutoff = timezone.now() - timedelta(minutes=WINDOW_MINUTES)
    window = list(Reading.objects.filter(sensor=sensor, timestamp__gte=cutoff).order_by('-timestamp'))

    if len(window) < MIN_BASELINE_POINTS + 1:
        return None  # not enough history yet to judge what's "normal"

    # Python's "starred assignment": window[0] (the newest, since we ordered
    # by -timestamp) becomes `latest`; everything else becomes the list
    # `baseline`. This is what "set aside the most recent reading" (from the
    # module docstring above) looks like in code — baseline never includes
    # the very point we're about to judge, so it can't skew its own verdict.
    latest, *baseline = window
    baseline_values = np.array([reading.value for reading in baseline])
    mean = baseline_values.mean()
    std = baseline_values.std()

    if std == 0:
        return None  # no variation in the baseline — can't compute a meaningful z-score

    # The actual z-score formula: (value - mean) / standard_deviation.
    z_score = (latest.value - mean) / std
    if abs(z_score) <= Z_SCORE_THRESHOLD:
        return None  # within normal range — nothing to do

    # Duplicate suppression (US-3.2): one ongoing anomaly = one alert, not one per scan.
    # This check-then-create isn't atomic by itself — two scans running at the same
    # moment could both pass it — so the real guarantee is the UniqueConstraint on
    # Alert (alerts/models.py). This check is just a fast, cheap way to skip the
    # common case without hitting the database's constraint machinery every time.
    if Alert.objects.filter(sensor=sensor, status=Alert.Status.OPEN).exists():
        return None

    try:
        # transaction.atomic() here creates a savepoint just for this insert. If it
        # fails, only this savepoint rolls back — not any outer transaction the
        # caller might already be inside (e.g. Django's TestCase wraps every test
        # in one). Catching IntegrityError without this would otherwise leave
        # Postgres refusing every later query until a rollback happens.
        with transaction.atomic():
            alert = Alert.objects.create(
                sensor=sensor,
                severity=severity_for_z_score(z_score),
                z_score=z_score,
            )
    except IntegrityError:
        # Lost the race: another scan created an open alert for this sensor between
        # our check above and this insert. That's fine — the invariant ("one open
        # alert per sensor") still held, we just weren't the one who created it.
        return None

    broadcast_alert(alert)  # US-4.1: push it to WebSocket clients within ~1s
    return alert


def run_anomaly_scan():
    """Scan every active sensor. Returns the list of newly created Alerts."""
    new_alerts = []
    for sensor in Sensor.objects.filter(status=Sensor.Status.ACTIVE):
        alert = scan_sensor_for_anomaly(sensor)
        if alert is not None:
            new_alerts.append(alert)
    return new_alerts
