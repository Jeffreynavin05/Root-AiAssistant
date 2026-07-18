"""Routes a query to the right command.

No command-specific logic lives here. Every command module in assistant/commands/
declares its own TOOL_SCHEMAS (what Gemini needs to know to pick it) and an
execute(action, **kwargs) function; _build_registry() below discovers all of them
automatically. Adding a new command is a single new file in commands/ — this
module never needs to change.

dispatch() is the one choke point every command passes through (whether triggered
by the LLM here or by the parser's fast path in assistant.core.parser), so logging,
history, timing, and error handling live there once instead of being duplicated
per command.
"""
import logging
import time

from google import genai
from google.genai import types
from assistant.core.config import GEMINI_API_KEY, GEMINI_MODEL
from assistant.core import ai_client, history, parser
from assistant.core.memory import memory
from assistant.commands import discover

logger = logging.getLogger(__name__)

_client = None  # built lazily — importing this module (e.g. for tests) shouldn't require a valid key


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client

SYSTEM_INSTRUCTION = (
    "You are Root, a desktop voice assistant. Use the available tools "
    "when the user's request matches one of them. If nothing matches, "
    "just answer the question directly and conversationally.\n\n"
    "Your replies are spoken out loud via text-to-speech, so keep them short "
    "and natural — no markdown, no bullet points, no headers. A sentence or "
    "two is usually enough unless the user clearly wants more detail.\n\n"
    "For documents: if the user names a specific file, use load_document first. "
    "If they ask a follow-up like 'summarize it' or 'explain chapter 4' without "
    "naming a file, use ask_about_document — it uses whatever was loaded last."
)


def _build_registry() -> tuple[list[dict], dict[str, object]]:
    """Collect every command module's TOOL_SCHEMAS into one Gemini tool list,
    plus a {tool_name: module} map so dispatch doesn't need per-tool code."""
    tools: list[dict] = []
    registry: dict[str, object] = {}
    for module in discover().values():
        for schema in getattr(module, "TOOL_SCHEMAS", []):
            tools.append(schema)
            registry[schema["name"]] = module
    return tools, registry


TOOLS, _REGISTRY = _build_registry()


def dispatch(action: str, args: dict, *, original_query: str = "") -> str:
    """Run one command through its owning module.

    Logs the attempt, times it, records it to history, and turns any exception
    the command raises (missing file, permission error, bad path, ...) into a
    friendly spoken reply instead of letting it crash the assistant.
    """
    start = time.perf_counter()
    module = _REGISTRY.get(action)

    if not module:
        logger.warning("Unknown action requested: %s", action)
        history.record(original_query or action, action, success=False, duration_ms=0.0)
        return f"I don't know how to do '{action}' yet."

    try:
        reply = module.execute(action, **args)
        success = True
    except Exception:
        logger.exception("Command '%s' failed", action)
        reply = f"Something went wrong while trying to {action.replace('_', ' ')}. Let's try that again."
        success = False

    duration_ms = (time.perf_counter() - start) * 1000
    logger.info("action=%s success=%s duration=%.1fms", action, success, duration_ms)
    history.record(original_query or action, action, success, duration_ms)
    return reply


def handle_query(query: str) -> str:
    """Resolve a query to a reply.

    Tries the fast, deterministic parser first (no network call, no LLM cost).
    Only falls back to Gemini's tool calling when nothing matches confidently —
    that path already understands arbitrary phrasing well. Every turn is kept
    in short-term memory so follow-up commands ("summarize it") have context.
    """
    parsed = parser.parse(query)
    if parsed:
        logger.info(
            "Parser fast-matched %r -> action=%s (confidence=%.2f)", query, parsed.action, parsed.confidence
        )
        reply = dispatch(parsed.action, parsed.args, original_query=query)
    else:
        reply = _handle_query_via_llm(query)

    memory.remember(query, reply)
    return reply


def _handle_query_via_llm(query: str) -> str:
    """Send the query to Gemini with the tool list; run whatever it decides to call."""
    start = time.perf_counter()
    try:
        response = _get_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=query,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                tools=[{"function_declarations": TOOLS}],
            ),
        )
    except Exception as e:
        reply = ai_client.describe_api_error(e)
        duration_ms = (time.perf_counter() - start) * 1000
        history.record(query, "llm_call_failed", success=False, duration_ms=duration_ms)
        return reply

    if response.function_calls:
        results = [
            dispatch(call.name, dict(call.args or {}), original_query=query)
            for call in response.function_calls
        ]
        return "\n".join(str(r) for r in results if r)

    duration_ms = (time.perf_counter() - start) * 1000
    history.record(query, "conversational_reply", success=True, duration_ms=duration_ms)
    return response.text
