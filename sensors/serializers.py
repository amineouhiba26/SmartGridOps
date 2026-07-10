from rest_framework import serializers

from .models import Sensor


class SensorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sensor
        fields = ['id', 'zone_id', 'sensor_type', 'status']
        # location is left out for the same reason as Zone.boundary — see zones/serializers.py.
