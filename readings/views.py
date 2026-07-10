from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import user_can_access_zone
from sensors.models import Sensor

from .models import Reading
from .serializers import ReadingSerializer


class ReadingCreateView(generics.CreateAPIView):
    """POST /api/readings/ — ingest one sensor reading.

    Deliberately left open (no auth): this is what the sensor simulator posts to,
    standing in for a physical device, not a logged-in dashboard user. RBAC (Sprint 5)
    is about what human users with roles can see/do, which doesn't apply here.
    """

    queryset = Reading.objects.all()
    serializer_class = ReadingSerializer


class RecentReadingsView(generics.ListAPIView):
    """GET /api/sensors/<sensor_id>/readings/?minutes=10 — last N minutes for one sensor."""

    serializer_class = ReadingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        sensor = get_object_or_404(Sensor, pk=self.kwargs['sensor_id'])
        if not user_can_access_zone(self.request.user, sensor.zone_id):
            raise PermissionDenied("You can't view readings for a sensor outside your zone.")

        minutes = int(self.request.query_params.get('minutes', 60))
        cutoff = timezone.now() - timedelta(minutes=minutes)
        return Reading.objects.filter(sensor=sensor, timestamp__gte=cutoff)
