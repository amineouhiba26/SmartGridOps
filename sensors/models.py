"""sensors app: owns the Sensor model — physical devices placed inside a Zone."""
from django.contrib.gis.db import models
from django.core.exceptions import ValidationError

from zones.models import Zone


class Sensor(models.Model):
    """A physical sensor placed somewhere inside a Zone.

    This model is the anchor point almost everything else in the project
    hangs off of: a Reading belongs to a Sensor, an Alert is about a Sensor,
    and RBAC (accounts/permissions.py) ultimately cares about "which Zone is
    this Sensor's data allowed to be seen from" via Sensor.zone.
    """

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

    # PointField stores one lon/lat coordinate — where exactly this sensor
    # sits. geography=True is the important, easy-to-miss detail: without it,
    # PostGIS treats coordinates as flat Cartesian numbers, and a "distance"
    # between two points would be in degrees (meaningless for humans). With
    # geography=True, PostGIS does the real spherical-earth math under the
    # hood, so a query like `location__distance_lte=(point, D(m=500))` (see
    # readings/views.py's usage pattern, or sensors/tests.py) just works in
    # actual meters — no manual map-projection code needed. Zone.boundary
    # (zones/models.py) does NOT use geography=True, because "is this point
    # inside this polygon" (containment) doesn't need real-world distance
    # math the way "how many meters apart" does.
    location = models.PointField(geography=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        """clean() is Django's hook for validation that isn't just "is this
        field the right type" (which Django checks automatically) but "does
        this value make sense given the rest of the object" — here: is this
        sensor's location geographically inside the zone it's assigned to.
        `self.zone.boundary.contains(self.location)` is GEOS doing real
        computational geometry, not an approximation.

        clean() ALONE does nothing by itself — see save() below for why."""
        super().clean()
        if self.zone_id and self.location and not self.zone.boundary.contains(self.location):
            raise ValidationError({'location': 'Sensor location must fall within its assigned zone.'})

    def save(self, *args, **kwargs):
        """IMPORTANT DJANGO GOTCHA: calling .save() on a model does NOT run
        clean()/full_clean() automatically — only Django's ModelForm (which
        the admin uses internally) does that for you. If we didn't override
        save() here, `Sensor.objects.create(location=Point(0, 0), zone=...)`
        would happily insert a sensor located in the middle of the ocean, and
        only admin-created sensors would ever get validated.

        Calling full_clean() here (which itself calls clean() above, plus
        Django's automatic field-level checks) makes the zone-containment
        rule apply everywhere — the admin, the seed script, the Django
        shell, tests — not just when going through a form."""
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.get_sensor_type_display()} sensor in {self.zone.name}'
