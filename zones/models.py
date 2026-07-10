from django.contrib.gis.db import models
# django.contrib.gis.db.models is django.db.models plus spatial fields (PolygonField etc.)
# added on top, so we only need this one import.


class Zone(models.Model):
    """A city zone, defined by a real geographic boundary."""

    class ZoneType(models.TextChoices):
        RESIDENTIAL = 'residential', 'Residential'
        INDUSTRIAL = 'industrial', 'Industrial'
        TRANSPORT = 'transport', 'Transport'

    name = models.CharField(max_length=100, unique=True)
    zone_type = models.CharField(max_length=20, choices=ZoneType.choices)
    boundary = models.PolygonField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
