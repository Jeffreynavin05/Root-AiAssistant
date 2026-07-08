from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path


def open_folder(path: str) -> str:
    path = os.path.expanduser(path)
    system = platform.system()
    if system == "Darwin":
        subprocess.run(["open", path])
    elif system == "Windows":
        os.startfile(path)  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", path])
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
