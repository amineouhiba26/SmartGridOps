from rest_framework import serializers

from .models import Zone


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = ['id', 'name', 'zone_type']
        # boundary (the actual polygon) isn't included here — turning it into GeoJSON
        # for the map is Sprint 7's job, once there's an actual map to draw it on.
