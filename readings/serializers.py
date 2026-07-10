from rest_framework import serializers

from sensors.models import Sensor

from .models import Reading


class ReadingSerializer(serializers.ModelSerializer):
    # PrimaryKeyRelatedField is DRF's field type for "this JSON value is just
    # an ID; look up the actual object it refers to." queryset=... is what it
    # searches — if the given ID isn't found in Sensor.objects.all(), DRF
    # rejects the request with a 400 automatically, no extra code needed.
    #
    # The API accepts "sensor_id", but it maps straight onto the Reading.sensor
    # foreign key — source='sensor' is what makes that mapping happen (so
    # this field is EXPOSED as sensor_id but WRITES to Reading.sensor).
    sensor_id = serializers.PrimaryKeyRelatedField(source='sensor', queryset=Sensor.objects.all())

    class Meta:
        model = Reading
        fields = ['sensor_id', 'value', 'timestamp']
        # timestamp isn't listed as required: Reading.timestamp has a default (timezone.now),
        # and DRF automatically makes a field optional when the model field has a default.

    def validate_sensor_id(self, sensor):
        # DRF convention: a method named validate_<field_name> runs
        # automatically as extra, field-specific validation after the
        # field's own type-checking passes — here, `sensor` is already a
        # real Sensor instance (PrimaryKeyRelatedField already resolved the
        # ID), so we're just checking a business rule ("must be active"),
        # not re-checking that it exists.
        if sensor.status != Sensor.Status.ACTIVE:
            raise serializers.ValidationError('Sensor is not active.')
        return sensor
