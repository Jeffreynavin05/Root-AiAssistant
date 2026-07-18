from pathlib import Path
from assistant.core.ai_client import chat
from assistant.core.memory import memory
from assistant.commands.pdf import read_pdf_text
from assistant.commands.files import resolve_path

TOOL_SCHEMAS = [
    {
        "name": "load_document",
        "description": (
            "Open a document (PDF, .txt, or .md) so it can be summarized or asked about. "
            "Use this when the user names a specific file to open/read/load. Pass just the "
            "filename if the user didn't give a full path (e.g. 'report.pdf') — it will be "
            "searched for automatically in common folders like Desktop, Downloads, and Documents."
        ),
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Filename or path to the document"}},
            "required": ["path"],
        },
    },
    {
        "name": "ask_about_document",
        "description": (
            "Answer a question about the document that was most recently loaded — e.g. "
            "'summarize it', 'explain chapter 4', 'what does section 2 say about X'. "
            "Only use this after a document has already been loaded."
        ),
        "parameters": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"],
        },
    },
]


def load_document(path: str) -> str:
    resolved = resolve_path(path)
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

    memory.set("active_document_text", text)
    memory.set("active_document_name", p.name)
    memory.set("active_document_path", resolved)
    return f"Loaded {p.name}. Ask me to summarize it or explain any part of it."


def ask_about_document(question: str) -> str:
    text = memory.get("active_document_text")
    if not text:
        return "I don't have a document open yet — tell me which file to load first."

    name = memory.get("active_document_name")
    prompt = (
        f"You are answering questions about a document called '{name}'. "
        f"Answer the question below using only this document. If the document has "
        f"numbered chapters/sections and the question references one, find and use that "
        f"specific section.\n\nYour answer will be read aloud by text-to-speech, so keep it "
        f"conversational — no markdown, no bullet points — a short paragraph is usually best "
        f"unless the user clearly wants an exhaustive answer.\n\n"
        f"Question: {question}\n\n"
        f"Document:\n{text[:200000]}"
    )
    return chat(prompt)


def execute(action: str, **kwargs) -> str:
    if action == "load_document":
        return load_document(kwargs["path"])
    if action == "ask_about_document":
        return ask_about_document(kwargs["question"])
    raise ValueError(f"document module cannot handle '{action}'")
