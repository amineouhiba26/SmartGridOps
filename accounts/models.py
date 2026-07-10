"""
accounts app: owns the custom User model.

WHAT IS A DJANGO MODEL? A class here maps to a database table; each instance
maps to one row. `role = models.CharField(...)` below becomes a `role` column
in that table. You never write SQL directly — `User.objects.create_user(...)`,
`User.objects.filter(role='operator')` etc. all get translated into SQL by
Django's ORM (Object-Relational Mapper). Whenever a model changes, running
`manage.py makemigrations` generates a migration file (see accounts/
migrations/) recording exactly what changed, and `manage.py migrate` applies
it to the real database — this project's whole history of schema changes is
visible as a sequence of migration files per app.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Our own user model, standing in for Django's built-in one.

    WHY DOES THIS EXIST? Django ships a default User model
    (django.contrib.auth.models.User) that works fine out of the box — but
    the moment you need ANY custom field on your users (here: role, zone),
    you can't add it to Django's built-in model directly. The documented
    workaround is to define your own model that inherits from AbstractUser
    (which already has username/password/email/is_staff/... — we're not
    reimplementing auth from scratch, just extending it) and point
    settings.AUTH_USER_MODEL at it.

    THE CATCH: AUTH_USER_MODEL has to be set correctly BEFORE the very first
    `manage.py migrate` ever runs against a database. Once auth's own tables
    exist, Django won't let you swap the user model out from under them
    without a manual, error-prone migration. That's why this model exists as
    of Sprint 1 — created empty, before any real fields were needed — purely
    so this decision wouldn't have to be revisited painfully later.

    role/zone were added in Sprint 4, earlier than the backlog originally
    planned (Sprint 5), because Channels' WebSocket layer needed to know
    "which broadcast group does this user belong to" as soon as it existed.
    This model only holds that DATA, though — the actual permission
    *enforcement* (e.g. blocking an Operator from reading another zone's data
    via the REST API) lives in accounts/permissions.py, added in Sprint 5.
    """

    class Role(models.TextChoices):
        """TextChoices defines a fixed set of allowed string values for a
        field — Django validates against it in forms/the admin, and it gives
        you named constants (User.Role.OPERATOR) instead of magic strings
        scattered through the codebase. Every "enum-like" field in this
        project (Zone.ZoneType, Sensor.Status, Alert.Severity, ...) uses the
        same pattern for the same reason."""

        OPERATOR = 'operator', 'Operator'
        SUPERVISOR = 'supervisor', 'Supervisor'
        ADMIN = 'admin', 'Admin'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.OPERATOR)

    # ForeignKey = "this row points at one row in another table." Here: which
    # single Zone this user (if they're an Operator) is allowed to see.
    # Supervisors/Admins ignore this field entirely regardless of its value —
    # see accounts/permissions.py for where that distinction is actually made.
    #
    # 'zones.Zone' (a string, "app_label.ModelName") instead of importing the
    # Zone class directly avoids a circular import: zones/models.py never
    # needs to import anything from accounts, so there's no cycle to avoid in
    # THAT direction, but writing FKs as strings whenever the target lives in
    # a different app is the standard, safe default regardless.
    #
    # null=True (database allows NULL) + blank=True (Django forms/admin allow
    # leaving it empty) together mean "this can be unset" — a brand new
    # Operator account with no zone assigned yet is a normal, expected state,
    # not an error. accounts/permissions.py treats that state as "sees
    # nothing" rather than "sees everything" — see its own docstring for why
    # that's the safer default.
    #
    # on_delete=SET_NULL: if a Zone is ever deleted, any User pointing at it
    # gets this field reset to NULL rather than the User being deleted too
    # (which is what on_delete=CASCADE would do). Losing a zone shouldn't
    # take a person's whole account down with it.
    zone = models.ForeignKey(
        'zones.Zone', null=True, blank=True, on_delete=models.SET_NULL, related_name='operators',
    )
