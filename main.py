from voice.tts import speak
from voice.speech import listen_for_command
from voice import status
from brain.router import handle_query
from tools import system
from config import WAKE_WORD


def wish_me():
    greeting = system.greet()
    time_msg = system.get_time()
    speak(f"{greeting} {time_msg}. Root at your service. Just say '{WAKE_WORD}' any time you need me.")


def _on_wake():
    status.show("listening", "Yes? Listening for your command...")
    speak("Yes?")


def main():
    wish_me()
    print(f"Listening quietly in the background — say '{WAKE_WORD}' to give a command.")
    while True:
        query = listen_for_command(WAKE_WORD, on_wake=_on_wake)

        if query.lower() in ("quit", "exit", "stop"):
            speak("Goodbye!")
            break

        status.show("thinking", "Thinking...")
        reply = handle_query(query)

        if reply:
            status.show("speaking", "Speaking...")
            print("Root:", reply)
            speak(reply)


if __name__ == "__main__":
    main()
