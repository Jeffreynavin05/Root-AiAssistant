import webbrowser


def open_chrome(url: str = "https://www.google.com") -> str:
    webbrowser.get().open(url)
    return f"Opened {url} in the browser"


def google_search(query: str) -> str:
    webbrowser.open(f"https://www.google.com/search?q={query}")
    return f"Searched Google for {query}"


def open_youtube(query: str = "") -> str:
    if query:
        webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
    else:
        webbrowser.open("https://www.youtube.com")
    return "Opened YouTube"
