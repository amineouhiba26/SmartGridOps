"""
WHAT IS A MANAGEMENT COMMAND? Any file at <app>/management/commands/<name>.py
defining a Command class becomes runnable as `manage.py <name>` — Django
discovers it automatically from that folder structure, no registration
needed. It's the standard way to write one-off or repeatable admin/dev
scripts (seeding data, data migrations, scheduled jobs run via Celery Beat
or cron) that need the full Django ORM/settings available, which a bare
`python some_script.py` wouldn't have without a lot of manual setup.

This one wipes and regenerates a demo dataset — 9 zones in a 3x3 grid,
5 sensors each — so there's always something realistic to develop/demo
against without needing real sensor hardware.
"""
import random

from django.contrib.gis.geos import Point, Polygon
from django.core.management.base import BaseCommand

from sensors.models import Sensor
from zones.models import Zone

# Riyadh city center, roughly. This is synthetic demo data, not a real sensor network.
CENTER_LON, CENTER_LAT = 46.6753, 24.7136
ZONE_WIDTH, ZONE_HEIGHT = 0.06, 0.05  # degrees; roughly 6km x 5km at this latitude
GRID_SIZE = 3  # 3x3 grid = 9 zones
SENSORS_PER_ZONE = 5  # 9 zones x 5 = 45 sensors

ZONE_TYPES = [choice for choice, _ in Zone.ZoneType.choices]
SENSOR_TYPES = [choice for choice, _ in Sensor.SensorType.choices]


class Command(BaseCommand):
    help = 'Deletes existing zones/sensors and creates a fresh demo dataset around Riyadh.'

    def handle(self, *args, **options):
        random.seed(42)  # fixed seed so the demo dataset is the same every time

        Sensor.objects.all().delete()
        Zone.objects.all().delete()

        zone_count = 0
        sensor_count = 0

        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                min_lon = CENTER_LON + (col - GRID_SIZE / 2) * ZONE_WIDTH
                min_lat = CENTER_LAT + (row - GRID_SIZE / 2) * ZONE_HEIGHT
                max_lon = min_lon + ZONE_WIDTH
                max_lat = min_lat + ZONE_HEIGHT

                # A rectangular boundary is the simplest polygon that still lets us
                # demonstrate real "is this point inside this zone" queries.
                boundary = Polygon((
                    (min_lon, min_lat),
                    (min_lon, max_lat),
                    (max_lon, max_lat),
                    (max_lon, min_lat),
                    (min_lon, min_lat),
                ))
                zone = Zone.objects.create(
                    name=f'Zone {row}-{col}',
                    zone_type=ZONE_TYPES[(row + col) % len(ZONE_TYPES)],
                    boundary=boundary,
                )
                zone_count += 1

                for i in range(SENSORS_PER_ZONE):
                    lon = random.uniform(min_lon, max_lon)
                    lat = random.uniform(min_lat, max_lat)
                    Sensor.objects.create(
                        zone=zone,
                        sensor_type=SENSOR_TYPES[i % len(SENSOR_TYPES)],
                        location=Point(lon, lat),
                    )
                    sensor_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Created {zone_count} zones and {sensor_count} sensors.'
        ))
