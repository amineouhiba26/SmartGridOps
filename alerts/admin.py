from django.contrib import admin

from .models import Alert


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('sensor', 'severity', 'z_score', 'status', 'created_at')
    list_filter = ('severity', 'status')
