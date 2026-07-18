"""AI-powered code assistant — explain, optimize, review, or summarize a
source file, using the same LLM every other command uses (assistant.core.ai_client),
so swapping providers later covers this too.
"""
from pathlib import Path

from assistant.core.ai_client import chat
from assistant.commands.files import resolve_path

MAX_CHARS = 20000  # keep prompts within a reasonable size/cost

TOOL_SCHEMAS = [
    {
        "name": "explain_code",
        "description": "Explain what a source code file or function does, in plain language.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path or filename of the code file"}},
            "required": ["path"],
        },
    },
    {
        "name": "optimize_code",
        "description": "Suggest performance or readability optimizations for a source code file.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path or filename of the code file"}},
            "required": ["path"],
        },
    },
    {
        "name": "review_code",
        "description": "Do a code review of a source file — bugs, style issues, risks.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path or filename of the code file"}},
            "required": ["path"],
        },
    },
    {
        "name": "summarize_code",
        "description": "Give a short, high-level summary of what a source code file contains.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path or filename of the code file"}},
            "required": ["path"],
        },
    },
]

TRIGGERS = {
    "explain_code": ["explain this file", "explain this code", "explain the file"],
    "optimize_code": ["optimize this code", "optimize this file"],
    "review_code": ["review this file", "review this code"],
    "summarize_code": ["summarize this code", "summarize this file"],
}

_PROMPTS = {
    "explain_code": (
        "Explain what this code does in plain, spoken language. Cover the overall "
        "purpose first, then walk through the key parts. No markdown, no code "
        "blocks — this will be read aloud."
    ),
    "optimize_code": (
        "Suggest concrete ways to optimize this code for performance and/or "
        "readability. Be specific about what to change and why. No markdown."
    ),
    "review_code": (
        "Review this code like a senior engineer doing a code review. Point out "
        "bugs, edge cases, style issues, and risks, in order of importance. No markdown."
    ),
    "summarize_code": (
        "Give a short, high-level summary of what this code file contains — its "
        "main responsibility and the key functions/classes in it. No markdown."
    ),
}


def _read_code_file(path: str) -> tuple[str | None, str | None]:
    """Returns (text, error_message) — exactly one of the two is set."""
    resolved = resolve_path(path)
    if not resolved:
        return None, f"I couldn't find a file called '{Path(path).name}'. Try the exact path."

    p = Path(resolved)
    try:
        text = p.read_text(errors="ignore")
    except (OSError, PermissionError) as e:
        return None, f"I couldn't read {p.name}: {e}"

    if not text.strip():
        return None, f"{p.name} looks empty — nothing to work with."

    return text, None


def _run(action: str, path: str) -> str:
    text, error = _read_code_file(path)
    if error:
        return error

    prompt = f"{_PROMPTS[action]}\n\nFile: {Path(path).name}\n\n{text[:MAX_CHARS]}"
    return chat(prompt, system="You are Root, an AI coding assistant giving spoken feedback.")


def execute(action: str, **kwargs) -> str:
    if action in _PROMPTS:
        return _run(action, kwargs["path"])
    raise ValueError(f"ai module cannot handle '{action}'")
