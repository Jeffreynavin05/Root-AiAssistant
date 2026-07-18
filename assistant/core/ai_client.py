"""LLM access for Root.

Every command that needs an LLM (document.py, pdf.py, ai.py) calls chat() —
none of them talk to Gemini directly. That's on purpose: chat() delegates to
an AIProvider, and get_provider() is the single place that decides which
provider to use. Swapping in a different LLM later means adding one class
below and changing get_provider() — no caller needs to change.
"""
import logging
import socket
from typing import Protocol

from google import genai
from google.genai import types, errors
from assistant.core.config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)


class AIProvider(Protocol):
    """Structural interface — anything with a matching generate() can act as
    Root's LLM backend. No inheritance required, just this shape."""

    def generate(self, prompt: str, system: str) -> str: ...


class GeminiProvider:
    """The only provider implemented today."""

    def __init__(self, api_key: str, model: str):
        self._api_key = api_key
        self._model = model
        self._client = None  # built lazily — importing this module shouldn't require a valid key

    def _get_client(self):
        if self._client is None:
            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def generate(self, prompt: str, system: str) -> str:
        response = self._get_client().models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system),
        )
        return response.text


def get_provider() -> AIProvider:
    """Factory for the active LLM provider. A future provider (e.g. OpenAI,
    a local model) plugs in here without touching any command module."""
    return GeminiProvider(GEMINI_API_KEY, GEMINI_MODEL)


_provider = get_provider()


def describe_api_error(e: Exception) -> str:
    """Turn an LLM-provider exception into a short, speakable message instead of a crash."""
    logger.warning("AI provider error: %s", e)

    if isinstance(e, (socket.gaierror, ConnectionError, TimeoutError)):
        return "It looks like you're offline — I need an internet connection to reach the AI."
    if isinstance(e, ValueError) and "API key" in str(e):
        return "I don't have a Gemini API key configured — set GEMINI_API_KEY in your .env file."
    if isinstance(e, errors.ClientError) and getattr(e, "code", None) == 429:
        return (
            "I've hit my usage limit with Gemini for now. This resets daily — "
            "try again in a little while."
        )
    if isinstance(e, errors.ClientError) and getattr(e, "code", None) in (400, 401, 403):
        return "There's a problem with my Gemini API key — check that it's set correctly."
    return "I ran into a problem talking to the AI just now. Let's try that again."


def chat(prompt: str, system: str = "You are Root, a concise, helpful voice assistant.") -> str:
    try:
        return _provider.generate(prompt, system)
    except Exception as e:
        return describe_api_error(e)
