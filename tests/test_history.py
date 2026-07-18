"""Tests for command history persistence (assistant.core.history)."""
import json

import pytest

from assistant.core import history


@pytest.fixture(autouse=True)
def isolated_history_file(tmp_path, monkeypatch):
    """Redirect every test in this file to a scratch history.json."""
    monkeypatch.setattr(history, "HISTORY_DIR", tmp_path)
    monkeypatch.setattr(history, "HISTORY_FILE", tmp_path / "history.json")
    yield


def test_record_creates_file_with_expected_fields():
    history.record("open chrome", "open_chrome", success=True, duration_ms=12.3)

    assert history.HISTORY_FILE.exists()
    entries = json.loads(history.HISTORY_FILE.read_text())
    assert len(entries) == 1

    entry = entries[0]
    assert entry["command"] == "open chrome"
    assert entry["action"] == "open_chrome"
    assert entry["success"] is True
    assert entry["duration_ms"] == 12.3
    assert "timestamp" in entry


def test_record_appends_across_multiple_calls():
    history.record("first command", "action_one", success=True, duration_ms=1.0)
    history.record("second command", "action_two", success=False, duration_ms=2.0)

    entries = json.loads(history.HISTORY_FILE.read_text())
    assert [e["action"] for e in entries] == ["action_one", "action_two"]


def test_recent_returns_last_n_entries():
    for i in range(5):
        history.record(f"command {i}", f"action_{i}", success=True, duration_ms=1.0)

    last_two = history.recent(2)
    assert [e["action"] for e in last_two] == ["action_3", "action_4"]


def test_recent_on_missing_file_returns_empty_list():
    assert history.recent() == []


def test_history_entry_count_is_capped_at_max_entries(monkeypatch):
    monkeypatch.setattr(history, "MAX_ENTRIES", 3)

    for i in range(5):
        history.record(f"command {i}", f"action_{i}", success=True, duration_ms=1.0)

    entries = json.loads(history.HISTORY_FILE.read_text())
    assert len(entries) == 3
    assert [e["action"] for e in entries] == ["action_2", "action_3", "action_4"]
