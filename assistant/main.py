import logging

from assistant.core.logger import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

from assistant.core.speaker import speak
from assistant.core.listener import listen_for_command
from assistant.core import status
from assistant.core.router import handle_query
from assistant.commands import system
from assistant.core.config import WAKE_WORD


def wish_me():
    greeting = system.greet()
    time_msg = system.get_time()
    speak(f"{greeting} {time_msg}. Root at your service. Just say '{WAKE_WORD}' any time you need me.")


def _on_wake():
    status.show("listening", "Yes? Listening for your command...")
    speak("Yes?")


def main():
    logger.info("Application startup")
    wish_me()
    print(f"Listening quietly in the background — say '{WAKE_WORD}' to give a command.")
    while True:
        try:
            query = listen_for_command(WAKE_WORD, on_wake=_on_wake)

            if query.lower() in ("quit", "exit", "stop"):
                logger.info("Application shutdown (user requested)")
                speak("Goodbye!")
                break

            status.show("thinking", "Thinking...")
            reply = handle_query(query)

            if reply:
                status.show("speaking", "Speaking...")
                print("Root:", reply)
                speak(reply)
        except Exception:
            # A single bad iteration (a flaky mic read, an unexpected API shape, etc.)
            # should never take the whole assistant down.
            logger.exception("Unhandled error in main loop")
            speak("Something went wrong on my end, but I'm still here — go ahead and try again.")


if __name__ == "__main__":
    main()
