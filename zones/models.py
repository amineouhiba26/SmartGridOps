"""
zones app: owns the Zone model — the top level of this project's geography.

WHAT IS GEODJANGO? django.contrib.gis (imported below as `models`, since it's
a drop-in superset of django.db.models with spatial field types added) lets a
model field hold an actual geographic shape — a point, a polygon, a line —
backed by PostGIS (the spatial extension we run on top of Postgres, see
docker-compose.yml). That unlocks real spatial SQL queries like "which zone
contains this point" or "which sensors are within 500m of this location" —
see zones/tests.py and sensors/tests.py for those queries in action, and
HOW_IT_WORKS.md for a walkthrough of why this matters.
"""
from django.contrib.gis.db import models
# django.contrib.gis.db.models is django.db.models plus spatial fields (PolygonField etc.)
# added on top, so we only need this one import — no need for a second, plain
# `from django.db import models` alongside it.


class Zone(models.Model):
    """A city zone, defined by a real geographic boundary.

    Sensors (sensors/models.py) each belong to exactly one Zone, and a Zone
    is the unit RBAC (accounts/permissions.py) scopes an Operator's access
    to — "which zone is this user allowed to see" is the central question
    almost every permission check in this project ultimately reduces to.
    """

    class ZoneType(models.TextChoices):
        RESIDENTIAL = 'residential', 'Residential'
        INDUSTRIAL = 'industrial', 'Industrial'
        TRANSPORT = 'transport', 'Transport'

    name = models.CharField(max_length=100, unique=True)
    zone_type = models.CharField(max_length=20, choices=ZoneType.choices)

    # PolygonField stores the zone's actual shape (a list of lon/lat points
    # forming a closed ring) — not just a name or a center point. This is
    # what makes "is point X inside this zone" a real, database-backed
    # question (via boundary__contains=... — see zones/tests.py) instead of
    # something we'd have to compute in Python. Uses the default SRID 4326
    # (plain WGS84 lon/lat, "GPS coordinates") — Sensor.location uses a
    # geography-flavored field instead; see sensors/models.py for why.
    boundary = models.PolygonField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        # Controls how a Zone prints/displays — in the admin's dropdowns and
        # list pages, in Python's repr(), anywhere Django needs a human-
        # readable label for an instance. Without this, Django would fall
        # back to something unhelpful like "Zone object (3)".
        return self.name
