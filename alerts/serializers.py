from rest_framework import serializers

from .models import Alert


class AlertSerializer(serializers.ModelSerializer):
    zone_id = serializers.IntegerField(source='sensor.zone_id', read_only=True)

    class Meta:
        model = Alert
        fields = ['id', 'sensor_id', 'zone_id', 'severity', 'z_score', 'status', 'created_at']
