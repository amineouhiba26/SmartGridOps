"""
WHAT IS A DRF "GENERIC VIEW"? generics.ListAPIView is a pre-built view class
that handles "GET this URL -> return a JSON list of objects" — you supply a
serializer_class and a queryset (or a get_queryset() method, when the
queryset depends on who's asking, like here), and DRF handles the rest:
calling the serializer, paginating if configured, returning the right HTTP
status. It's the read-only counterpart to generics.ListCreateAPIView (used
in incidents/views.py, which also handles POST).
"""
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import scope_to_users_zone

from .models import Zone
from .serializers import ZoneSerializer


class ZoneListView(generics.ListAPIView):
    """GET /api/zones/ — an Operator only sees their own zone; everyone else sees all."""

    serializer_class = ZoneSerializer
    permission_classes = [IsAuthenticated]  # must be logged in at all; see get_queryset for WHICH zones

    def get_queryset(self):
        # get_queryset() (instead of a static `queryset = Zone.objects.all()`
        # class attribute) is how a generic view's data set can depend on
        # runtime state — here, self.request.user, which is only known once
        # an actual request comes in, not at class-definition time.
        return scope_to_users_zone(self.request.user, Zone.objects.all(), zone_lookup='id')
