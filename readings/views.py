from datetime import timedelta

from django.utils import timezone
from rest_framework import generics

from .models import Reading
from .serializers import ReadingSerializer


class ReadingCreateView(generics.CreateAPIView):
    """POST /api/readings/ — ingest one sensor reading."""

    queryset = Reading.objects.all()
    serializer_class = ReadingSerializer


class RecentReadingsView(generics.ListAPIView):
    """GET /api/sensors/<sensor_id>/readings/?minutes=10 — last N minutes for one sensor."""

    serializer_class = ReadingSerializer

    def get_queryset(self):
        minutes = int(self.request.query_params.get('minutes', 60))
        cutoff = timezone.now() - timedelta(minutes=minutes)
        return Reading.objects.filter(
            sensor_id=self.kwargs['sensor_id'],
            timestamp__gte=cutoff,
        )
