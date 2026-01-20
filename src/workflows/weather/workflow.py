"""
Weather Clothing Recommendation Workflow

This workflow:
1. Fetches weather data for a given city
2. Uses LLM to analyze weather and recommend clothing
3. Sends the recommendation via email with retry logic
"""

from operator import add
from typing import Annotated

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, Field

from src.core.config import get_settings
from src.core.workflow import BaseWorkflow
from src.services.email import EmailService
from src.services.weather import WeatherData, WeatherService

# ============ State & Models ============


class WeatherClothingState(BaseModel):
    """State for the weather clothing workflow."""

    city: str = ""
    weather: WeatherData | None = None
    recommendation: str = ""
    email_sent: bool = False
    errors: Annotated[list[str], add] = Field(default_factory=list)


class WeatherClothingInput(BaseModel):
    """Input for the weather clothing workflow."""

    city: str = Field(..., description="City name for weather lookup")
    email_to: str | None = Field(None, description="Optional email recipient override")


class WeatherClothingOutput(BaseModel):
    """Output from the weather clothing workflow."""

    city: str
    weather: WeatherData | None
    recommendation: str
    email_sent: bool
    success: bool
    errors: list[str]


# ============ Workflow Implementation ============


class WeatherClothingWorkflow(BaseWorkflow[WeatherClothingState, WeatherClothingInput, WeatherClothingOutput]):
    """
    Workflow that fetches weather, generates clothing recommendations,
    and sends them via email.
    """

    def __init__(self) -> None:
        super().__init__()
        self.settings = get_settings()
        self.weather_service = WeatherService()
        self.email_service = EmailService()
        self.llm = ChatOpenAI(
            api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
            temperature=0.7,
        )
        self._email_override: str | None = None

    def build_graph(self) -> CompiledStateGraph:
        """Build the workflow graph."""
        graph = StateGraph(WeatherClothingState)

        # Add nodes
        graph.add_node("fetch_weather", self._fetch_weather)
        graph.add_node("analyze_clothing", self._analyze_clothing)
        graph.add_node("send_email", self._send_email)

        # Define edges
        graph.add_edge(START, "fetch_weather")
        graph.add_conditional_edges(
            "fetch_weather",
            self._should_continue_after_weather,
            {
                "continue": "analyze_clothing",
                "end": END,
            },
        )
        graph.add_edge("analyze_clothing", "send_email")
        graph.add_edge("send_email", END)

        return graph.compile()

    async def _fetch_weather(self, state: WeatherClothingState) -> dict:
        """Fetch weather data for the city."""
        try:
            weather = await self.weather_service.get_weather(state.city)
            return {"weather": weather}
        except Exception as e:
            return {"errors": [f"Failed to fetch weather: {e}"]}

    def _should_continue_after_weather(self, state: WeatherClothingState) -> str:
        """Check if we should continue after fetching weather."""
        if state.weather is None:
            return "end"
        return "continue"

    async def _analyze_clothing(self, state: WeatherClothingState) -> dict:
        """Use LLM to analyze weather and recommend clothing."""
        if state.weather is None:
            return {"errors": ["No weather data available"]}

        weather = state.weather
        system_prompt = """你是一位专业的穿衣搭配顾问。根据提供的天气信息，给出今天的穿衣建议。

要求：
1. 根据温度、体感温度、湿度、风速等因素综合考虑
2. 给出具体的穿衣建议（上衣、裤子、鞋子、配饰等）
3. 如果有特殊天气情况（下雨、大风等），要特别提醒
4. 建议要实用、具体，不要太笼统
5. 用中文回复，语气亲切友好"""

        user_prompt = f"""请根据以下天气信息给出今天的穿衣建议：

城市：{weather.city}, {weather.country}
温度：{weather.temperature}°C
体感温度：{weather.feels_like}°C
湿度：{weather.humidity}%
天气状况：{weather.description}
风速：{weather.wind_speed} m/s"""

        try:
            response = await self.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ])
            recommendation = str(response.content)
            return {"recommendation": recommendation}
        except Exception as e:
            return {"errors": [f"Failed to generate recommendation: {e}"]}

    async def _send_email(self, state: WeatherClothingState) -> dict:
        """Send recommendation via email with retry."""
        if not state.recommendation:
            return {"errors": ["No recommendation to send"]}

        weather = state.weather
        subject = f"今日穿衣建议 - {weather.city if weather else '未知城市'}"

        city = weather.city if weather else "N/A"
        country = weather.country if weather else "N/A"
        temp = weather.temperature if weather else "N/A"
        feels = weather.feels_like if weather else "N/A"
        humidity = weather.humidity if weather else "N/A"
        desc = weather.description if weather else "N/A"
        wind = weather.wind_speed if weather else "N/A"

        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #333;">🌤️ 今日穿衣建议</h2>

            <div style="background: #f5f5f5; padding: 15px; border-radius: 8px; margin: 15px 0;">
                <h3 style="margin-top: 0;">天气信息</h3>
                <p><strong>城市：</strong>{city}, {country}</p>
                <p><strong>温度：</strong>{temp}°C (体感 {feels}°C)</p>
                <p><strong>湿度：</strong>{humidity}%</p>
                <p><strong>天气：</strong>{desc}</p>
                <p><strong>风速：</strong>{wind} m/s</p>
            </div>

            <div style="background: #e8f4e8; padding: 15px; border-radius: 8px;">
                <h3 style="margin-top: 0;">👔 穿衣建议</h3>
                <p style="white-space: pre-wrap;">{state.recommendation}</p>
            </div>

            <p style="color: #666; font-size: 12px; margin-top: 20px;">
                此邮件由 Weather Clothing Advisor 自动发送
            </p>
        </body>
        </html>
        """

        try:
            await self.email_service.send_email(
                to=self._email_override,
                subject=subject,
                body=body,
                html=True,
                max_retries=3,
                retry_delay=2.0,
            )
            return {"email_sent": True}
        except Exception as e:
            return {"errors": [f"Failed to send email after retries: {e}"]}

    async def run(self, input_data: WeatherClothingInput) -> WeatherClothingOutput:
        """Execute the workflow."""
        self._email_override = input_data.email_to

        initial_state = WeatherClothingState(city=input_data.city)

        final_state = await self.graph.ainvoke(initial_state)

        return WeatherClothingOutput(
            city=final_state["city"],
            weather=final_state.get("weather"),
            recommendation=final_state.get("recommendation", ""),
            email_sent=final_state.get("email_sent", False),
            success=len(final_state.get("errors", [])) == 0,
            errors=final_state.get("errors", []),
        )


# Singleton instance
weather_clothing_workflow = WeatherClothingWorkflow()
