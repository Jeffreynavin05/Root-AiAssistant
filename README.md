# Root

Root is a local voice-controlled assistant written in Python. It listens for a wake word, sends your request to Gemini, and responds with speech and on-screen status updates.

## Features

- Wake-word activation with speech recognition
- Text-to-speech responses
- Browser, file, document, PDF, Git, and VS Code helper tools
- Configurable Gemini model settings through environment variables

## Requirements

- Python 3.10+
- A Gemini API key from Google AI Studio
- macOS users may need PortAudio installed for the `pyaudio` dependency

## Installation

1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd Root
   ```
2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy the example environment file and add your API key:
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and set `GEMINI_API_KEY`.

## Running

Start the assistant with:

```bash
python3 main.py
```

Say the wake word `root` to begin interacting.

## Project Structure

- `main.py` – entry point for the application
- `config.py` – environment-driven configuration
- `brain/` – routing and LLM integration
- `tools/` – file, browser, Git, PDF, and system helpers
- `voice/` – speech recognition, status updates, and text-to-speech

## Notes

- The assistant uses the `code` CLI for VS Code actions, so the Visual Studio Code command line tool should be available on your `PATH`.
- The default wake word is `root`, and it can be changed in `config.py`.
# Root-AiAssistant
