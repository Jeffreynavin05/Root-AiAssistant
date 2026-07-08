import os
from dotenv import load_dotenv

load_dotenv()  # reads the .env file in this folder and loads it into the environment

# Get a free key at https://aistudio.google.com/apikey
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-2.5-flash-lite"  # higher free-tier daily quota than regular flash
# If you want stronger reasoning/tool-picking and have more quota headroom, try
# "gemini-2.5-flash" instead — better quality, but a lower daily request limit.

DOWNLOADS_DIR = os.path.expanduser("~/Downloads")
VSCODE_CMD = "code"  # requires VS Code's `code` CLI to be on PATH
ASSISTANT_NAME = "Root"
WAKE_WORD = "root"  # lowercase; what the user says to get Root's attention

# pyttsx3 driver: 'nsss' on macOS, 'sapi5' on Windows, 'espeak' on Linux.
TTS_DRIVER = "nsss"
