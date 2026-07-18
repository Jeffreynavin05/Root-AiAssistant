import subprocess
from assistant.core.config import VSCODE_CMD

TOOL_SCHEMAS = [
    {
        "name": "open_vscode",
        "description": "Open a folder or file in VS Code.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to open"}},
            "required": ["path"],
        },
    },
]

TRIGGERS = {
    "open_vscode": ["open vscode", "open vs code", "launch vscode", "open in vscode", "open in vs code"],
}


def open_vscode(path: str = ".") -> str:
    try:
        subprocess.Popen([VSCODE_CMD, path])
        return f"Opened {path} in VS Code"
    except FileNotFoundError:
        return "Couldn't find the 'code' command. Make sure VS Code's CLI is on your PATH."


def execute(action: str, **kwargs) -> str:
    if action == "open_vscode":
        return open_vscode(kwargs.get("path", "."))
    raise ValueError(f"vscode module cannot handle '{action}'")
