from unittest.mock import patch

from django.contrib.gis.geos import Point, Polygon
from rest_framework.test import APITestCase

from accounts.models import User
from alerts.models import Alert
from sensors.models import Sensor
from zones.models import Zone

from .models import Incident, IncidentAuditLog

ZONE_A_BOUNDARY = Polygon((
    (46.60, 24.65), (46.60, 24.70), (46.65, 24.70), (46.65, 24.65), (46.60, 24.65),
))
ZONE_B_BOUNDARY = Polygon((
    (46.65, 24.70), (46.65, 24.75), (46.70, 24.75), (46.70, 24.70), (46.65, 24.70),
))


class IncidentCreationPermissionTests(APITestCase):
    """US-5.1/US-5.2: only Supervisor/Admin can group alerts into an Incident."""

    def setUp(self):
        zone = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=ZONE_A_BOUNDARY)
        sensor = Sensor.objects.create(zone=zone, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67))
        self.alert = Alert.objects.create(sensor=sensor, severity=Alert.Severity.HIGH, z_score=8.0)

    def test_operator_cannot_create_an_incident(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR)
        self.client.force_authenticate(operator)

        response = self.client.post('/api/incidents/', {'alerts': [self.alert.id]})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Incident.objects.count(), 0)

    @patch('incidents.views.generate_incident_summary')
    def test_creating_an_incident_dispatches_the_summary_task(self, mock_task):
        """US-6.1: creating an Incident kicks off the AI summary — async, not
        blocking this request (mocked here; agents/tests.py covers the task itself)."""
        supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(supervisor)

        response = self.client.post('/api/incidents/', {'alerts': [self.alert.id]})

        self.assertEqual(response.status_code, 201)
        incident_id = response.data['id']
        mock_task.delay.assert_called_once_with(incident_id)

    def test_supervisor_can_create_an_incident(self):
        supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(supervisor)

        response = self.client.post('/api/incidents/', {'alerts': [self.alert.id]})

        self.assertEqual(response.status_code, 201)
        incident = Incident.objects.get()
        self.assertEqual(incident.assigned_to, supervisor)
        self.assertEqual(list(incident.alerts.all()), [self.alert])


class IncidentListViewPermissionTests(APITestCase):
    """DoD for E5: an Operator cannot see another zone's incidents via the API."""

    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=ZONE_A_BOUNDARY)
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.INDUSTRIAL, boundary=ZONE_B_BOUNDARY)
        sensor_a = Sensor.objects.create(zone=self.zone_a, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67))
        sensor_b = Sensor.objects.create(zone=self.zone_b, sensor_type=Sensor.SensorType.WATER, location=Point(46.67, 24.72))
        alert_a = Alert.objects.create(sensor=sensor_a, severity=Alert.Severity.HIGH, z_score=8.0)
        alert_b = Alert.objects.create(sensor=sensor_b, severity=Alert.Severity.HIGH, z_score=9.0)
        self.incident_a = Incident.objects.create()
        self.incident_a.alerts.add(alert_a)
        self.incident_b = Incident.objects.create()
        self.incident_b.alerts.add(alert_b)

    def test_operator_only_sees_incidents_touching_their_zone(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_a)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/incidents/')

        ids = {i['id'] for i in response.data}
        self.assertEqual(ids, {self.incident_a.id})

    def test_supervisor_sees_every_incident(self):
        supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(supervisor)

        response = self.client.get('/api/incidents/')

        ids = {i['id'] for i in response.data}
        self.assertEqual(ids, {self.incident_a.id, self.incident_b.id})

    def test_operator_with_no_zone_assigned_sees_nothing(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR)
        self.client.force_authenticate(operator)

        response = self.client.get('/api/incidents/')

        self.assertEqual(response.data, [])


class IncidentStatusTransitionTests(APITestCase):
    """Fix: acknowledge/resolve now validate the current status instead of
    silently overwriting it (e.g. re-acknowledging a resolved incident)."""

    def setUp(self):
        zone = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=ZONE_A_BOUNDARY)
        sensor = Sensor.objects.create(zone=zone, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67))
        alert = Alert.objects.create(sensor=sensor, severity=Alert.Severity.HIGH, z_score=8.0)
        self.incident = Incident.objects.create()
        self.incident.alerts.add(alert)
        self.supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(self.supervisor)

    def test_cannot_acknowledge_an_already_resolved_incident(self):
        self.client.post(f'/api/incidents/{self.incident.id}/resolve/')

        response = self.client.post(f'/api/incidents/{self.incident.id}/acknowledge/')

        self.assertEqual(response.status_code, 400)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)

    def test_cannot_acknowledge_twice(self):
        self.client.post(f'/api/incidents/{self.incident.id}/acknowledge/')

        response = self.client.post(f'/api/incidents/{self.incident.id}/acknowledge/')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(IncidentAuditLog.objects.filter(action=IncidentAuditLog.Action.ACKNOWLEDGED).count(), 1)

    def test_cannot_resolve_twice(self):
        self.client.post(f'/api/incidents/{self.incident.id}/resolve/')

        response = self.client.post(f'/api/incidents/{self.incident.id}/resolve/')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(IncidentAuditLog.objects.filter(action=IncidentAuditLog.Action.RESOLVED).count(), 1)

    def test_can_resolve_directly_from_open_without_acknowledging_first(self):
        response = self.client.post(f'/api/incidents/{self.incident.id}/resolve/')

        self.assertEqual(response.status_code, 200)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)


class IncidentAcknowledgeResolveTests(APITestCase):
    """US-5.3: acknowledge/resolve an incident, zone-gated, tracked in the audit log."""

    def setUp(self):
        self.zone_a = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=ZONE_A_BOUNDARY)
        self.zone_b = Zone.objects.create(name='Zone B', zone_type=Zone.ZoneType.INDUSTRIAL, boundary=ZONE_B_BOUNDARY)
        sensor_a = Sensor.objects.create(zone=self.zone_a, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67))
        alert_a = Alert.objects.create(sensor=sensor_a, severity=Alert.Severity.HIGH, z_score=8.0)
        self.incident = Incident.objects.create()
        self.incident.alerts.add(alert_a)

    def test_operator_in_zone_can_acknowledge_and_it_is_audit_logged(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_a)
        self.client.force_authenticate(operator)

        response = self.client.post(f'/api/incidents/{self.incident.id}/acknowledge/')

        self.assertEqual(response.status_code, 200)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.ACKNOWLEDGED)
        self.assertIsNotNone(self.incident.acknowledged_at)

        log = IncidentAuditLog.objects.get()
        self.assertEqual(log.user, operator)
        self.assertEqual(log.action, IncidentAuditLog.Action.ACKNOWLEDGED)

    def test_operator_outside_zone_cannot_acknowledge(self):
        operator = User.objects.create_user('operator', password='x', role=User.Role.OPERATOR, zone=self.zone_b)
        self.client.force_authenticate(operator)

        response = self.client.post(f'/api/incidents/{self.incident.id}/acknowledge/')

        self.assertEqual(response.status_code, 403)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.OPEN)
        self.assertEqual(IncidentAuditLog.objects.count(), 0)

    def test_resolve_is_audit_logged(self):
        supervisor = User.objects.create_user('supervisor', password='x', role=User.Role.SUPERVISOR)
        self.client.force_authenticate(supervisor)

        response = self.client.post(f'/api/incidents/{self.incident.id}/resolve/')

        self.assertEqual(response.status_code, 200)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, Incident.Status.RESOLVED)
        self.assertIsNotNone(self.incident.resolved_at)

        log = IncidentAuditLog.objects.get()
        self.assertEqual(log.user, supervisor)
        self.assertEqual(log.action, IncidentAuditLog.Action.RESOLVED)
