from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import scope_to_users_zone

from .models import Zone
from .serializers import ZoneSerializer


class ZoneListView(generics.ListAPIView):
    """GET /api/zones/ — an Operator only sees their own zone; everyone else sees all."""

    serializer_class = ZoneSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return scope_to_users_zone(self.request.user, Zone.objects.all(), zone_lookup='id')
