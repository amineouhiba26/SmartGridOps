from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import scope_to_users_zone

from .models import Sensor
from .serializers import SensorSerializer


class SensorListView(generics.ListAPIView):
    """GET /api/sensors/ — an Operator only sees sensors in their own zone."""

    serializer_class = SensorSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return scope_to_users_zone(self.request.user, Sensor.objects.all(), zone_lookup='zone_id')
