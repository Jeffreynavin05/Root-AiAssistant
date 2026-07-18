"""Configuration — secrets come from .env, everything else from config.json.

Keeping secrets out of config.json on purpose: config.json is safe to commit
and hand-edit (voice, wake word, default folders, model name), while .env
holds the API key and is gitignored. Never move GEMINI_API_KEY into
config.json.
"""
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads the .env file in the project root

logger = logging.getLogger(__name__)

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

# Used if config.json is missing or invalid, so the assistant still starts.
_DEFAULTS = {
    "assistant_name": "Root",
    "wake_word": "root",
    "gemini_model": "gemini-flash-latest",
    "tts_driver": "nsss",
    "downloads_dir": "~/Downloads",
    "vscode_cmd": "code",
    "default_weather_location": "New York",
    "memory_max_turns": 5,
    "parser_confidence_threshold": 0.82,
}


def _load_settings() -> dict:
    if not _CONFIG_PATH.exists():
        logger.warning("config.json not found at %s — using built-in defaults", _CONFIG_PATH)
        return dict(_DEFAULTS)
    try:
        settings = json.loads(_CONFIG_PATH.read_text())
    except (json.JSONDecodeError, OSError) as e:
        logger.warning("Could not read config.json (%s) — using built-in defaults", e)
        return dict(_DEFAULTS)
    return {**_DEFAULTS, **settings}


_settings = _load_settings()

# Secret — always from the environment, never from config.json.
# Get a free key at https://aistudio.google.com/apikey
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Everything else comes from config.json (or the defaults above).
ASSISTANT_NAME = _settings["assistant_name"]
WAKE_WORD = _settings["wake_word"]  # lowercase; what the user says to get the assistant's attention
GEMINI_MODEL = _settings["gemini_model"]
TTS_DRIVER = _settings["tts_driver"]  # pyttsx3 driver: 'nsss' on macOS, 'sapi5' on Windows, 'espeak' on Linux
DOWNLOADS_DIR = os.path.expanduser(_settings["downloads_dir"])
VSCODE_CMD = _settings["vscode_cmd"]  # requires VS Code's `code` CLI to be on PATH
DEFAULT_WEATHER_LOCATION = _settings["default_weather_location"]
MEMORY_MAX_TURNS = _settings["memory_max_turns"]
PARSER_CONFIDENCE_THRESHOLD = _settings["parser_confidence_threshold"]
