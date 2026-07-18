# Root — AI Desktop Assistant

Root is a local, voice-controlled desktop assistant written in Python. It listens
for a wake word, resolves your request either through a fast rule-based matcher or
Google's Gemini (for anything the matcher doesn't confidently recognize), and
responds with speech, on-screen status, structured logs, and a persisted command
history.

This project started as a simple voice assistant and was refactored into a
modular, testable, production-inspired codebase — the kind of structure you'd
expect in a small internal tool at a real engineering org, not a single script.

## Features

- **Wake-word voice interaction** — speech-to-text via the mic, text-to-speech replies
- **Two-layer natural language understanding** — a fast, free, offline rule-based
  matcher for common phrasings, falling back to Gemini's tool-calling for anything
  more open-ended
- **12 command modules, auto-discovered** — browser, web/file search, files, git,
  PDFs, documents, system info, weather, VS Code, screen vision, and an AI code
  assistant
- **Short-term context memory** — follow-ups like "summarize it" or "quiz me on
  this" work without repeating the filename
- **Command history** — every command is logged to `logs/history.json` with a
  timestamp, action, success/failure, and execution time
- **Structured logging** — `logs/app.log` captures startup, recognized speech,
  commands executed, warnings, and errors
- **Graceful error handling everywhere** — missing files, no internet, API
  failures, and permission errors get a friendly spoken reply, never a crash
- **JSON-driven configuration** — voice, wake word, default folders, and model
  settings live in `assistant/config.json`; secrets stay in `.env`
- **Unit tests** — 33 pytest tests covering the parser, router, memory, history,
  and file search

## Architecture

Root is built around one idea: **command modules are self-contained and
self-describing, and nothing else needs to know they exist.**

```
 voice input
     │
     ▼
┌─────────────┐      confident match      ┌──────────────┐
│   parser    │ ────────────────────────▶ │              │
│ (fast path) │                           │    router    │──▶ command module
└─────────────┘                           │  (dispatch)  │      .execute()
     │ no match                           │              │
     ▼                                    └──────────────┘
┌─────────────┐        tool call                  ▲
│   Gemini    │ ──────────────────────────────────┘
│ (LLM path)  │
└─────────────┘
```

Every module in `assistant/commands/` declares:

- `TOOL_SCHEMAS` — what the command is called and what arguments it needs
  (used both to build Gemini's tool list and, optionally, `TRIGGERS` for the
  fast path)
- `execute(action, **kwargs)` — runs one of that module's actions

`assistant/commands/__init__.py` auto-discovers every module in the package at
startup (`pkgutil.iter_modules`). `assistant/core/router.py` collects their
schemas into one Gemini tool list and one dispatch table — **adding a new
command means writing one new file, not editing the router.**

`router.dispatch()` is the single choke point every command passes through
(whether triggered by the parser or the LLM), so logging, history, timing, and
error handling live there once instead of being duplicated per command.

## Folder Structure

```
Root/
├── assistant/
│   ├── main.py                # entry point — wake-word loop
│   ├── config.json            # non-secret settings (voice, wake word, model, ...)
│   ├── commands/               # one file per capability
│   │   ├── ai.py               # explain / optimize / review / summarize code
│   │   ├── browser.py          # open Chrome, open YouTube
│   │   ├── document.py         # load a document, ask questions about it
│   │   ├── files.py            # open folders, resolve bare filenames
│   │   ├── git.py              # stage + commit
│   │   ├── pdf.py              # summarize, define terms, key points, quizzes
│   │   ├── search.py           # Google search, fuzzy local file search
│   │   ├── system.py           # time, date, greeting
│   │   ├── vision.py           # describe what's on screen
│   │   ├── vscode.py           # open a folder/file in VS Code
│   │   └── weather.py          # current weather (Open-Meteo, no API key)
│   └── core/
│       ├── ai_client.py        # LLM access — provider seam for swapping models later
│       ├── config.py           # loads config.json + .env
│       ├── history.py          # writes logs/history.json
│       ├── listener.py         # mic capture + wake-word loop
│       ├── logger.py           # logging setup — logs/app.log
│       ├── memory.py           # short-term context memory
│       ├── parser.py           # fast rule-based intent matcher
│       ├── router.py           # command registry + dispatch
│       ├── speaker.py          # text-to-speech
│       └── status.py           # console status feedback
├── tests/                       # pytest suite
├── logs/                        # app.log, history.json (gitignored, created at runtime)
├── .env                         # secrets (GEMINI_API_KEY) — gitignored
├── pyproject.toml
├── requirements.txt
└── README.md
```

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
   Then edit `.env` and set `GEMINI_API_KEY` (a free key is available at
   https://aistudio.google.com/apikey).
5. Adjust non-secret settings (wake word, voice, default weather city, ...) in
   `assistant/config.json` if you want something other than the defaults.

macOS users may need PortAudio installed for the `pyaudio` dependency
(`brew install portaudio`).

## Usage

Start the assistant with:

```bash
python3 -m assistant.main
```

Say the wake word (`root` by default) to give a command, e.g.:

> "Root, open Chrome"
> "Root" → *(pause)* → "what's the weather in Chicago"

Say `quit`, `exit`, or `stop` to shut it down.

### Running the tests

```bash
pip install -r requirements.txt   # includes pytest
pytest
```

## Supported Commands

| Category | Example things you can say |
|---|---|
| Browser | "open chrome", "launch chrome", "open youtube" |
| Search | "search for python tutorials", "find my resume", "find my networking assignment" |
| Files | "open folder ~/Desktop" |
| Git | "commit my changes" |
| PDFs & documents | "load report.pdf", "summarize it", "define osmosis", "give me the key points", "quiz me on this" |
| AI code assistant | "explain this file: main.py", "review this file: router.py", "optimize this code" |
| System | "what time is it", "what's today's date" |
| Weather | "what's the weather", "what's the weather in Tokyo" |
| Screen | "what's on my screen", "what does this error mean" |
| VS Code | "open vscode ~/projects/my-app" |

Root also understands paraphrasing for anything not covered by the fast rule-based
matcher above — "could you please open Chrome" and "open Chrome" resolve to the
same command either way, and genuinely open-ended requests fall through to Gemini.

## Screenshots

*(placeholder — add a terminal screenshot showing the colored status output, and
a screenshot of a sample voice interaction)*

`docs/screenshot-status.png`
`docs/screenshot-interaction.png`

## Future Improvements

- **Real embeddings-based file search** — the current fuzzy matcher (stdlib
  `difflib` + token overlap) is fast and dependency-free, but a Gemini
  embeddings index would understand meaning, not just wording
  ("find my thesis" → a file literally named `dissertation_final.docx`)
- **"Open the first search result"** — not currently wired up; `webbrowser.open`
  on a search URL doesn't return structured results, so this would need a real
  search API (e.g. Google Custom Search) rather than just opening a search URL
- **A second LLM provider** — `AIProvider` in `assistant/core/ai_client.py` is
  already a seam for this; adding an OpenAI/local-model provider is one new
  class, not a rewrite
- **Offline wake-word detection** — swap the always-listening cloud speech
  recognizer for an on-device wake-word model (e.g. Porcupine) for lower
  latency and better privacy
- **Packaging** — ship as a proper `.app`/installer with a menu-bar icon
  instead of a terminal process
