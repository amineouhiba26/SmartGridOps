"""
Ties together everything the incidents app depends on: accounts.permissions
for zone-scoping, agents.tasks for kicking off the AI summary, and
incidents.services for the actual acknowledge/resolve rules. This file
itself is deliberately thin — its only jobs are "who's allowed to do this"
(permissions) and "translate the result into an HTTP response" (calling
services.py and catching what it raises).
"""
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
    """GET /api/incidents/ (zone-scoped, like everything else) — POST (Supervisor/Admin only).

    ListCreateAPIView handles BOTH verbs in one class — GET uses get_queryset()
    below, POST uses the serializer to validate + perform_create() to save.
    Different rules per verb (Operators can list but not create) is exactly
    why get_permissions() is overridden below instead of a single static
    permission_classes list.
    """

    serializer_class = IncidentSerializer

    def get_permissions(self):
        # get_permissions() (a method) instead of permission_classes (a plain
        # list) is the standard way to vary permissions by HTTP verb on the
        # same view — self.request.method is only known once a request has
        # actually arrived.
        if self.request.method == 'POST':
            return [IsSupervisorOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return scope_to_users_zone(self.request.user, Incident.objects.all(), zone_lookup='alerts__sensor__zone_id')

    def perform_create(self, serializer):
        # perform_create() is a hook generic views call after the incoming
        # data has already been validated by the serializer — the right
        # place to attach extra data the CLIENT didn't send (here:
        # assigned_to, set to whoever's making the request, not something
        # they get to pick themselves) and to trigger side effects.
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
