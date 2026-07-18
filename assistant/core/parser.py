"""Lightweight rule-based intent matcher — the fast path in front of the LLM.

Normalizes phrasing ("Could you open Chrome?", "please launch Chrome") and
matches it against each command module's optional TRIGGERS dict. A confident
match skips the Gemini call entirely — faster, free, and works offline for
common commands. Anything that doesn't match confidently returns None, and
the caller (router.handle_query) falls back to Gemini's tool calling, which
already handles arbitrary phrasing well.
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass

from assistant.commands import discover
from assistant.core.config import PARSER_CONFIDENCE_THRESHOLD

CONFIDENCE_THRESHOLD = PARSER_CONFIDENCE_THRESHOLD

_FILLER_PREFIXES = [
    "could you please ", "could you ", "can you please ", "can you ",
    "would you please ", "would you ", "please ", "hey ", "yo ",
]


@dataclass
class ParsedCommand:
    action: str
    args: dict
    confidence: float


def normalize(text: str) -> str:
    """Lowercase and strip common filler phrasing so 'Could you open Chrome?'
    matches the same trigger as 'open chrome'."""
    normalized = text.strip().lower().rstrip("?!. ")
    changed = True
    while changed:
        changed = False
        for prefix in _FILLER_PREFIXES:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):]
                changed = True
    return normalized.strip()


def _build_trigger_index() -> dict[str, tuple[str, object]]:
    """{trigger phrase: (action_name, module)}, collected from every command
    module's TRIGGERS dict. Modules without TRIGGERS just skip the fast path
    and are only reachable via the LLM — no other file needs to change."""
    index: dict[str, tuple[str, object]] = {}
    for module in discover().values():
        for action, phrases in getattr(module, "TRIGGERS", {}).items():
            for phrase in phrases:
                index[phrase] = (action, module)
    return index


_TRIGGER_INDEX = _build_trigger_index()


def _try_build_args(action: str, module, normalized: str, matched_phrase: str) -> dict | None:
    """Fill the matched action's arguments from whatever text trails the
    trigger phrase — e.g. 'search for cats' with trigger 'search for' becomes
    {'query': 'cats'}. Returns None if a *required* parameter can't be filled
    this way (e.g. git_commit needs both a message and a path), so the caller
    treats that as no match and defers to the LLM instead of calling the
    command with missing arguments.
    """
    schema = next((s for s in getattr(module, "TOOL_SCHEMAS", []) if s["name"] == action), None)
    if not schema:
        return None

    properties = schema.get("parameters", {}).get("properties", {})
    required = set(schema.get("parameters", {}).get("required", []))

    args: dict = {}
    # Only extract trailing text when the trigger phrase is literally present —
    # a fuzzy match (e.g. "explain this code" scored against "explain this file")
    # isn't a real substring, so replace() would be a no-op and leak the whole
    # query into the argument instead of leaving it unfilled.
    if len(properties) == 1 and matched_phrase in normalized:
        param_name = next(iter(properties))
        remainder = normalized.replace(matched_phrase, "", 1).strip(" :,-")
        if remainder:
            args[param_name] = remainder

    if required - args.keys():
        return None
    return args


def _best_candidate(
    candidates: list[tuple[str, str, object, float]], normalized: str
) -> ParsedCommand | None:
    """Try candidates (highest confidence first, longest phrase as tiebreaker)
    until one has all its required arguments satisfiable from the raw text."""
    ranked = sorted(candidates, key=lambda c: (c[3], len(c[0])), reverse=True)
    for phrase, action, module, confidence in ranked:
        args = _try_build_args(action, module, normalized, phrase)
        if args is not None:
            return ParsedCommand(action=action, args=args, confidence=confidence)
    return None


def parse(text: str) -> ParsedCommand | None:
    """Try to confidently match `text` to a known command.

    Returns None if nothing scores above CONFIDENCE_THRESHOLD (or if a match's
    required arguments can't be inferred from the raw text), so the caller
    can fall back to the LLM.
    """
    normalized = normalize(text)
    if not normalized:
        return None

    # 1. Exact substring match — the common case ("open chrome", "search for cats")
    #    and the most confident, since the trigger phrase literally appears.
    exact_matches = [
        (phrase, action, module, 1.0)
        for phrase, (action, module) in _TRIGGER_INDEX.items()
        if phrase in normalized
    ]
    result = _best_candidate(exact_matches, normalized)
    if result:
        return result

    # 2. Fuzzy match — tolerates small speech-recognition slips ("lunch chrome").
    window = normalized[:40]
    fuzzy_candidates = [
        (phrase, action, module, score)
        for phrase, (action, module) in _TRIGGER_INDEX.items()
        for score in [difflib.SequenceMatcher(None, window, phrase).ratio()]
        if score >= CONFIDENCE_THRESHOLD
    ]
    return _best_candidate(fuzzy_candidates, normalized)
