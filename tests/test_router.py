"""Tests for the command registry and dispatch (assistant.core.router).

Uses fake command modules instead of the real ones so these tests don't need
network access or a Gemini API key — dispatch()'s job (lookup, timing,
history, catching exceptions) is independent of what any particular command
actually does.
"""
import types

import pytest

from assistant.core import history, router


class _FakeModule:
    """Minimal stand-in for a commands/*.py module."""

    def __init__(self, *, should_raise: bool = False):
        self.should_raise = should_raise
        self.calls: list[tuple[str, dict]] = []

    def execute(self, action: str, **kwargs) -> str:
        self.calls.append((action, kwargs))
        if self.should_raise:
            raise RuntimeError("boom")
        return f"did {action} with {kwargs}"


@pytest.fixture(autouse=True)
def isolated_history(tmp_path, monkeypatch):
    """Redirect history writes to a scratch file so tests don't touch logs/history.json."""
    monkeypatch.setattr(history, "HISTORY_DIR", tmp_path)
    monkeypatch.setattr(history, "HISTORY_FILE", tmp_path / "history.json")
    yield


def test_dispatch_calls_the_owning_module(monkeypatch):
    fake = _FakeModule()
    monkeypatch.setitem(router._REGISTRY, "fake_action", fake)

    reply = router.dispatch("fake_action", {"x": 1}, original_query="do the fake action")

    assert reply == "did fake_action with {'x': 1}"
    assert fake.calls == [("fake_action", {"x": 1})]


def test_dispatch_returns_friendly_message_for_unknown_action():
    reply = router.dispatch("totally_made_up_action", {}, original_query="do something impossible")
    assert "totally_made_up_action" in reply
    assert "don't know how" in reply


def test_dispatch_catches_command_exceptions_instead_of_crashing(monkeypatch):
    fake = _FakeModule(should_raise=True)
    monkeypatch.setitem(router._REGISTRY, "fake_action", fake)

    reply = router.dispatch("fake_action", {}, original_query="do the fake action")

    assert "went wrong" in reply.lower()


def test_dispatch_records_history_entry(monkeypatch):
    fake = _FakeModule()
    monkeypatch.setitem(router._REGISTRY, "fake_action", fake)

    router.dispatch("fake_action", {}, original_query="do the fake action")

    entries = history.recent(1)
    assert len(entries) == 1
    assert entries[0]["action"] == "fake_action"
    assert entries[0]["command"] == "do the fake action"
    assert entries[0]["success"] is True


def test_dispatch_records_failure_in_history(monkeypatch):
    fake = _FakeModule(should_raise=True)
    monkeypatch.setitem(router._REGISTRY, "fake_action", fake)

    router.dispatch("fake_action", {}, original_query="do the fake action")

    entries = history.recent(1)
    assert entries[0]["success"] is False


def test_real_registry_has_every_command_module_registered():
    # Sanity check that auto-discovery actually found the real commands —
    # this is what "adding a command needs only one new file" depends on.
    assert "open_chrome" in router._REGISTRY
    assert "get_time" in router._REGISTRY
    assert isinstance(router._REGISTRY["open_chrome"], types.ModuleType)
