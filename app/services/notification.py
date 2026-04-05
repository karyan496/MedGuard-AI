from typing import Optional
from app.config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _get_client():
    """Lazy-load Twilio client."""
    from twilio.rest import Client
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        raise EnvironmentError(
            "Twilio credentials missing. Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in .env"
        )
    return Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def send_sms(to: str, body: str) -> Optional[str]:
    """
    Send an SMS via Twilio.

    Args:
        to:   Recipient phone number in E.164 format e.g. "+919876543210"
        body: Message text

    Returns:
        Twilio message SID on success, None on failure.
    """
    try:
        client = _get_client()
        message = client.messages.create(
            body=body,
            from_=TWILIO_PHONE,
            to=to,
        )
        logger.info(f"SMS sent to {to} | SID: {message.sid}")
        return message.sid
    except Exception as e:
        logger.error(f"SMS failed to {to}: {e}")
        return None


# ── Pre-built message templates ───────────────────────────────────────────────

def notify_medicine_added(to: str, name: str, expiry: str, status: str) -> Optional[str]:
    """Sent immediately when user adds a new medicine."""
    status_emoji = {"SAFE": "✅", "NEAR_EXPIRY": "⚠️", "EXPIRED": "🚨"}.get(status, "💊")
    body = (
        f"💊 MedGuard.AI — Medicine Added\n\n"
        f"Name   : {name}\n"
        f"Expiry : {expiry}\n"
        f"Status : {status_emoji} {status}\n\n"
        f"We'll remind you before it expires. Stay safe! 🏥"
    )
    return send_sms(to, body)


def notify_near_expiry(to: str, name: str, expiry: str, days_left: int) -> Optional[str]:
    """Sent during daily check when medicine is near expiry."""
    body = (
        f"⚠️ MedGuard.AI — Expiry Alert\n\n"
        f"'{name}' expires in {days_left} day(s)!\n"
        f"Expiry Date: {expiry}\n\n"
        f"Please replace or use it before expiry. 🏥"
    )
    return send_sms(to, body)


def notify_expired(to: str, name: str, expiry: str) -> Optional[str]:
    """Sent during daily check when medicine is already expired."""
    body = (
        f"🚨 MedGuard.AI — EXPIRED MEDICINE\n\n"
        f"'{name}' EXPIRED on {expiry}!\n\n"
        f"Do NOT use this medicine. Dispose safely. 🏥"
    )
    return send_sms(to, body)
