import logging

import speech_recognition as sr
from assistant.core import status

logger = logging.getLogger(__name__)


def take_command_mic() -> str:
    """Listen on the mic and return recognized text, or 'None' on failure."""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        status.show("listening", "Listening...")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source, duration=0.5)
        audio = r.listen(source)

    try:
        status.show("recognizing", "Recognizing...")
        query = r.recognize_google(audio, language="en-IN")
        status.show("recognizing", f'Heard: "{query}"')
        logger.info("Voice recognized: %r", query)
        return query
    except sr.UnknownValueError:
        status.show("error", "Didn't catch that")
        logger.warning("Speech recognition could not understand audio")
        return "None"
    except sr.RequestError as e:
        status.show("error", "No internet connection for speech recognition")
        logger.warning("Speech recognition service unreachable (missing internet?): %s", e)
        return "None"
    except Exception as e:
        status.show("error", f"Didn't catch that ({e})")
        logger.warning("Unexpected error during speech recognition: %s", e)
        return "None"


def take_command_cmd() -> str:
    """Fallback text input, useful for testing without a mic."""
    return input("Please tell me how I can help you: ")


def listen_for_command(wake_word: str, on_wake=None) -> str:
    """Keep listening until `wake_word` is heard, then return the command that follows.

    Handles two patterns:
      - "Root, open Chrome"       -> returns "open Chrome" immediately
      - "Root" (said alone)       -> calls on_wake() (e.g. a beep/"Yes?"), then
                                     listens again for the actual command
    """
    while True:
        status.show("idle", f"Waiting for '{wake_word}'...")
        text = take_command_mic()
        if text == "None" or not text.strip():
            continue

        lower = text.lower()
        idx = lower.find(wake_word.lower())
        if idx == -1:
            continue  # wake word not heard, ignore and keep listening

        remainder = text[idx + len(wake_word):].strip(" ,.")
        if remainder:
            return remainder

        if on_wake:
            on_wake()
        follow_up = take_command_mic()
        if follow_up != "None" and follow_up.strip():
            return follow_up
