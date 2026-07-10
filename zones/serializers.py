"""
WHAT IS A DRF SERIALIZER? Translates between a model instance and JSON, in
both directions: turning a Zone into a JSON dict for an API response
(serializing), and turning an incoming JSON dict into a validated Zone
instance (deserializing, used on writes). ModelSerializer auto-generates
matching fields from the model — you only need to list which fields to
expose and any extra validation/behavior, not redeclare each field's type.
"""
from rest_framework import serializers

from .models import Zone


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = ['id', 'name', 'zone_type']
        # boundary (the actual polygon) isn't included here — turning it into GeoJSON
        # for the map is Sprint 7's job, once there's an actual map to draw it on.
