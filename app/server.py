import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "weather-mcp",
    host="0.0.0.0",
    port=8080,
)

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


async def _get_coordinates(city: str) -> tuple[float, float, str]:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            GEOCODE_URL,
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results")
        if not results:
            raise ValueError(f"City '{city}' not found.")
        r = results[0]
        return r["latitude"], r["longitude"], f"{r['name']}, {r.get('country', '')}"


@mcp.tool()
async def get_temperature(city: str) -> dict:
    """
    Get the current temperature for a given city.

    Args:
        city: Name of the city (e.g. "London", "Tokyo", "New York")
    """
    lat, lon, display_name = await _get_coordinates(city)

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": [
                    "temperature_2m",
                    "apparent_temperature",
                    "wind_speed_10m",
                    "weather_code",
                ],
                "timezone": "auto",
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()

    current = data["current"]
    temp_c = current["temperature_2m"]
    feels_c = current["apparent_temperature"]
    wind = current["wind_speed_10m"]
    code = current["weather_code"]

    WMO = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Icy fog", 51: "Light drizzle", 53: "Drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
        95: "Thunderstorm", 96: "Thunderstorm with hail",
    }
    description = WMO.get(code, f"Weather code {code}")

    return {
        "city": display_name,
        "temperature_celsius": temp_c,
        "temperature_fahrenheit": round(temp_c * 9 / 5 + 32, 1),
        "feels_like_celsius": feels_c,
        "wind_speed_kmh": wind,
        "description": description,
    }


if __name__ == "__main__":
    # ✅ Correct — FastMCP handles uvicorn internally
    mcp.run(transport="streamable-http")