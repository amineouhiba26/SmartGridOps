# Smart Grid Ops

A backend for monitoring city infrastructure sensors, detecting anomalies, and
alerting the right people in real time. It ingests time-series readings from
water, energy, and traffic sensors spread across geographic zones, flags
statistically abnormal values, pushes those alerts to operators over WebSockets,
lets supervisors group alerts into incidents, and summarizes each incident in
plain English using a locally-run language model.

Built with Django, GeoDjango, Django REST Framework, Celery, Channels, PostGIS,
and Ollama.

## What it does

The system follows one pipeline from a raw sensor value to a resolved incident:

1. **Ingest** — sensors POST readings to the API (or a simulator generates them
   for local development). Each reading belongs to a sensor, and each sensor
   sits at a real geographic point inside a zone polygon.
2. **Detect** — a Celery task runs every 5 minutes, computing a z-score for each
   sensor's latest reading against its recent baseline. Anything beyond three
   standard deviations becomes an alert, graded low / medium / high by how far
   out it is.
3. **Deliver** — new alerts are pushed live over WebSockets to the operators
   watching the relevant zone, and to supervisors watching everything. No
   polling.
4. **Group** — a supervisor groups related alerts into an incident.
5. **Summarize** — creating an incident fires a background task that asks a local
   Llama 3.1 model (via Ollama) to write a short, factual summary. The model
   only rewrites the detected facts; it never diagnoses.
6. **Resolve** — operators and supervisors acknowledge and resolve incidents,
   with every transition written to an audit log.

## Architecture

The project is split into small Django apps, each owning one concern, in a
one-directional dependency chain:

```
zones <- sensors <- readings <- alerts <- incidents <- agents
```

| App        | Responsibility                                                        |
|------------|-----------------------------------------------------------------------|
| `accounts` | Custom `User` model (role + zone) and shared RBAC permission helpers  |
| `zones`    | City zones as geographic polygons, plus the demo seed command         |
| `sensors`  | Sensors placed at a point inside a zone                               |
| `readings` | Raw time-series values, the ingestion API, and the simulator          |
| `alerts`   | Anomaly detection (Celery) and live delivery (Channels)               |
| `incidents`| Grouping alerts, acknowledge/resolve, audit log                       |
| `agents`   | The Ollama summary agent (prompt building, client, task)              |
| `config`   | Project wiring: settings, URLs, ASGI, Celery                          |

### Access control

Three roles live on the user: operator, supervisor, admin. Operators are scoped
to a single zone and only see and act on data in that zone; supervisors and
admins see everything. The scoping logic is written once in
`accounts/permissions.py` and reused by every app's views and by the WebSocket
consumer, so REST and live access can never disagree. Everything fails closed —
an operator with no zone assigned sees nothing rather than everything.

### Geography

Zones store a polygon boundary and sensors store a point location, using
GeoDjango (`django.contrib.gis`) backed by PostGIS. Sensor locations are
validated to fall inside their zone's polygon on every save. Distance queries
work in real meters because sensor points use `geography=True`.

### Background work

Two different technologies handle work outside the request cycle:

- **Celery** runs the scheduled anomaly scan and the AI summary task, so no
  request ever waits on detection or on the language model.
- **Channels** keeps WebSocket connections open so alerts can be pushed the
  instant they are created.

Both are backed by the same Redis instance.

## Requirements

- Python 3
- Docker (for Postgres/PostGIS and Redis)
- GDAL, GEOS, PROJ installed on the host (`brew install gdal` on macOS) — Django
  calls these C libraries directly for geometry
- Ollama, only if you want the AI summaries (`ollama pull llama3.1`)

## Local setup

```bash
# 1. Start Postgres/PostGIS and Redis
docker compose up -d

# 2. Create a virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Configure secrets
cp .env.example .env
# then set a real SECRET_KEY, e.g.:
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"

# 4. Create tables and load demo data (9 zones, 45 sensors around Riyadh)
python manage.py migrate
python manage.py seed_zones_sensors
```

The database container maps to host port **5433**, not 5432, to avoid clashing
with a local Postgres install. `.env.example` already points at 5433.

## Running

The full system runs as several long-lived processes, each in its own terminal:

```bash
python manage.py runserver                              # REST API + WebSockets
celery -A config worker --loglevel=info --pool=solo     # runs task code (--pool=solo on macOS)
celery -A config beat --loglevel=info                   # schedules the anomaly scan
python manage.py simulate_sensors --inject-anomaly      # fake sensor data with occasional spikes
ollama serve                                            # local LLM server, for summaries
```

For just the REST API and data pipeline (no live push, no AI), you only need the
database, Redis, `runserver`, `worker`, `beat`, and the simulator.

On macOS the Celery worker must run with `--pool=solo`; the default prefork pool
crashes because GeoDjango's spatial C libraries don't survive being forked.

## API overview

All endpoints are under `/api/`. Reading endpoints require a logged-in user;
ingestion uses a shared-secret `X-Ingest-Key` header instead of a login.

- `POST /api/readings/` — ingest a reading (`X-Ingest-Key` header required)
- `GET  /api/sensors/<id>/readings/?minutes=10` — recent readings for a sensor
- `GET  /api/alerts/` — alerts, scoped to the caller's zone
- `POST /api/alerts/<id>/resolve/` — resolve an alert
- `GET/POST /api/incidents/` — list or create incidents (create is supervisor/admin only)
- `POST /api/incidents/<id>/acknowledge/` and `.../resolve/` — state transitions
- `ws://.../ws/alerts/` — live alert feed (authenticated; zone-scoped)

## Testing

```bash
python manage.py test          # everything
python manage.py test alerts   # one app
```

Tests mock the Ollama call so they run without a language model installed. The
WebSocket tests use `TransactionTestCase` because the Channels test client runs
the consumer in a separate event loop.

## Configuration

All configuration comes from environment variables read out of `.env` (see
`.env.example` for the full list): database connection, `REDIS_URL`,
`OLLAMA_HOST` / `OLLAMA_MODEL`, and `INGEST_API_KEY`. Missing required values
cause a loud startup failure rather than silently running with insecure
defaults.
