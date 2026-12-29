from email.message import EmailMessage
import aiosmtplib
import httpx
from fastapi.templating import Jinja2Templates
from config import settings

templates = Jinja2Templates(directory="templates")


# Send email using the configured provider
async def send_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_content: str | None = None,
) -> None:

    provider = settings.email_provider.lower()

    # ---------------------------------
    # Provider 1: Brevo HTTP API
    # ---------------------------------
    if provider == "brevo":

        api_key = settings.brevo_api_key.get_secret_value()

        if not api_key:
            raise ValueError("Brevo API key is not configured.")

        payload = {
            "sender": {
                "name": "FastAPI Blog",
                "email": settings.mail_from,
            },
            "to": [
                {"email": to_email}
            ],
            "subject": subject,
            "textContent": plain_text,
        }

        if html_content:
            payload["htmlContent"] = html_content

        headers = {
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        }

        async with httpx.AsyncClient(timeout=20.0) as client:

            response = await client.post(
                "https://api.brevo.com/v3/smtp/email",
                headers=headers,
                json=payload,
            )

            response.raise_for_status()

        return

    # ---------------------------------
    # Provider 2: SMTP (Mailtrap)
    # ---------------------------------
    elif provider == "smtp":

        message = EmailMessage()

        message["From"] = settings.mail_from
        message["To"] = to_email
        message["Subject"] = subject

        message.set_content(plain_text)

        if html_content:
            message.add_alternative(
                html_content,
                subtype="html",
            )

        await aiosmtplib.send(
            message,
            hostname=settings.mail_server,
            port=settings.mail_port,
            username=(
                settings.mail_username
                if settings.mail_username
                else None
            ),
            password=(
                settings.mail_password.get_secret_value() or None
            ),
            start_tls=settings.mail_use_tls,
        )

    else:
        raise ValueError(
            f"Unsupported email provider: {provider}"
        )


# Password reset email
async def send_password_reset_email(
    to_email: str,
    username: str,
    token: str,
) -> None:

    reset_url = (
        f"{settings.frontend_url}/reset-password?token={token}"
    )

    template = templates.env.get_template(
        "email/password_reset.html"
    )

    html_content = template.render(
        reset_url=reset_url,
        username=username,
    )

    plain_text = f"""Hi {username},

You requested to reset your password.

Click the link below to set a new password:

{reset_url}

This link will expire in 1 hour.

If you didn't request this, you can safely ignore this email.

Best regards,
The FastAPI Blog Team
"""

    await send_email(
        to_email=to_email,
        subject="Reset Your Password - FastAPI Blog",
        plain_text=plain_text,
        html_content=html_content,
    )
