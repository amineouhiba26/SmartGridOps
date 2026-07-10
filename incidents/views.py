from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsSupervisorOrAdmin, scope_to_users_zone, user_can_access_zone
from agents.tasks import generate_incident_summary

from .models import Incident
from .serializers import IncidentSerializer
from .services import InvalidIncidentTransition, acknowledge_incident, resolve_incident


def _can_access_incident(user, incident):
    # An Operator can act on an Incident if it touches their zone at all — even if
    # the Incident also groups alerts from other zones. A stricter "only if every
    # alert is in my zone" rule would be more precise but isn't needed for this
    # project's scope; noting it here rather than quietly picking one.
    return any(user_can_access_zone(user, alert.sensor.zone_id) for alert in incident.alerts.all())


class IncidentListCreateView(generics.ListCreateAPIView):
    """GET /api/incidents/ (zone-scoped, like everything else) — POST (Supervisor/Admin only)."""

    serializer_class = IncidentSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsSupervisorOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return scope_to_users_zone(self.request.user, Incident.objects.all(), zone_lookup='alerts__sensor__zone_id')

    def perform_create(self, serializer):
        incident = serializer.save(assigned_to=self.request.user)
        # .delay() queues the task on Redis and returns immediately — this request
        # doesn't wait for the LLM to respond (US-6.1/US-6.2).
        generate_incident_summary.delay(incident.id)


class IncidentAcknowledgeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        incident = generics.get_object_or_404(Incident, pk=pk)
        if not _can_access_incident(request.user, incident):
            raise PermissionDenied("You can't act on an incident outside your zone.")
        try:
            acknowledge_incident(incident, request.user)
        except InvalidIncidentTransition as exc:
            raise ValidationError(str(exc))
        return Response(IncidentSerializer(incident).data)


class IncidentResolveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        incident = generics.get_object_or_404(Incident, pk=pk)
        if not _can_access_incident(request.user, incident):
            raise PermissionDenied("You can't act on an incident outside your zone.")
        try:
            resolve_incident(incident, request.user)
        except InvalidIncidentTransition as exc:
            raise ValidationError(str(exc))
        return Response(IncidentSerializer(incident).data)
