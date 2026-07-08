import datetime


def get_time() -> str:
    now = datetime.datetime.now().strftime("%I:%M %p")
    return f"The current time is {now}"


def get_date() -> str:
    now = datetime.datetime.now()
    return f"Today is {now.strftime('%B %d, %Y')}"


def greet() -> str:
    hour = datetime.datetime.now().hour
    if 6 <= hour < 12:
        return "Good morning!"
    elif 12 <= hour < 18:
        return "Good afternoon!"
    elif 18 <= hour < 24:
        return "Good evening!"
    else:
        return "You're up late — good night!"
