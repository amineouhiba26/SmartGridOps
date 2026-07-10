from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.models import User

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
        user = self.request.user
        queryset = Alert.objects.all()
        if user.role == User.Role.OPERATOR and user.zone_id:
            queryset = queryset.filter(sensor__zone_id=user.zone_id)
        return queryset
