"""
AlertListView uses a generic view (like zones/sensors' list views) since it's
a standard "GET -> filtered list" endpoint. AlertResolveView doesn't fit any
of DRF's generic view shapes (it's a POST that doesn't create a new object or
map cleanly onto "update this object's fields from the request body") — for
that, plain APIView is DRF's base class: you write the HTTP method
(post/get/...) as a regular method yourself, with full control, and DRF
still gives you request parsing, permission checks, and response rendering.
"""
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import scope_to_users_zone, user_can_access_zone

from .models import Alert
from .serializers import AlertSerializer


class AlertListView(generics.ListAPIView):
    """GET /api/alerts/ — same role/zone scoping as the WebSocket groups.

    Used for the initial page load (before any live update has arrived) and as
    the polling fallback (US-4.3) if the WebSocket connection is down.
    """

    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return scope_to_users_zone(self.request.user, Alert.objects.all(), zone_lookup='sensor__zone_id')


class AlertResolveView(APIView):
    """POST /api/alerts/<id>/resolve/ — mark an alert resolved.

    An Operator can only resolve alerts in their own zone; Supervisor/Admin can
    resolve any. (Not audit-logged — US-5.3's audit log is specifically for
    Incident status changes; a lone Alert is a lighter-weight object.)
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        alert = generics.get_object_or_404(Alert, pk=pk)
        if not user_can_access_zone(request.user, alert.sensor.zone_id):
            raise PermissionDenied("You can't resolve an alert outside your zone.")

        alert.status = Alert.Status.RESOLVED
        alert.save()
        return Response(AlertSerializer(alert).data)
