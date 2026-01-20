"""
Service modules for external integrations.
"""

from .email import EmailService
from .weather import WeatherService

__all__ = ["WeatherService", "EmailService"]
