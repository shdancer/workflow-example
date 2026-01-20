"""
Email service for sending emails via SMTP.
"""

import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib

from src.core.config import get_settings


class EmailService:
    """Async email service using SMTP."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def send_email(
        self,
        to: str | None = None,
        subject: str = "",
        body: str = "",
        html: bool = False,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ) -> bool:
        """
        Send an email with retry logic.

        Args:
            to: Recipient email (defaults to EMAIL_TO from settings)
            subject: Email subject
            body: Email body content
            html: If True, send as HTML email
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds

        Returns:
            True if email sent successfully, False otherwise
        """
        recipient = to or self.settings.email_to

        message = MIMEMultipart("alternative")
        message["From"] = self.settings.email_from
        message["To"] = recipient
        message["Subject"] = subject

        content_type = "html" if html else "plain"
        message.attach(MIMEText(body, content_type, "utf-8"))

        last_exception: Exception | None = None

        for attempt in range(1, max_retries + 1):
            try:
                await aiosmtplib.send(
                    message,
                    hostname=self.settings.smtp_host,
                    port=self.settings.smtp_port,
                    username=self.settings.smtp_username,
                    password=self.settings.smtp_password,
                    start_tls=True,
                    timeout=30,
                )
                return True

            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    await asyncio.sleep(retry_delay * attempt)
                continue

        if last_exception:
            raise last_exception

        return False
