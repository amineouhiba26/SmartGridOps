from django.conf import settings
from rest_framework.permissions import BasePermission


class HasIngestKey(BasePermission):
    """Checks a shared-secret header instead of a logged-in user.

    The caller here is a device (or our simulator standing in for one), not a
    person with an account — Django's normal user-based auth doesn't apply.
    Without this, anyone who can reach the API could post fake readings for
    any sensor, which would poison the exact rolling baseline the anomaly
    detector (Sprint 3) trusts completely.
    """

    def has_permission(self, request, view):
        expected_key = settings.INGEST_API_KEY
        provided_key = request.headers.get('X-Ingest-Key', '')
        # bool(expected_key) matters: if INGEST_API_KEY was never configured,
        # fail closed (nothing can ingest) rather than accepting every request.
        return bool(expected_key) and provided_key == expected_key
