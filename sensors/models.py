from django.contrib.gis.db import models
from django.core.exceptions import ValidationError

from zones.models import Zone


class Sensor(models.Model):
    """A physical sensor placed somewhere inside a Zone."""

    class SensorType(models.TextChoices):
        TRAFFIC = 'traffic', 'Traffic'
        ENERGY = 'energy', 'Energy'
        WATER = 'water', 'Water'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        INACTIVE = 'inactive', 'Inactive'
        FAULTY = 'faulty', 'Faulty'

    zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name='sensors')
    sensor_type = models.CharField(max_length=20, choices=SensorType.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    # geography=True makes distance queries (e.g. "sensors within 500m") work directly in
    # meters on these lat/lon coordinates, without us having to reproject anything by hand.
    location = models.PointField(geography=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        if self.zone_id and self.location and not self.zone.boundary.contains(self.location):
            raise ValidationError({'location': 'Sensor location must fall within its assigned zone.'})

    def save(self, *args, **kwargs):
        # save() doesn't validate by default in Django — only ModelForms/admin do that for you.
        # Calling full_clean() here means the zone-containment check in clean() above always
        # runs, even from a script or the shell, not just from the admin.
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.get_sensor_type_display()} sensor in {self.zone.name}'
