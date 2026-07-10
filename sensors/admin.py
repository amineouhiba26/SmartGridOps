from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .models import Sensor


@admin.register(Sensor)
class SensorAdmin(GISModelAdmin):
    list_display = ('sensor_type', 'zone', 'status', 'created_at')
    list_filter = ('sensor_type', 'status', 'zone')
