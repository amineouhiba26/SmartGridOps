# Smart Grid Ops

Django learning project — see `productBacklog+sprints` for the full plan.

## Local setup

1. Start the database: `docker compose up -d`
2. Create/activate the venv, then `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in a real `SECRET_KEY` (generate one with
   `python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`)
4. `python manage.py migrate`
5. `python manage.py runserver`

Note: the database container maps to host port **5433**, not 5432 — this avoids clashing
with a local Homebrew Postgres install. `.env` already points at 5433.

GeoDjango also needs GDAL/GEOS/PROJ installed on the host itself (not just in the DB
container), since Django uses them directly for geometry operations: `brew install gdal`.

Load demo data (9 zones, 45 sensors around Riyadh): `python manage.py seed_zones_sensors`.

## Spatial queries (GeoDjango)

Which zone contains a given point:

```python
from django.contrib.gis.geos import Point
from zones.models import Zone

zone = Zone.objects.get(boundary__contains=Point(46.6753, 24.7136))
```

Which sensors are within N meters of a point (works in meters directly because
`Sensor.location` is a `PointField(geography=True)`):

```python
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from sensors.models import Sensor

nearby = Sensor.objects.filter(location__distance_lte=(Point(46.6753, 24.7136), D(m=500)))
```
