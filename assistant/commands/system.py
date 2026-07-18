import datetime

TOOL_SCHEMAS = [
    {
        "name": "get_time",
        "description": "Tell the current time.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_date",
        "description": "Tell today's date.",
        "parameters": {"type": "object", "properties": {}},
    },
]

TRIGGERS = {
    "get_time": ["what time is it", "what's the time", "tell me the time"],
    "get_date": ["what's the date", "what date is it", "what is today's date", "tell me the date"],
}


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


def execute(action: str, **kwargs) -> str:
    if action == "get_time":
        return get_time()
    if action == "get_date":
        return get_date()
    raise ValueError(f"system module cannot handle '{action}'")
