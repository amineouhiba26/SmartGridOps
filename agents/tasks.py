from celery import shared_task

from incidents.models import Incident

from .ollama_client import generate_summary
from .prompts import build_incident_prompt


def _generate_and_store_summary(incident_id):
    """The actual work, as a plain function — kept separate from the @shared_task
    below so tests can call it directly without going through Celery's retry
    machinery (which would mean real sleeps for a failure-path test)."""
    incident = Incident.objects.get(pk=incident_id)
    prompt = build_incident_prompt(incident)
    summary = generate_summary(prompt)
    incident.summary = summary
    # update_fields=['summary'] makes Django only UPDATE that one column,
    # instead of every field on the model. Matters here specifically because
    # this task runs sometime after the incident was created — an Operator
    # could have acknowledged it in the meantime, and a plain .save() would
    # overwrite THAT change with the stale status this Python object was
    # loaded with a moment ago.
    incident.save(update_fields=['summary'])


# bind=True makes Celery pass the task instance itself as the first argument
# (self, below) — needed to access retry-related functionality, though this
# particular task only uses it indirectly via autoretry_for.
@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_backoff_max=60, max_retries=3)
def generate_incident_summary(self, incident_id):
    """Runs after an Incident is created (see incidents/views.py). Fully async —
    doesn't block the request that created the Incident (US-6.2).

    autoretry_for=(Exception,) is deliberately broad: whatever goes wrong calling
    Ollama (connection refused, timeout, model not pulled yet...), retry with
    backoff rather than giving up immediately. If every retry fails, the Incident
    still works fine — summary just stays blank (see Incident.summary's docstring).
    """
    _generate_and_store_summary(incident_id)
