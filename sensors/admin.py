"""Registers Sensor with the admin, with a map widget for placing its point."""
from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .models import Sensor


@admin.register(Sensor)
class SensorAdmin(GISModelAdmin):
    list_display = ('sensor_type', 'zone', 'status', 'created_at')
    # list_filter adds a sidebar of clickable filters on the admin's list
    # page — 'zone' works here because it's a ForeignKey; Django auto-builds
    # a "filter by which Zone" dropdown from the actual Zone rows in the DB.
    list_filter = ('sensor_type', 'status', 'zone')
