import subprocess


def git_commit(message: str, path: str = ".") -> str:
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    result = subprocess.run(
        ["git", "commit", "-m", message], cwd=path, capture_output=True, text=True
    )
    return result.stdout.strip() or result.stderr.strip()
