"""
agents app: the AI summary agent. Three small, single-purpose files —
ollama_client.py (this one, talks to Ollama), prompts.py (builds what to ask
it), tasks.py (the Celery task tying them together) — deliberately kept
separate so each is independently testable and the "isolated agent" DoD
requirement (callable independently of the request/response cycle) is
obviously true just from the file layout.
"""
import ollama
from django.conf import settings


def generate_summary(prompt):
    """Call the local Ollama model and return its response text.

    ollama.Client(host=...) talks to the Ollama server over plain HTTP (see
    OLLAMA_HOST in settings.py — defaults to localhost:11434, wherever
    `ollama serve` is listening). Nothing about this call is Anthropic/OpenAI-
    style "send an API key to a cloud service" — Ollama runs the model
    entirely on this machine, which is why there's no API key setting at all.

    Deliberately doesn't catch exceptions — if Ollama is unreachable or errors
    out, that should propagate up so the Celery task's retry policy can handle
    it (US-6.2). This function's only job is "ask the model, return the text."
    """
    client = ollama.Client(host=settings.OLLAMA_HOST)
    response = client.generate(model=settings.OLLAMA_MODEL, prompt=prompt)
    return response['response'].strip()
