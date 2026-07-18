"""Open URLs and YouTube in the default browser."""
import webbrowser

TOOL_SCHEMAS = [
    {
        "name": "open_chrome",
        "description": "Open a URL in the default browser.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "URL to open"}},
        },
    },
    {
        "name": "open_youtube",
        "description": "Open YouTube, optionally searching for something.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to search for"}},
        },
    },
]

TRIGGERS = {
    "open_chrome": ["open chrome", "launch chrome", "start chrome", "open browser", "open the browser"],
    "open_youtube": ["open youtube", "launch youtube", "start youtube"],
}


def open_chrome(url: str = "https://www.google.com") -> str:
    webbrowser.get().open(url)
    return f"Opened {url} in the browser"


def open_youtube(query: str = "") -> str:
    if query:
        webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
    else:
        webbrowser.open("https://www.youtube.com")
    return "Opened YouTube"


def execute(action: str, **kwargs) -> str:
    if action == "open_chrome":
        return open_chrome(kwargs.get("url", "https://www.google.com"))
    if action == "open_youtube":
        return open_youtube(kwargs.get("query", ""))
    raise ValueError(f"browser module cannot handle '{action}'")
