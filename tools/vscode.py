import subprocess
from config import VSCODE_CMD


def open_vscode(path: str = ".") -> str:
    try:
        subprocess.Popen([VSCODE_CMD, path])
        return f"Opened {path} in VS Code"
    except FileNotFoundError:
        return "Couldn't find the 'code' command. Make sure VS Code's CLI is on your PATH."
