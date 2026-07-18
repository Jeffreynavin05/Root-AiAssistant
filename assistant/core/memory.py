"""Short-term context memory.

Keeps the last few (query, reply) turns, plus named "slots" for whatever a
command wants to remember for later — e.g. document.py stores the currently
loaded document here so a follow-up like "summarize it" or "explain chapter 4"
doesn't need the filename repeated. Replaces the module-level globals that
document.py used to keep this state in, so it's now shared, testable, and
reusable by any command (pdf.py's chat features build on the same slots).
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from assistant.core.config import MEMORY_MAX_TURNS


@dataclass
class Turn:
    query: str
    reply: str


class Memory:
    def __init__(self, max_turns: int = 5):
        self._turns: deque[Turn] = deque(maxlen=max_turns)
        self._slots: dict[str, object] = {}

    def remember(self, query: str, reply: str) -> None:
        """Record one interaction. Oldest turns drop off once max_turns is exceeded."""
        self._turns.append(Turn(query, reply))

    def recent(self, n: int | None = None) -> list[Turn]:
        """Return the last n turns, oldest first. All of them if n is None."""
        turns = list(self._turns)
        return turns[-n:] if n is not None else turns

    def set(self, key: str, value: object) -> None:
        self._slots[key] = value

    def get(self, key: str, default: object = None) -> object:
        return self._slots.get(key, default)

    def clear(self) -> None:
        self._turns.clear()
        self._slots.clear()


# One shared instance for the process's lifetime — every command module
# imports this same object rather than keeping its own private state.
memory = Memory(max_turns=MEMORY_MAX_TURNS)
