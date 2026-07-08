from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL, DOWNLOADS_DIR
from tools import system as sys_tools, browser, vscode, files, pdf, git, vision, document
from brain import llm

client = genai.Client(api_key=GEMINI_API_KEY)

# Each entry tells Gemini what the tool does and what arguments it needs.
# Add a new capability by adding one of these + one branch in _dispatch().
TOOLS = [
    {
        "name": "get_time",
        "description": "Tell the current time.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_date",
        "description": "Tell today's date.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "open_chrome",
        "description": "Open a URL in the default browser.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "URL to open"}},
        },
    },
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
        "name": "open_vscode",
        "description": "Open a folder or file in VS Code.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to open"}},
            "required": ["path"],
        },
    },
    {
        "name": "open_folder",
        "description": "Open a folder in the OS file explorer.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "summarize_latest_pdf",
        "description": "Find the most recently downloaded PDF and summarize it.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "git_commit",
        "description": "Stage and commit all changes in a git repo.",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "path": {"type": "string"},
            },
            "required": ["message"],
        },
    },
    {
        "name": "view_screen",
        "description": (
            "Look at what's currently on the user's screen and answer a question about it, "
            "or describe it if no specific question is asked. Use this whenever the user asks "
            "about 'the screen', 'what I'm looking at', an error message on screen, etc."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "What to look for or answer. Defaults to a general description.",
                }
            },
        },
    },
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


def _dispatch(name: str, args: dict) -> str:
    if name == "get_time":
        return sys_tools.get_time()
    if name == "get_date":
        return sys_tools.get_date()
    if name == "open_chrome":
        return browser.open_chrome(args.get("url", "https://www.google.com"))
    if name == "google_search":
        return browser.google_search(args["query"])
    if name == "open_vscode":
        return vscode.open_vscode(args["path"])
    if name == "open_folder":
        return files.open_folder(args["path"])
    if name == "summarize_latest_pdf":
        latest = files.find_latest_pdf(DOWNLOADS_DIR)
        if not latest:
            return "I couldn't find any PDFs in your Downloads folder."
        return pdf.summarize_pdf(latest)
    if name == "git_commit":
        return git.git_commit(args["message"], args.get("path", "."))
    if name == "view_screen":
        return vision.view_screen(args.get("question"))
    if name == "load_document":
        return document.load_document(args["path"])
    if name == "ask_about_document":
        return document.ask_about_document(args["question"])
    return f"I don't know how to do '{name}' yet."


def handle_query(query: str) -> str:
    """Send the query to Gemini with the tool list; run whatever it decides to call."""
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=query,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are Root, a desktop voice assistant. Use the available tools "
                    "when the user's request matches one of them. If nothing matches, "
                    "just answer the question directly and conversationally.\n\n"
                    "Your replies are spoken out loud via text-to-speech, so keep them short "
                    "and natural — no markdown, no bullet points, no headers. A sentence or "
                    "two is usually enough unless the user clearly wants more detail.\n\n"
                    "For documents: if the user names a specific file, use load_document first. "
                    "If they ask a follow-up like 'summarize it' or 'explain chapter 4' without "
                    "naming a file, use ask_about_document — it uses whatever was loaded last."
                ),
                tools=[{"function_declarations": TOOLS}],
            ),
        )
    except Exception as e:
        return llm.describe_api_error(e)

    if response.function_calls:
        results = []
        for call in response.function_calls:
            results.append(_dispatch(call.name, dict(call.args or {})))
        return "\n".join(str(r) for r in results if r)

    return response.text
