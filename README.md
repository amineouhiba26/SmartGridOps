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
