"""Tests for the fast-path NLU matcher (assistant.core.parser)."""
from assistant.core import parser


def test_normalize_strips_filler_phrasing():
    assert parser.normalize("Could you please open Chrome?") == "open chrome"
    assert parser.normalize("Please launch Chrome") == "launch chrome"
    assert parser.normalize("  OPEN CHROME  ") == "open chrome"


def test_normalize_is_idempotent_on_plain_text():
    assert parser.normalize("what time is it") == "what time is it"


def test_matches_simple_command_with_no_arguments():
    result = parser.parse("open chrome")
    assert result is not None
    assert result.action == "open_chrome"
    assert result.args == {}
    assert result.confidence == 1.0


def test_matches_through_filler_phrasing():
    result = parser.parse("could you please launch chrome")
    assert result is not None
    assert result.action == "open_chrome"


def test_extracts_trailing_text_as_the_single_argument():
    result = parser.parse("search for python tutorials")
    assert result is not None
    assert result.action == "google_search"
    assert result.args == {"query": "python tutorials"}


def test_defers_to_llm_when_required_argument_cannot_be_inferred():
    # git_commit requires both "message" and "path" — a bare trigger phrase
    # match can't safely fill "message", so this must NOT fast-match.
    assert parser.parse("commit my changes") is None


def test_defers_to_llm_when_nothing_matches():
    assert parser.parse("tell me a joke about pirates") is None


def test_fuzzy_match_does_not_leak_unmatched_text_into_arguments():
    # Regression test: a fuzzy (non-substring) trigger match must not fall
    # back to treating the whole query as the argument value.
    result = parser.parse("explain this file")
    assert result is None
