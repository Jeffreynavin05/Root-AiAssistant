"""Tests for short-term context memory (assistant.core.memory)."""
from assistant.core.memory import Memory


def test_remember_and_recent_preserve_order():
    memory = Memory(max_turns=5)
    memory.remember("open chrome", "Opened chrome")
    memory.remember("what time is it", "It's noon")

    turns = memory.recent()
    assert [t.query for t in turns] == ["open chrome", "what time is it"]
    assert [t.reply for t in turns] == ["Opened chrome", "It's noon"]


def test_recent_n_returns_only_the_last_n():
    memory = Memory(max_turns=10)
    for i in range(5):
        memory.remember(f"query {i}", f"reply {i}")

    last_two = memory.recent(2)
    assert [t.query for t in last_two] == ["query 3", "query 4"]


def test_oldest_turns_are_evicted_beyond_max_turns():
    memory = Memory(max_turns=2)
    memory.remember("first", "r1")
    memory.remember("second", "r2")
    memory.remember("third", "r3")

    turns = memory.recent()
    assert [t.query for t in turns] == ["second", "third"]


def test_slots_get_set_and_default():
    memory = Memory()
    assert memory.get("active_document_name") is None
    assert memory.get("active_document_name", "none loaded") == "none loaded"

    memory.set("active_document_name", "resume.pdf")
    assert memory.get("active_document_name") == "resume.pdf"


def test_clear_empties_both_turns_and_slots():
    memory = Memory()
    memory.remember("q", "r")
    memory.set("key", "value")

    memory.clear()

    assert memory.recent() == []
    assert memory.get("key") is None
