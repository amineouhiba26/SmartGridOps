"""
Channels group names, defined ONCE here and imported by both
alerts/consumers.py (which JOINS a group when a connection opens) and
alerts/realtime.py (which SENDS to a group when an Alert is created). Group
names are just plain strings as far as Channels/Redis are concerned — there's
nothing stopping the two files from computing slightly different strings and
silently never matching each other, which is exactly the kind of bug this
tiny shared module exists to rule out.
"""

ALL_ZONES_GROUP = 'alerts_all'


def zone_group(zone_id):
    return f'alerts_zone_{zone_id}'
