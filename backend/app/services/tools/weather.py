from __future__ import annotations

import re
from typing import Optional

import httpx

from app.services.tools.types import ToolResult


# Matches: "weather in Paris", "forecast for New York", "weather paris"
_WEATHER_RE = re.compile(
    r"\b(?:weather|forecast)\b(?:\s+(?:in|for))?\s+(?P<loc>[A-Za-z][A-Za-z\s\-\.,']{1,80})",
    re.IGNORECASE,
)


def weather_tool(user_text: str) -> Optional[ToolResult]:
    """Public weather lookup via Open-Meteo (no API key).

    This tool is intentionally best-effort:
    - If no weather intent is detected, returns None (tool not used)
    - If a location is detected but the API fails, returns a ToolResult with error details
    """

    text = (user_text or "").strip()
    if not text:
        return None

    m = _WEATHER_RE.search(text)
    if not m:
        return None

    loc = (m.group("loc") or "").strip().strip(". ")
    if not loc:
        return None

    try:
        with httpx.Client(timeout=3.0) as client:
            geo = client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": loc, "count": 1, "language": "en", "format": "json"},
            )
            geo.raise_for_status()
            geo_data = geo.json() or {}
            results = geo_data.get("results") or []
            if not results:
                return ToolResult(
                    tool="weather",
                    used=True,
                    summary=f"weather: location not found ({loc})",
                    data={"location": loc, "error": "not_found"},
                )

            r0 = results[0] or {}
            lat = r0.get("latitude")
            lon = r0.get("longitude")
            name = r0.get("name") or loc
            country = r0.get("country")

            forecast = client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,weather_code,wind_speed_10m",
                    "timezone": "auto",
                },
            )
            forecast.raise_for_status()
            f_data = forecast.json() or {}
            current = f_data.get("current") or {}

            temp_c = current.get("temperature_2m")
            wind_kmh = current.get("wind_speed_10m")
            code = current.get("weather_code")
            when = current.get("time")

            place = f"{name}{', ' + country if country else ''}".strip()
            summary = (
                f"weather: {place} now {temp_c}°C, wind {wind_kmh} km/h, code {code}"
                + (f" (@ {when})" if when else "")
            )

            return ToolResult(
                tool="weather",
                used=True,
                summary=summary,
                data={
                    "location": loc,
                    "resolved": {
                        "name": name,
                        "country": country,
                        "latitude": lat,
                        "longitude": lon,
                    },
                    "current": current,
                },
            )
    except Exception as e:
        return ToolResult(
            tool="weather",
            used=True,
            summary=f"weather: error ({e.__class__.__name__})",
            data={"location": loc, "error": str(e) or e.__class__.__name__},
        )
