"""
Weather workflow API routes.
"""

from fastapi import APIRouter, HTTPException

from src.workflows.weather import (
    WeatherClothingInput,
    WeatherClothingOutput,
    weather_clothing_workflow,
)

router = APIRouter(prefix="/weather", tags=["weather"])


@router.post(
    "/clothing-recommendation",
    response_model=WeatherClothingOutput,
    summary="Get clothing recommendation based on weather",
    description="Fetches weather for a city, generates AI-powered clothing recommendations, and sends via email.",
)
async def get_clothing_recommendation(input_data: WeatherClothingInput) -> WeatherClothingOutput:
    """
    Get clothing recommendation based on current weather.

    - Fetches real-time weather data
    - Uses AI to generate personalized clothing recommendations
    - Sends recommendations via email (with retry logic)
    """
    try:
        result = await weather_clothing_workflow.run(input_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/graph",
    summary="Get workflow graph visualization",
    description="Returns ASCII visualization of the workflow graph.",
)
async def get_workflow_graph() -> dict[str, str]:
    """Get the workflow graph visualization."""
    return {"graph": weather_clothing_workflow.get_graph_visualization()}
