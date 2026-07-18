"""Current weather via Open-Meteo — free, no API key, and no third-party
dependency (uses urllib from the standard library)."""
import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from assistant.core.config import DEFAULT_WEATHER_LOCATION

logger = logging.getLogger(__name__)

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
_TIMEOUT_SECONDS = 5

TOOL_SCHEMAS = [
    {
        "name": "get_weather",
        "description": (
            "Get the current weather for a city. If no city is given, uses the "
            "user's configured default location."
        ),
        "parameters": {
            "type": "object",
            "properties": {"location": {"type": "string", "description": "City name, e.g. 'Chicago'"}},
        },
    },
]

TRIGGERS = {
    "get_weather": ["what's the weather", "what is the weather", "how's the weather", "weather today"],
}

# Open-Meteo's WMO weather codes, condensed to short spoken phrases.
_WEATHER_DESCRIPTIONS = {
    0: "clear skies", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy with frost",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow",
    80: "rain showers", 81: "rain showers", 82: "violent rain showers",
    95: "thunderstorms",
}


def _get_json(url: str, params: dict) -> dict:
    query = urllib.parse.urlencode(params)
    with urllib.request.urlopen(f"{url}?{query}", timeout=_TIMEOUT_SECONDS) as response:
        return json.loads(response.read())


def get_weather(location: str = "") -> str:
    city = location or DEFAULT_WEATHER_LOCATION
    try:
        geo = _get_json(_GEOCODE_URL, {"name": city, "count": 1})
        results = geo.get("results")
        if not results:
            return f"I couldn't find a place called {city}."

        place = results[0]
        forecast = _get_json(
            _FORECAST_URL,
            {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current_weather": "true",
                "temperature_unit": "fahrenheit",
            },
        )
        current = forecast["current_weather"]
        condition = _WEATHER_DESCRIPTIONS.get(current["weathercode"], "changing conditions")
        return f"It's currently {current['temperature']:.0f}°F and {condition} in {place['name']}."
    except (urllib.error.URLError, TimeoutError) as e:
        logger.warning("Weather lookup failed for %r: %s", city, e)
        return "I couldn't reach the weather service — check your internet connection."
    except (KeyError, ValueError, json.JSONDecodeError) as e:
        logger.warning("Unexpected weather response for %r: %s", city, e)
        return "I got back something I couldn't understand from the weather service."


def execute(action: str, **kwargs) -> str:
    if action == "get_weather":
        return get_weather(kwargs.get("location", ""))
    raise ValueError(f"weather module cannot handle '{action}'")
