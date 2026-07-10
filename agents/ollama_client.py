import ollama
from django.conf import settings


def generate_summary(prompt):
    """Call the local Ollama model and return its response text.

    Deliberately doesn't catch exceptions — if Ollama is unreachable or errors
    out, that should propagate up so the Celery task's retry policy can handle
    it (US-6.2). This function's only job is "ask the model, return the text."
    """
    client = ollama.Client(host=settings.OLLAMA_HOST)
    response = client.generate(model=settings.OLLAMA_MODEL, prompt=prompt)
    return response['response'].strip()
