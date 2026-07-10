"""
Django settings for the Smart Grid Ops project.

WHAT IS THIS FILE? Every Django project has exactly one settings module (this
one, config/settings.py — "config" is just the name we gave the project when
we ran `django-admin startproject config`). It's plain Python: every variable
defined at module level here (SECRET_KEY, DEBUG, DATABASES, ...) becomes a
setting Django reads at startup. There's no special syntax — it's read with
`from django.conf import settings; settings.SOME_NAME`.

Settings are grouped below roughly in the order django-admin generated them,
with our additions (GeoDjango, Channels, Celery, Ollama) appended near the
bottom of each relevant section as they were introduced sprint by sprint.

For the full list of built-in settings and what they do:
https://docs.djangoproject.com/en/6.0/ref/settings/
"""

from pathlib import Path
from decouple import config

# BASE_DIR is the project's root folder (the one with manage.py in it). Every
# other path in this file is built relative to it, so the project still works
# no matter where on disk it's cloned/copied to.
BASE_DIR = Path(__file__).resolve().parent.parent


# --- Core security settings -------------------------------------------------
#
# `config(...)` here isn't Django — it's python-decouple's function (imported
# above), which reads key=value pairs from a local `.env` file. This is how we
# keep secrets (passwords, API keys) out of git: settings.py is committed, but
# .env is in .gitignore. See .env.example for the full list of variables this
# project expects.

# SECRET_KEY is used internally by Django to sign session cookies, password
# reset tokens, etc. config('SECRET_KEY') with no default means Django will
# refuse to start at all if .env doesn't define one — better than silently
# running with a blank/guessable key.
SECRET_KEY = config('SECRET_KEY')

# DEBUG=True gives you detailed error pages with full tracebacks — extremely
# useful in development, and a serious information leak if left on in
# production (it can expose settings, source code, SQL queries...). Defaults
# to False so forgetting to set DEBUG in .env fails safe.
DEBUG = config('DEBUG', default=False, cast=bool)

# Which Host headers Django will accept requests for. Since this project only
# ever runs locally (dev server + Django test client), this short list covers
# everything we need; a real deployment would list its real domain(s) here.
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']


# --- Installed apps -----------------------------------------------------
#
# INSTALLED_APPS is the single most important setting to understand as a
# beginner: it's the list of Django "apps" (self-contained bundles of
# models/views/etc.) that are active in this project. If an app isn't listed
# here, Django won't find its models, won't include its migrations, won't
# discover its admin registrations — it effectively doesn't exist.
#
# The first 6 entries (daphne through staticfiles) are Django's own built-in
# apps, present in every Django project. Everything after 'rest_framework' is
# either a third-party package (channels) or one of OUR apps — each one is a
# Python package (a folder with an __init__.py) living at the project root,
# created with `django-admin startapp <name>`. One app = one clear
# responsibility: accounts owns the User model, zones owns Zone, sensors owns
# Sensor, and so on — see HOW_IT_WORKS.md for the full map of what each app does
# and why the project is split up this way.

INSTALLED_APPS = [
    'daphne',  # must be first: makes `runserver` ASGI/WebSocket-capable, not just HTTP
    'django.contrib.admin',        # the auto-generated /admin/ site
    'django.contrib.auth',         # users, groups, permissions, login/logout
    'django.contrib.contenttypes',  # lets other apps reference "any model" generically
    'django.contrib.sessions',     # server-side session storage (used by admin login, auth)
    'django.contrib.messages',     # one-off flash messages (mostly used by the admin)
    'django.contrib.staticfiles',  # collects/serves CSS/JS/images
    'django.contrib.gis',  # GeoDjango: adds spatial model fields (PointField, PolygonField, ...)
    'rest_framework',  # Django REST Framework — turns models into JSON APIs
    'channels',  # Django Channels — adds WebSocket support on top of normal HTTP
    'accounts',   # our custom User model (role, zone)
    'zones',      # city zones (GeoDjango polygons)
    'sensors',    # sensors placed inside zones (GeoDjango points)
    'readings',   # time-series sensor values + the ingestion API
    'alerts',     # anomaly detection (Celery) + live delivery (Channels)
    'incidents',  # grouping alerts, acknowledge/resolve workflow, audit log
    'agents',     # the Ollama AI summary agent
]

# Tells Django "when you need a User model, use accounts.User, not your
# built-in default one." This has to be set before the FIRST migration ever
# runs against a database — see accounts/models.py's docstring for why.
AUTH_USER_MODEL = 'accounts.User'

# MIDDLEWARE is a pipeline every HTTP request/response passes through, in
# order, before/after reaching your view. E.g. AuthenticationMiddleware is
# what makes `request.user` available in every view. This list is the
# Django default — we haven't needed to add anything to it.
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Which Python module defines the project's URL routes. See config/urls.py —
# it's the top-level "table of contents" that includes each app's own urls.py.
ROOT_URLCONF = 'config.urls'

# Configures Django's HTML template engine. We don't render any HTML templates
# ourselves (everything is a JSON API, consumed by Sprint 7's Angular
# frontend) — this is only here because django.contrib.admin needs it to
# render the admin site's own pages.
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# WSGI vs ASGI: WSGI is the traditional "one request in, one response out"
# interface nearly all Django deployments used for years. ASGI is the newer
# interface that also supports long-lived connections like WebSockets — which
# is why Channels (Sprint 4) needs it. We keep both defined: WSGI_APPLICATION
# for any tooling that still expects it, ASGI_APPLICATION as what daphne
# (see INSTALLED_APPS above) actually serves `runserver` through.
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# A "channel layer" is how Channels lets separate processes talk to each
# other — e.g. a Celery worker (which has no WebSocket connections of its own)
# telling the webserver process "broadcast this to everyone subscribed to
# zone 3's alerts." Redis is the actual message bus underneath; this project
# already runs Redis for Celery, so Channels just reuses that same instance.
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [config('REDIS_URL', default='redis://localhost:6379/0')],
        },
    },
}


# --- Database -----------------------------------------------------------
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases
#
# DATABASES tells Django's ORM (the layer that turns Python model classes
# into SQL) which database to actually talk to. Everything else in this
# project — every models.py file, every migration, every `Model.objects.
# filter(...)` call — goes through whatever's configured here without
# needing to know it's specifically Postgres.

DATABASES = {
    'default': {
        # The "postgis" backend is django.contrib.gis's Postgres backend — a
        # regular Postgres connection, plus support for the spatial types
        # GeoDjango's PointField/PolygonField need (see zones/models.py,
        # sensors/models.py). Ordinary Django projects use
        # 'django.db.backends.postgresql' instead.
        'ENGINE': 'django.contrib.gis.db.backends.postgis',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT'),
    }
}


# --- Password validation -------------------------------------------------
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators
#
# These run whenever a password is set via Django's built-in forms (e.g. the
# admin's "add user" form, or `manage.py createsuperuser`) — rejecting
# passwords that are too short, too common, too similar to the username, or
# entirely numeric. This project doesn't have a public signup form, but the
# validators still guard admin-created accounts.

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# --- Internationalization -------------------------------------------------
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

# All datetimes are stored and processed in UTC (USE_TZ=True makes every
# datetime "timezone-aware" instead of a naive, ambiguous timestamp) — a
# datetime like an Alert's created_at is only ever converted to a local time
# zone at the point of *display*, never stored that way. This matters a lot
# once you have sensors/users that could span multiple real-world time zones.
TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# --- Static files (CSS, JavaScript, Images) -------------------------------
# https://docs.djangoproject.com/en/6.0/howto/static-files/
#
# Only used by the Django admin's own CSS/JS/icons in this project (e.g. the
# OpenLayers map widget's assets — see zones/admin.py) since we don't serve
# any of our own frontend templates.

STATIC_URL = 'static/'


# --- Celery (background/scheduled tasks) ----------------------------------
#
# Celery lets us run code OUTSIDE the request/response cycle — either on a
# schedule (the anomaly scan, every 5 minutes, Sprint 3) or triggered by an
# event but without making the triggering HTTP request wait for it (the AI
# summary agent, Sprint 6). See config/celery.py for how the Celery app
# itself is constructed; these settings configure that app.
#
# BROKER_URL is where task messages get queued (Redis, here); RESULT_BACKEND
# is where a task's return value gets stored so something can later ask "is
# task X done yet, and what did it return?" — reusing the same Redis instance
# Channels uses is a convenience for a small project, not a requirement.
CELERY_BROKER_URL = config('REDIS_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = config('REDIS_URL', default='redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# CELERY_BEAT_SCHEDULE defines Celery's cron-like periodic tasks. "celery
# beat" is a separate process (started with `celery -A config beat`) whose
# only job is publishing a task message on this schedule; an ordinary Celery
# *worker* process is what actually picks the message up and runs it. Two
# separate processes because "decide when to run" and "actually run it"
# scale differently — you might want several workers but only ever one beat.
CELERY_BEAT_SCHEDULE = {
    'scan-for-anomalies': {
        'task': 'alerts.tasks.scan_for_anomalies',
        'schedule': 300.0,  # every 5 minutes, per US-3.1
    },
}

# --- Ollama (Sprint 6's AI summary agent) ---------------------------------
# Ollama runs entirely on your own machine (no cloud API, no API key) — see
# agents/ollama_client.py for the one function that actually talks to it.
OLLAMA_HOST = config('OLLAMA_HOST', default='http://localhost:11434')
OLLAMA_MODEL = config('OLLAMA_MODEL', default='llama3.1')

# --- Sensor ingestion authentication --------------------------------------
# A shared secret the sensor simulator (or any real device) must send in an
# 'X-Ingest-Key' header to POST /api/readings/ — see readings/permissions.py
# for the check itself. No default value on purpose: if INGEST_API_KEY is
# missing from .env, every ingestion request gets rejected instead of the
# endpoint silently accepting anything from anyone.
INGEST_API_KEY = config('INGEST_API_KEY', default='')
