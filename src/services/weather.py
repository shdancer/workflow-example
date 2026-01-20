"""
Weather service for fetching weather data from OpenWeatherMap API.
"""

import httpx
from pydantic import BaseModel

from src.core.config import get_settings


class WeatherData(BaseModel):
    """Weather data model."""

    city: str
    country: str
    temperature: float  # Celsius
    feels_like: float
    humidity: int
    description: str
    wind_speed: float


class WeatherService:
    """Service for fetching weather data."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.weather_api_base_url
        self.api_key = self.settings.weather_api_key

    async def get_weather(self, city: str) -> WeatherData:
        """
        Fetch current weather for a city.

        Args:
            city: City name (e.g., "Beijing", "Shanghai,CN")

        Returns:
            WeatherData with current conditions

        Raises:
            httpx.HTTPStatusError: If API request fails
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/weather",
                params={
                    "q": city,
                    "appid": self.api_key,
                    "units": "metric",
                    "lang": "zh_cn",
                },
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

        return WeatherData(
            city=data["name"],
            country=data["sys"]["country"],
            temperature=data["main"]["temp"],
            feels_like=data["main"]["feels_like"],
            humidity=data["main"]["humidity"],
            description=data["weather"][0]["description"],
            wind_speed=data["wind"]["speed"],
        )
