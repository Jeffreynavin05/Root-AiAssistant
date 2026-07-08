"""Simple colored/iconed status lines so you can see what Root is doing at a glance."""

_RESET = "\033[0m"
_COLORS = {
    "idle": "\033[96m",        # cyan
    "listening": "\033[93m",   # yellow
    "recognizing": "\033[95m", # magenta
    "thinking": "\033[92m",    # green
    "speaking": "\033[94m",    # blue
    "error": "\033[91m",       # red
}
_ICONS = {
    "idle": "💤",
    "listening": "🎤",
    "recognizing": "🧠",
    "thinking": "🤔",
    "speaking": "🔊",
    "error": "⚠️ ",
}


def show(state: str, message: str = None):
    color = _COLORS.get(state, "")
    icon = _ICONS.get(state, "")
    text = message or state.capitalize()
    print(f"{color}{icon}  {text}{_RESET}")
