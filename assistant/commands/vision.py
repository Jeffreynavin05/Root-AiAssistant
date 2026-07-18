import io
from google import genai
from google.genai import types
from assistant.core.config import GEMINI_API_KEY, GEMINI_MODEL
from assistant.core.ai_client import describe_api_error

_client = None  # built lazily — importing this module (e.g. for tests) shouldn't require a valid key


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


TOOL_SCHEMAS = [
    {
        "name": "view_screen",
        "description": (
            "Look at what's currently on the user's screen and answer a question about it, "
            "or describe it if no specific question is asked. Use this whenever the user asks "
            "about 'the screen', 'what I'm looking at', an error message on screen, etc."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "What to look for or answer. Defaults to a general description.",
                }
            },
        },
    },
]


def _capture_screenshot_bytes() -> bytes:
    import pyautogui  # imported lazily so the rest of the app works without it installed
    img = pyautogui.screenshot()
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def view_screen(question: str = None) -> str:
    """Take a fresh screenshot and answer a question about it (or describe it by default).

    Called fresh each time, so follow-up questions ("what does that error mean?")
    naturally re-check the current screen rather than relying on a stale cached image.
    """
    if not question:
        question = "What's the main thing on the screen right now?"

    image_bytes = _capture_screenshot_bytes()
    try:
        response = _get_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                question,
            ],
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are a voice assistant describing a screenshot out loud. Answer in "
                    "2-3 short, natural spoken sentences — no markdown, no bullet lists, no "
                    "exhaustive element-by-element breakdown. Focus only on what's relevant "
                    "to the question. Only go into more detail if the user explicitly asks "
                    "for it (e.g. 'describe everything' or 'give me the full details')."
                ),
            ),
        )
        return response.text
    except Exception as e:
        return describe_api_error(e)


def execute(action: str, **kwargs) -> str:
    if action == "view_screen":
        return view_screen(kwargs.get("question"))
    raise ValueError(f"vision module cannot handle '{action}'")
