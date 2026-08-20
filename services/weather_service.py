from __future__ import annotations

import httpx

from services.sample_data import DEMO_WEATHER


async def get_weather(latitude: float, longitude: float, demo: bool) -> dict:
    if demo:
        return DEMO_WEATHER

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code",
        "timezone": "auto",
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            current = response.json()["current"]
        return {
            "temperature_c": current.get("temperature_2m"),
            "rainfall_mm": current.get("rain", current.get("precipitation", 0)),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "humidity_percent": current.get("relative_humidity_2m"),
            "condition": f"Open-Meteo code {current.get('weather_code')}",
            "source": "open-meteo",
        }
    except Exception:
        fallback = dict(DEMO_WEATHER)
        fallback["source"] = "demo-fallback"
        return fallback
