import os

from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')
# Read CELERY_* settings from Django's settings.py.
app.config_from_object('django.conf:settings', namespace='CELERY')
# Auto-find tasks.py in every installed app (e.g. alerts/tasks.py).
app.autodiscover_tasks()
