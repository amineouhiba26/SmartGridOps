"""
WHAT IS @shared_task? Marks a plain function as a Celery task — callable
normally (scan_for_anomalies() just runs it immediately, in-process, useful
for tests) OR asynchronously via .delay()/.apply_async(), which instead
sends a message to Redis (CELERY_BROKER_URL in settings.py) and returns
immediately without running the function at all. A separate Celery worker
process picks that message up and runs the function for real, whenever it
gets to it. CELERY_BEAT_SCHEDULE (settings.py) is what calls .delay() on
this particular task automatically, every 5 minutes, without anything else
in the codebase needing to trigger it — see config/celery.py for the pieces
this depends on.
"""
from celery import shared_task

from .detection import run_anomaly_scan


@shared_task
def scan_for_anomalies():
    """Runs every 5 minutes via Celery Beat (see CELERY_BEAT_SCHEDULE in settings.py).

    All the actual logic lives in detection.py's run_anomaly_scan() — this
    function is deliberately a one-line wrapper, so the SAME logic is exactly
    what scan_anomalies (the manual management command) runs too. No
    "slightly different code path" risk between the scheduled and manual
    triggers.
    """
    new_alerts = run_anomaly_scan()
    return f'Created {len(new_alerts)} alert(s).'
