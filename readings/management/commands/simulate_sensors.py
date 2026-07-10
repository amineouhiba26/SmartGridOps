"""
Stands in for real sensor hardware, so the rest of the project (ingestion,
anomaly detection, alerts, incidents) has continuous, realistic-looking data
to react to without needing actual devices.

Note this writes Reading rows DIRECTLY via the ORM (Reading.objects.
bulk_create below), not by making real HTTP POSTs to /api/readings/ — a
deliberate simplification so the command runs standalone, with no dependency
on a webserver also being up. It exercises the same Reading model/validation
either way; it just skips the HTTP round-trip and the ingestion endpoint's
X-Ingest-Key check (readings/permissions.py), which only matters for
readings arriving from outside this codebase.
"""
import random
import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from readings.generators import generate_reading, generate_spike
from readings.models import Reading
from sensors.models import Sensor

# Chance, per cycle, that --inject-anomaly makes one sensor report an extreme spike.
ANOMALY_CHANCE = 0.1


class Command(BaseCommand):
    help = 'Continuously generates synthetic readings for all active sensors.'

    def add_arguments(self, parser):
        # add_arguments() is how a management command defines its CLI flags —
        # this is Python's standard argparse under the hood, so --interval
        # etc. work exactly like any other command-line tool's flags.
        parser.add_argument(
            '--interval', type=float, default=5.0,
            help='Seconds to wait between generation cycles (default: 5).',
        )
        parser.add_argument(
            '--inject-anomaly', action='store_true',
            help='Occasionally make one sensor report an extreme spike, for testing anomaly detection.',
        )
        parser.add_argument(
            '--once', action='store_true',
            help='Run a single cycle and exit, instead of looping forever.',
        )

    def handle(self, *args, **options):
        # handle() is the actual entry point every management command must
        # define — Django calls it after parsing the arguments defined above
        # into the `options` dict. Everything from here down is just normal
        # Python; there's no more command-specific magic beyond this point.
        interval = options['interval']
        inject_anomaly = options['inject_anomaly']

        self.stdout.write(self.style.SUCCESS(
            f'Starting sensor simulator (interval={interval}s, inject_anomaly={inject_anomaly}). Ctrl+C to stop.'
        ))

        try:
            while True:
                self.run_cycle(inject_anomaly)
                if options['once']:
                    break
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write('\nStopped.')

    def run_cycle(self, inject_anomaly):
        sensors = list(Sensor.objects.filter(status=Sensor.Status.ACTIVE))
        if not sensors:
            self.stdout.write(self.style.WARNING('No active sensors — nothing to simulate.'))
            return

        spike_sensor = None
        if inject_anomaly and random.random() < ANOMALY_CHANCE:
            spike_sensor = random.choice(sensors)

        readings = [
            Reading(
                sensor=sensor,
                value=(
                    generate_spike(sensor.sensor_type)
                    if sensor is spike_sensor
                    else generate_reading(sensor.sensor_type)
                ),
            )
            for sensor in sensors
        ]
        # bulk_create() inserts every Reading in ONE database round-trip,
        # instead of calling .save() 45 separate times (once per sensor).
        # Note this deliberately bypasses Sensor.save()-style per-instance
        # validation hooks — fine here since Reading has none (unlike
        # Sensor, which validates zone-containment in save() — see
        # sensors/models.py), but worth knowing as a general bulk_create
        # trade-off: less work per row, but any custom save() logic on the
        # model gets skipped.
        Reading.objects.bulk_create(readings)

        message = f'{timezone.now():%H:%M:%S} generated {len(readings)} readings'
        if spike_sensor:
            message += f' (injected spike on sensor {spike_sensor.id})'
        self.stdout.write(message)
