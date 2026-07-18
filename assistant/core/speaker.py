import pyttsx3
from assistant.core.config import TTS_DRIVER

_engine = pyttsx3.init(TTS_DRIVER)


def speak(*texts):
    """Queue one or more strings and speak them immediately."""
    for text in texts:
        _engine.say(str(text))
    _engine.runAndWait()
