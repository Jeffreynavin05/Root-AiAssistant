from pathlib import Path

import pdfplumber
from assistant.core.ai_client import chat
from assistant.core.config import DOWNLOADS_DIR
from assistant.core.memory import memory
from assistant.commands.files import find_latest_pdf

MAX_CHARS = 200000  # matches document.py's cap on the active-document text kept in memory

TOOL_SCHEMAS = [
    {
        "name": "summarize_latest_pdf",
        "description": "Find the most recently downloaded PDF and summarize it.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "define_term",
        "description": "Find and explain the definition of a term or concept within the currently loaded document.",
        "parameters": {
            "type": "object",
            "properties": {"term": {"type": "string", "description": "The word or concept to define"}},
            "required": ["term"],
        },
    },
    {
        "name": "extract_key_points",
        "description": "Extract the key points or takeaways from the currently loaded document.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "generate_quiz",
        "description": "Generate quiz questions based on the currently loaded document, to help study it.",
        "parameters": {"type": "object", "properties": {}},
    },
]

TRIGGERS = {
    "summarize_latest_pdf": ["summarize the latest pdf", "summarize my latest pdf", "summarize the pdf"],
    "extract_key_points": ["extract the key points", "give me the key points", "key points of this document"],
    "generate_quiz": ["quiz me on this", "generate a quiz", "quiz me on this document"],
}


def read_pdf_text(path: str, max_pages: int = 15) -> str:
    text_chunks = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages[:max_pages]:
            text_chunks.append(page.extract_text() or "")
    return "\n".join(text_chunks)


def summarize_pdf(path: str) -> str:
    text = read_pdf_text(path, max_pages=300)
    if not text.strip():
        return "I couldn't extract any text from that PDF — it might be a scanned image."

    # Loading it into memory means follow-ups like "what does chapter 2 say"
    # or "quiz me on this" work without the user naming the file again.
    memory.set("active_document_text", text)
    memory.set("active_document_name", Path(path).name)
    memory.set("active_document_path", path)

    prompt = (
        "Summarize the key points of this document in 5-8 short bullet points, "
        "suitable for reading aloud:\n\n" + text[:8000]
    )
    return chat(prompt)


def summarize_latest_pdf() -> str:
    latest = find_latest_pdf(DOWNLOADS_DIR)
    if not latest:
        return "I couldn't find any PDFs in your Downloads folder."
    return summarize_pdf(latest)


def _active_document_or_none() -> tuple[str, str] | None:
    """Returns (text, name) for the currently loaded document, or None if none is loaded."""
    text = memory.get("active_document_text")
    if not text:
        return None
    return text, memory.get("active_document_name", "the document")


def define_term(term: str) -> str:
    active = _active_document_or_none()
    if not active:
        return "I don't have a document open yet — load one first, then ask me to define something in it."

    text, name = active
    prompt = (
        f"Find and explain the term or concept '{term}' as it's used in the document "
        f"'{name}'. If it isn't defined or discussed in the document, say so honestly "
        f"rather than making something up. Keep the answer to a couple of spoken "
        f"sentences — no markdown.\n\nDocument:\n{text[:MAX_CHARS]}"
    )
    return chat(prompt)


def extract_key_points() -> str:
    active = _active_document_or_none()
    if not active:
        return "I don't have a document open yet — load one first, then ask for its key points."

    text, name = active
    prompt = (
        f"List the key points and main takeaways from the document '{name}' in 5-8 "
        f"short, spoken-friendly sentences — no markdown, no bullet characters, just "
        f"say them naturally as a list of ideas.\n\nDocument:\n{text[:MAX_CHARS]}"
    )
    return chat(prompt)


def generate_quiz(num_questions: int = 5) -> str:
    active = _active_document_or_none()
    if not active:
        return "I don't have a document open yet — load one first, then ask me to quiz you on it."

    text, name = active
    prompt = (
        f"Write {num_questions} short quiz questions (no answers) based on the document "
        f"'{name}', to help someone study it. Ask them one at a time in a natural, "
        f"spoken style — no markdown, no numbered list formatting, just say them as a "
        f"sequence of questions.\n\nDocument:\n{text[:MAX_CHARS]}"
    )
    return chat(prompt)


def execute(action: str, **kwargs) -> str:
    if action == "summarize_latest_pdf":
        return summarize_latest_pdf()
    if action == "define_term":
        return define_term(kwargs["term"])
    if action == "extract_key_points":
        return extract_key_points()
    if action == "generate_quiz":
        return generate_quiz()
    raise ValueError(f"pdf module cannot handle '{action}'")
