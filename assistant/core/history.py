"""Persists every executed command to logs/history.json for auditing/debugging."""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

HISTORY_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
HISTORY_FILE = HISTORY_DIR / "history.json"

MAX_ENTRIES = 500  # keep the file from growing unbounded over a long-running session


def record(command: str, action: str, success: bool, duration_ms: float) -> None:
    """Append one entry to logs/history.json."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "command": command,
        "action": action,
        "success": success,
        "duration_ms": round(duration_ms, 1),
    }

    HISTORY_DIR.mkdir(exist_ok=True)
    entries = _load()
    entries.append(entry)
    entries = entries[-MAX_ENTRIES:]

    try:
        HISTORY_FILE.write_text(json.dumps(entries, indent=2))
    except OSError as e:
        logger.warning("Could not write command history: %s", e)


def _load() -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text())
    except (json.JSONDecodeError, OSError) as e:
        logger.warning("Could not read existing command history, starting fresh: %s", e)
        return []


def recent(n: int = 10) -> list[dict]:
    """Return the last n recorded commands, oldest first."""
    return _load()[-n:]
