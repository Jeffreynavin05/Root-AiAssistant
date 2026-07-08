from google import genai
from google.genai import types, errors
from config import GEMINI_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)


def describe_api_error(e: Exception) -> str:
    """Turn a Gemini API exception into a short, speakable message instead of a crash."""
    if isinstance(e, errors.ClientError) and getattr(e, "code", None) == 429:
        return (
            "I've hit my usage limit with Gemini for now. This resets daily — "
            "try again in a little while."
        )
    return "I ran into a problem talking to the AI just now. Let's try that again."


def chat(prompt: str, system: str = "You are Root, a concise, helpful voice assistant.") -> str:
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system),
        )
        return response.text
    except Exception as e:
        return describe_api_error(e)
