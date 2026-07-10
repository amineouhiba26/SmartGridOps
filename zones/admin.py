"""Registers Zone with the admin, with an interactive map widget for drawing boundaries."""
from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from django.db.models import Count

from .models import Zone


@admin.register(Zone)
class ZoneAdmin(GISModelAdmin):
    # GISModelAdmin (instead of plain admin.ModelAdmin) is what renders an
    # interactive OpenLayers map for the `boundary` PolygonField, letting you
    # draw a zone's shape by clicking on a map instead of typing raw
    # coordinates. Every other admin behavior (list page, filtering, ...) is
    # identical to a normal ModelAdmin — GISModelAdmin only changes how
    # geometry fields render on the add/edit form.
    list_display = ('name', 'zone_type', 'sensor_count')

    def get_queryset(self, request):
        # `annotate()` adds a computed value to each row of the queryset,
        # calculated by the database (not fetched then computed in Python) —
        # here, "how many Sensor rows point at this Zone via their `zone`
        # foreign key." `sensors` is Sensor.zone's related_name (see
        # sensors/models.py), which is what lets us write Count('sensors')
        # starting from Zone even though the FK column itself lives on the
        # Sensor table, not this one.
        return super().get_queryset(request).annotate(_sensor_count=Count('sensors'))

    @admin.display(description='Sensors', ordering='_sensor_count')
    def sensor_count(self, obj):
        # A method in list_display becomes a computed column instead of a
        # real model field. It reads the _sensor_count value get_queryset()
        # attached above — one extra DB-level COUNT per zone via annotate(),
        # rather than triggering a separate query per row (which naively
        # writing `obj.sensors.count()` here instead would do — 9 zones would
        # mean 9 extra queries instead of the annotate()'s single one).
        return obj._sensor_count
