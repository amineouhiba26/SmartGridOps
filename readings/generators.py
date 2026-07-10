"""
Plain Python — no Django/DRF concepts here, just the math behind the fake
sensor data (used by simulate_sensors.py, the management command). Kept in
its own module, separate from the command itself, so it's independently
testable (see readings/tests.py) and reusable if another command ever needs
"a plausible reading" without the loop-forever/CLI-args machinery around it.
"""
import math
import random

from django.utils import timezone

from sensors.models import Sensor


def generate_reading(sensor_type):
    """A plausible reading for the given sensor type, based on the current time of day."""
    hour = timezone.localtime().hour

    if sensor_type == Sensor.SensorType.TRAFFIC:
        # Congestion score 0-100, with bumps around the morning and evening rush hours.
        morning_rush = 40 * math.exp(-((hour - 8) ** 2) / 8)
        evening_rush = 40 * math.exp(-((hour - 18) ** 2) / 8)
        value = 20 + morning_rush + evening_rush + random.gauss(0, 5)
        return max(0, min(100, value))

    if sensor_type == Sensor.SensorType.ENERGY:
        # kWh load: low overnight, peaking in the evening.
        value = 40 + 30 * math.sin((hour - 6) / 24 * 2 * math.pi) + random.gauss(0, 3)
        return max(0, value)

    if sensor_type == Sensor.SensorType.WATER:
        # Pressure in bar: roughly constant, small noise.
        value = 3.5 + random.gauss(0, 0.1)
        return max(0, value)

    raise ValueError(f'Unknown sensor type: {sensor_type}')


def generate_spike(sensor_type):
    """A deliberately extreme reading, for exercising anomaly detection (Sprint 3)."""
    return generate_reading(sensor_type) * 3 + 50
