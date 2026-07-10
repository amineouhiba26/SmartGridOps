"""
Two very different kinds of endpoint live in this file: one a machine/device
posts to constantly with no human involved (ReadingCreateView), one a logged-
in dashboard user reads from (RecentReadingsView) — hence the completely
different permission_classes on each. generics.CreateAPIView is DRF's
pre-built "POST -> validate via serializer -> save -> return 201" view, the
write counterpart to ListAPIView (used throughout zones/sensors/alerts).
"""
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import ParseError, PermissionDenied
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import user_can_access_zone
from sensors.models import Sensor

from .models import Reading
from .permissions import HasIngestKey
from .serializers import ReadingSerializer


class ReadingCreateView(generics.CreateAPIView):
    """POST /api/readings/ — ingest one sensor reading.

    Not user-authenticated (no logged-in dashboard user is involved — this is
    what the sensor simulator, standing in for a physical device, posts to).
    Instead requires a shared-secret 'X-Ingest-Key' header, see HasIngestKey.
    """

    queryset = Reading.objects.all()
    serializer_class = ReadingSerializer
    permission_classes = [HasIngestKey]


class RecentReadingsView(generics.ListAPIView):
    """GET /api/sensors/<sensor_id>/readings/?minutes=10 — last N minutes for one sensor."""

    serializer_class = ReadingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        sensor = get_object_or_404(Sensor, pk=self.kwargs['sensor_id'])
        if not user_can_access_zone(self.request.user, sensor.zone_id):
            raise PermissionDenied("You can't view readings for a sensor outside your zone.")

        minutes_param = self.request.query_params.get('minutes', '60')
        try:
            minutes = int(minutes_param)
        except ValueError:
            raise ParseError(f"'minutes' must be a whole number, got {minutes_param!r}.")

        cutoff = timezone.now() - timedelta(minutes=minutes)
        return Reading.objects.filter(sensor=sensor, timestamp__gte=cutoff)
