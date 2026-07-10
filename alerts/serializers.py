from rest_framework import serializers

from .models import Alert


class AlertSerializer(serializers.ModelSerializer):
    # source='sensor.zone_id' follows a relationship: Alert has no zone_id
    # column of its own, but Alert.sensor.zone_id does — the dotted source
    # path tells the serializer how to reach it. read_only=True since this
    # is derived data; you can't set an Alert's zone directly, only its
    # sensor (and the zone follows from that).
    zone_id = serializers.IntegerField(source='sensor.zone_id', read_only=True)

    class Meta:
        model = Alert
        fields = ['id', 'sensor_id', 'zone_id', 'severity', 'z_score', 'status', 'created_at']
