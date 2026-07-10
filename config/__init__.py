# Importing celery_app here makes sure Celery starts up whenever Django does,
# so @shared_task-decorated functions elsewhere in the project get registered.
from .celery import app as celery_app

__all__ = ('celery_app',)
