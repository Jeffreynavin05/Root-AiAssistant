"""Web search and local file search.

Local search is deliberately lightweight (stdlib difflib + token overlap, no
embeddings/vector index) — it scores filenames against the query so "find my
resume" or "find my networking assignment" work without needing the exact
filename, while staying fast and fully offline.
"""
from __future__ import annotations

import difflib
import os
import re
import time
import webbrowser
from pathlib import Path

# Deliberately narrower than files.SEARCH_DIRS: that list includes the home
# folder ("~") for a cheap single-level glob(exact_filename). Walking "~"
# recursively is a different story — it can wander into huge or
# network-backed folders (cloud-sync placeholders, Library caches) and hang
# a voice command for minutes. Fuzzy search stays scoped to the folders a
# user's own documents actually live in.
FILE_SEARCH_DIRS = ["~/Desktop", "~/Downloads", "~/Documents"]

MAX_DEPTH = 3             # folder levels to scan under each search dir
MAX_CANDIDATES = 5000     # safety cap so a huge folder can't hang a voice command
TIME_BUDGET_SECONDS = 3.0  # hard cutoff regardless of the above, for safety
SCORE_THRESHOLD = 0.5
FUZZY_FALLBACK_THRESHOLD = 0.8  # catches real typos (0.83+) without unrelated words like "reinforcement"/"requirements" (0.72)
TOP_MATCHES = 3

_IGNORED_DIR_NAMES = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".cache",
    "Library", "Applications", "Pictures", "Movies", "Music", "Public", ".Trash",
}

TOOL_SCHEMAS = [
    {
        "name": "google_search",
        "description": "Search Google for a query.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "find_file",
        "description": (
            "Find a file on the user's computer by approximate name or description — "
            "e.g. 'find my resume' or 'find my networking assignment'. Searches Desktop, "
            "Downloads, Documents, and the home folder; doesn't require the exact filename."
        ),
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to look for, in the user's own words"}},
            "required": ["query"],
        },
    },
]

TRIGGERS = {
    "google_search": ["search google for", "google search", "search for", "look up"],
    "find_file": ["find my", "find the file", "search my files for", "look for a file called"],
}


def google_search(query: str) -> str:
    webbrowser.open(f"https://www.google.com/search?q={query}")
    return f"Searched Google for {query}"


def _iter_candidate_files():
    deadline = time.monotonic() + TIME_BUDGET_SECONDS
    count = 0
    for base in FILE_SEARCH_DIRS:
        base_path = Path(os.path.expanduser(base))
        if not base_path.exists():
            continue

        base_depth = len(base_path.parts)
        for root, dirs, files in os.walk(base_path):
            if time.monotonic() >= deadline:
                return
            dirs[:] = [d for d in dirs if d not in _IGNORED_DIR_NAMES and not d.startswith(".")]
            if len(Path(root).parts) - base_depth >= MAX_DEPTH:
                dirs[:] = []
            for name in files:
                yield Path(root) / name
                count += 1
                if count >= MAX_CANDIDATES:
                    return


def _score(query: str, filename: str) -> float:
    """Fraction of the query's words that appear (as substrings) in the
    filename — e.g. 'job description' scores 1.0 against
    'JobDescriptionAIEngineer.pdf' even though the filename has no spaces to
    split on.

    Falls back to fuzzy character similarity only for single-word queries
    with zero substring match, to catch typos ('reusme' -> 'resume.pdf').
    Multi-word queries skip the fuzzy fallback entirely: comparing a whole
    phrase's characters against a short filename is too easily coincidental
    (e.g. 'job description' vs 'decryption.c' scores 0.67 despite having
    nothing to do with each other) once no actual word matches.
    """
    query_tokens = [t for t in re.split(r"[\s_\-]+", query.lower()) if t]
    if not query_tokens:
        return 0.0

    stem = Path(filename).stem.lower()
    matched = sum(1 for token in query_tokens if token in stem)
    if matched:
        return matched / len(query_tokens)

    if len(query_tokens) == 1:
        fuzzy = difflib.SequenceMatcher(None, query_tokens[0], stem).ratio()
        if fuzzy >= FUZZY_FALLBACK_THRESHOLD:
            return fuzzy

    return 0.0


def find_file(query: str) -> str:
    scored = [(f, _score(query, f.name)) for f in _iter_candidate_files()]
    matches = sorted((pair for pair in scored if pair[1] >= SCORE_THRESHOLD), key=lambda p: p[1], reverse=True)
    top = [f for f, _ in matches[:TOP_MATCHES]]

    if not top:
        return f"I couldn't find anything matching '{query}' in your Desktop, Downloads, or Documents folders."
    if len(top) == 1:
        return f"I found {top[0].name} in {top[0].parent}."

    described = "; ".join(f"{f.name} in {f.parent.name}" for f in top)
    return f"I found a few possible matches: {described}."


def execute(action: str, **kwargs) -> str:
    if action == "google_search":
        return google_search(kwargs["query"])
    if action == "find_file":
        return find_file(kwargs["query"])
    raise ValueError(f"search module cannot handle '{action}'")
