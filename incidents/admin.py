from django.contrib import admin

from .models import Incident, IncidentAuditLog


class IncidentAuditLogInline(admin.TabularInline):
    # An "inline" shows a related model's rows directly on its parent's
    # admin edit page, as a mini-table, instead of needing to navigate to a
    # separate admin page for IncidentAuditLog. extra=0 means "don't show any
    # blank rows for adding a new one" — makes sense here since audit log
    # entries should only ever be created by incidents/services.py, never
    # typed in by hand.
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
