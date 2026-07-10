from django.contrib import admin

from .models import Incident, IncidentAuditLog


class IncidentAuditLogInline(admin.TabularInline):
    model = IncidentAuditLog
    extra = 0
    readonly_fields = ('user', 'action', 'timestamp')


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('id', 'status', 'assigned_to', 'created_at')
    list_filter = ('status',)
    inlines = [IncidentAuditLogInline]
