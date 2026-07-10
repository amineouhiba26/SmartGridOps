from rest_framework import serializers

from alerts.models import Alert

from .models import Incident, IncidentAuditLog


class IncidentAuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentAuditLog
        fields = ['user', 'action', 'timestamp']


class IncidentSerializer(serializers.ModelSerializer):
    # many=True on both fields below: alerts is a ManyToManyField (Incident
    # model), audit_logs is the "reverse" side of a ForeignKey (many
    # IncidentAuditLog rows can point at one Incident) — different
    # relationships on the model, but both come out as a JSON list here.
    #
    # alerts is WRITABLE (PrimaryKeyRelatedField, not read_only) — this is
    # how POST /api/incidents/ accepts {"alerts": [1, 2, 3]} and turns those
    # IDs into the actual M2M links, all through this one field declaration.
    alerts = serializers.PrimaryKeyRelatedField(queryset=Alert.objects.all(), many=True)
    # audit_logs, by contrast, IS read-only — nesting IncidentAuditLogSerializer
    # here means each Incident's JSON includes its full audit trail inline,
    # but there's no way to create/edit an audit log entry through this
    # serializer — those only ever get created by incidents/services.py.
    audit_logs = IncidentAuditLogSerializer(many=True, read_only=True)

    class Meta:
        model = Incident
        fields = [
            'id', 'alerts', 'status', 'assigned_to',
            'created_at', 'acknowledged_at', 'resolved_at', 'summary', 'audit_logs',
        ]
        # status only changes via the acknowledge/resolve actions, not a direct PATCH.
        # summary is filled in later by the agents Celery task — read-only here too.
        read_only_fields = ['status', 'assigned_to', 'created_at', 'acknowledged_at', 'resolved_at', 'summary']
