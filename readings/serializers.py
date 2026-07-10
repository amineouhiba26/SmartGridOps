from rest_framework import serializers

from sensors.models import Sensor

from .models import Reading


class ReadingSerializer(serializers.ModelSerializer):
    # The API accepts "sensor_id", but it maps straight onto the Reading.sensor
    # foreign key — source='sensor' is what makes that mapping happen.
    sensor_id = serializers.PrimaryKeyRelatedField(source='sensor', queryset=Sensor.objects.all())

    class Meta:
        model = Reading
        fields = ['sensor_id', 'value', 'timestamp']
        # timestamp isn't listed as required: Reading.timestamp has a default (timezone.now),
        # and DRF automatically makes a field optional when the model field has a default.

    def validate_sensor_id(self, sensor):
        if sensor.status != Sensor.Status.ACTIVE:
            raise serializers.ValidationError('Sensor is not active.')
        return sensor
