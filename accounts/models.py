from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Our own user model, standing in for Django's default one.

    We're creating it this early only because Django won't let you swap
    AUTH_USER_MODEL after the first migration without a lot of pain.

    role/zone were added in Sprint 4 (earlier than planned) because the
    WebSocket layer needs to know "which group does this user belong to"
    right away. This is just the data; the actual permission *enforcement*
    (blocking an Operator from reading another zone's data via the API)
    is still Sprint 5's job.
    """

    class Role(models.TextChoices):
        OPERATOR = 'operator', 'Operator'
        SUPERVISOR = 'supervisor', 'Supervisor'
        ADMIN = 'admin', 'Admin'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.OPERATOR)
    # Only meaningful for Operators — the one zone they're allowed to see.
    # Supervisors/Admins ignore this field entirely and see every zone.
    zone = models.ForeignKey(
        'zones.Zone', null=True, blank=True, on_delete=models.SET_NULL, related_name='operators',
    )
