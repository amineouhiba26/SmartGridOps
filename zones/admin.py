from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from django.db.models import Count

from .models import Zone


@admin.register(Zone)
class ZoneAdmin(GISModelAdmin):
    list_display = ('name', 'zone_type', 'sensor_count')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_sensor_count=Count('sensors'))

    @admin.display(description='Sensors', ordering='_sensor_count')
    def sensor_count(self, obj):
        return obj._sensor_count
