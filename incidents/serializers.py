from rest_framework import serializers

from alerts.models import Alert

from .models import Incident, IncidentAuditLog


class IncidentAuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentAuditLog
        fields = ['user', 'action', 'timestamp']


class IncidentSerializer(serializers.ModelSerializer):
    alerts = serializers.PrimaryKeyRelatedField(queryset=Alert.objects.all(), many=True)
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
