from django.contrib import admin

from .models import Incident, IncidentAuditLog


class IncidentAuditLogInline(admin.TabularInline):
    model = IncidentAuditLog
    extra = 0
    readonly_fields = ('user', 'action', 'timestamp')


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('id', 'status', 'assigned_to', 'created_at', 'has_summary')
    list_filter = ('status',)
    readonly_fields = ('summary',)
    inlines = [IncidentAuditLogInline]

    @admin.display(boolean=True, description='Has AI summary')
    def has_summary(self, obj):
        return bool(obj.summary)
