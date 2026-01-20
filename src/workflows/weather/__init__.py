"""
Weather Clothing Recommendation Workflow

Fetches weather data, analyzes it, and sends clothing recommendations via email.
"""

from .workflow import (
    WeatherClothingInput,
    WeatherClothingOutput,
    WeatherClothingState,
    WeatherClothingWorkflow,
    weather_clothing_workflow,
)

__all__ = [
    "WeatherClothingWorkflow",
    "WeatherClothingInput",
    "WeatherClothingOutput",
    "WeatherClothingState",
    "weather_clothing_workflow",
]
