from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path

TOOL_SCHEMAS = [
    {
        "name": "open_folder",
        "description": "Open a folder in the OS file explorer.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
]

TRIGGERS = {
    "open_folder": ["open folder", "open the folder"],
}

# Folders searched, in order, when given just a filename instead of a full path —
# makes voice commands like "load report.pdf" or "find my resume" work without
# saying the full path. Shared by document.py, ai.py, and search.py.
SEARCH_DIRS = ["~/Desktop", "~/Downloads", "~/Documents", "~"]


def open_folder(path: str) -> str:
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        return f"I couldn't find a folder at {path} — double-check the path."

    system = platform.system()
    try:
        if system == "Darwin":
            subprocess.run(["open", path], check=True)
        elif system == "Windows":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            subprocess.run(["xdg-open", path], check=True)
    except PermissionError:
        return f"I don't have permission to open {path}."
    except (subprocess.CalledProcessError, OSError) as e:
        return f"I couldn't open {path}: {e}"

    return f"Opened folder {path}"


def find_latest_pdf(folder: str) -> str | None:
    folder_path = Path(os.path.expanduser(folder))
    if not folder_path.exists():
        return None
    pdfs = sorted(folder_path.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
    return str(pdfs[0]) if pdfs else None


def find_files(pattern: str, folder: str) -> list[str]:
    folder_path = Path(os.path.expanduser(folder))
    return [str(p) for p in folder_path.rglob(pattern)]


def resolve_path(path: str) -> str | None:
    """Resolve a bare filename (or full path) by searching SEARCH_DIRS in order."""
    expanded = os.path.expanduser(path)
    if os.path.exists(expanded):
        return expanded

    filename = Path(path).name
    for d in SEARCH_DIRS:
        folder = Path(os.path.expanduser(d))
        if not folder.exists():
            continue
        matches = list(folder.glob(filename))
        if matches:
            return str(matches[0])
    return None


def execute(action: str, **kwargs) -> str:
    if action == "open_folder":
        return open_folder(kwargs["path"])
    raise ValueError(f"files module cannot handle '{action}'")
