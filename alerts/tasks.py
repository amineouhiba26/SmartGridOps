from celery import shared_task

from .detection import run_anomaly_scan


@shared_task
def scan_for_anomalies():
    """Runs every 5 minutes via Celery Beat (see CELERY_BEAT_SCHEDULE in settings.py)."""
    new_alerts = run_anomaly_scan()
    return f'Created {len(new_alerts)} alert(s).'
