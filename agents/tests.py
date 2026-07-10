from unittest.mock import patch

from django.contrib.gis.geos import Point, Polygon
from django.test import TestCase

from alerts.models import Alert
from incidents.models import Incident
from sensors.models import Sensor
from zones.models import Zone

from .prompts import build_incident_prompt
from .tasks import _generate_and_store_summary, generate_incident_summary

TEST_BOUNDARY = Polygon((
    (46.60, 24.65), (46.60, 24.70), (46.65, 24.70), (46.65, 24.65), (46.60, 24.65),
))


def _make_incident_with_one_alert():
    zone = Zone.objects.create(name='Zone A', zone_type=Zone.ZoneType.RESIDENTIAL, boundary=TEST_BOUNDARY)
    sensor = Sensor.objects.create(zone=zone, sensor_type=Sensor.SensorType.WATER, location=Point(46.62, 24.67))
    alert = Alert.objects.create(sensor=sensor, severity=Alert.Severity.HIGH, z_score=7.2)
    incident = Incident.objects.create()
    incident.alerts.add(alert)
    return incident


class BuildIncidentPromptTests(TestCase):
    def test_prompt_includes_zone_severity_sensor_type_and_stays_scoped_to_summarizing(self):
        incident = _make_incident_with_one_alert()

        prompt = build_incident_prompt(incident)

        self.assertIn('Zone A', prompt)
        self.assertIn('High', prompt)  # severity display
        self.assertIn('Water', prompt)  # sensor type display
        # US-6.1's tech note: keep the agent's job narrow — summarization, not detection.
        self.assertIn('Do not guess at a root cause', prompt)


class GenerateAndStoreSummaryTests(TestCase):
    """US-6.1/US-6.2, with a mocked LLM response as the DoD requires."""

    def setUp(self):
        self.incident = _make_incident_with_one_alert()

    @patch('agents.tasks.generate_summary')
    def test_successful_call_stores_the_summary(self, mock_generate_summary):
        mock_generate_summary.return_value = 'Water pressure spiked in Zone A.'

        _generate_and_store_summary(self.incident.id)

        self.incident.refresh_from_db()
        self.assertEqual(self.incident.summary, 'Water pressure spiked in Zone A.')

    @patch('agents.tasks.generate_summary')
    def test_ollama_failure_leaves_incident_working_with_no_summary(self, mock_generate_summary):
        mock_generate_summary.side_effect = ConnectionError('Ollama is unreachable')

        # The plain function must let the exception through — that's what gives
        # Celery's autoretry_for something to catch and retry on.
        with self.assertRaises(ConnectionError):
            _generate_and_store_summary(self.incident.id)

        self.incident.refresh_from_db()
        self.assertEqual(self.incident.summary, '')  # untouched — Incident still works fine


class TaskRetryConfigTests(TestCase):
    def test_task_is_configured_to_retry_on_failure(self):
        self.assertEqual(generate_incident_summary.autoretry_for, (Exception,))
        self.assertEqual(generate_incident_summary.max_retries, 3)
        self.assertTrue(generate_incident_summary.retry_backoff)
