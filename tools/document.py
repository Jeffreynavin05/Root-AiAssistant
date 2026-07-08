import os
from pathlib import Path
from brain.llm import chat
from tools.pdf import read_pdf_text

# Kept in memory for the life of the process so follow-up questions
# ("summarize it", "explain chapter 4") don't need the path repeated.
_active_document_text: str | None = None
_active_document_name: str | None = None

# Folders searched, in order, when given just a filename instead of a full path —
# makes voice commands like "load report.pdf" work without saying the full path.
_SEARCH_DIRS = ["~/Desktop", "~/Downloads", "~/Documents", "~"]


def _resolve_path(path: str) -> str | None:
    expanded = os.path.expanduser(path)
    if os.path.exists(expanded):
        return expanded

    filename = Path(path).name
    for d in _SEARCH_DIRS:
        folder = Path(os.path.expanduser(d))
        if not folder.exists():
            continue
        matches = list(folder.glob(filename))
        if matches:
            return str(matches[0])
    return None


def load_document(path: str) -> str:
    global _active_document_text, _active_document_name

    resolved = _resolve_path(path)
    if not resolved:
        return (
            f"I couldn't find a file called '{Path(path).name}' on your Desktop, "
            f"Downloads, Documents, or home folder. Try telling me the exact path."
        )

    p = Path(resolved)
    ext = p.suffix.lower()
    if ext == ".pdf":
        text = read_pdf_text(resolved, max_pages=300)
    elif ext in (".txt", ".md"):
        text = p.read_text(errors="ignore")
    else:
        return f"I can't read {ext} files yet — try a PDF, .txt, or .md file."

    if not text.strip():
        return f"I opened {p.name} but couldn't find any readable text in it."

    _active_document_text = text
    _active_document_name = p.name
    return f"Loaded {p.name}. Ask me to summarize it or explain any part of it."


def ask_about_document(question: str) -> str:
    if not _active_document_text:
        return "I don't have a document open yet — tell me which file to load first."

    prompt = (
        f"You are answering questions about a document called '{_active_document_name}'. "
        f"Answer the question below using only this document. If the document has "
        f"numbered chapters/sections and the question references one, find and use that "
        f"specific section.\n\nYour answer will be read aloud by text-to-speech, so keep it "
        f"conversational — no markdown, no bullet points — a short paragraph is usually best "
        f"unless the user clearly wants an exhaustive answer.\n\n"
        f"Question: {question}\n\n"
        f"Document:\n{_active_document_text[:200000]}"
    )
    return chat(prompt)
