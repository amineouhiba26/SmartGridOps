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
        Reading.objects.bulk_create(readings)

        message = f'{timezone.now():%H:%M:%S} generated {len(readings)} readings'
        if spike_sensor:
            message += f' (injected spike on sensor {spike_sensor.id})'
        self.stdout.write(message)
