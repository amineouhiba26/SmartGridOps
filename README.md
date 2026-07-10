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

## Sensor readings (time-series)

Ingest a reading: `POST /api/readings/` with `{"sensor_id": 1, "value": 42.5}` (`timestamp`
is optional, defaults to now). Rejects sensors that don't exist or aren't active.

Recent readings for one sensor: `GET /api/sensors/<sensor_id>/readings/?minutes=10`.

Run the simulator (generates readings for all active sensors every few seconds):

```
python manage.py simulate_sensors                  # runs forever, Ctrl+C to stop
python manage.py simulate_sensors --once            # one cycle, for testing
python manage.py simulate_sensors --inject-anomaly  # occasionally spikes one sensor
```

**Verified performance** (US-2.3): with 120k readings seeded for one sensor, the
`(sensor, timestamp)` index is used (`EXPLAIN ANALYZE` shows a Bitmap Index Scan, not a
sequential scan) and the query executes in under 1ms — the 200ms budget is not close to
being a concern. A 1000-request load test against `/api/readings/` averaged 3.3ms/request
with zero errors.
