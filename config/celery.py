"""
Builds the Celery application object for this project.

WHAT IS THIS FILE? Separate from Django's own startup, a Celery *worker*
process (`celery -A config worker`) and a Celery *beat* process (`celery -A
config beat`) both import this module to get the `app` object below — it's
their equivalent of manage.py: the thing that boots everything up. "-A
config" is literally "the Celery Application is defined in the config
package" — i.e. this file.

config/__init__.py imports `app` as `celery_app` and re-exports it, which is
what makes @shared_task (used in alerts/tasks.py, agents/tasks.py) work at
all: shared_task-decorated functions register themselves with whatever
Celery app Django loaded, and this import is what guarantees one gets loaded
every time Django starts — not just when a Celery process starts.
"""

import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')
# Any setting named CELERY_SOMETHING in settings.py becomes this app's
# `SOMETHING` config option — e.g. CELERY_BROKER_URL there becomes
# app.conf.broker_url here. namespace='CELERY' is what makes that prefix-
# stripping happen.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Looks inside every app listed in INSTALLED_APPS for a tasks.py module and
# registers whatever @shared_task functions it finds — this is why
# alerts/tasks.py and agents/tasks.py don't need to be manually registered
# anywhere; being named tasks.py inside an installed app is enough.
app.autodiscover_tasks()
