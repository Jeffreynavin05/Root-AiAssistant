import os
import subprocess

TOOL_SCHEMAS = [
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
]

TRIGGERS = {
    "git_commit": ["commit my changes", "git commit", "commit this"],
}


def git_commit(message: str, path: str = ".") -> str:
    if not os.path.isdir(path):
        return f"{path} doesn't look like a folder I can find."

    try:
        subprocess.run(["git", "add", "."], cwd=path, check=True, capture_output=True, text=True)
    except FileNotFoundError:
        return "I couldn't find git — make sure it's installed and on your PATH."
    except subprocess.CalledProcessError:
        return f"{path} doesn't look like a git repository, or git couldn't stage the changes."

    result = subprocess.run(
        ["git", "commit", "-m", message], cwd=path, capture_output=True, text=True
    )
    return result.stdout.strip() or result.stderr.strip() or "Nothing to commit."


def execute(action: str, **kwargs) -> str:
    if action == "git_commit":
        return git_commit(kwargs["message"], kwargs.get("path", "."))
    raise ValueError(f"git module cannot handle '{action}'")
