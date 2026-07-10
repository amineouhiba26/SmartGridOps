from django.core.management.base import BaseCommand

from alerts.detection import run_anomaly_scan


class Command(BaseCommand):
    help = (
        'Runs one anomaly scan across all active sensors — the same logic Celery Beat '
        'runs every 5 minutes, triggered manually for testing.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--once', action='store_true',
            help='No-op: this command always runs a single scan and exits.',
        )

    def handle(self, *args, **options):
        new_alerts = run_anomaly_scan()
        self.stdout.write(self.style.SUCCESS(f'Created {len(new_alerts)} alert(s).'))
