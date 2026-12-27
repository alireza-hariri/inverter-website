"""Send new website inquiries to the configured private Bale chat."""
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def _api_call(method, payload):
    token = getattr(settings, "BALE_BOT_TOKEN", "").strip()
    if not token:
        return False
    try:
        response = requests.post(
            f"https://tapi.bale.ai/bot{token}/{method}",
            json=payload,
            timeout=getattr(settings, "BALE_TIMEOUT", 8),
        )
        response.raise_for_status()
        body = response.json()
    except (requests.RequestException, ValueError) as exc:
        # Avoid logging exception text: it can include the URL and bot token.
        logger.warning("Bale API request failed (%s).", type(exc).__name__)
        return False
    if not isinstance(body, dict) or not body.get("ok"):
        logger.warning("Bale rejected an API request.")
        return False
    return True


def send_bale_message(chat_id, text):
    return _api_call("sendMessage", {"chat_id": chat_id, "text": text})


def forward_bale_message(chat_id, source_chat_id, message_id):
    return _api_call("forwardMessage", {
        "chat_id": chat_id,
        "from_chat_id": source_chat_id,
        "message_id": message_id,
    })


def notify_bale(inquiry):
    """Post an inquiry to the staff chat without making form submission brittle.

    Notifications are disabled until both server-side settings are configured.
    A Bale outage must not lose an inquiry that has already been saved.
    """
    token = getattr(settings, "BALE_BOT_TOKEN", "").strip()
    chat_id = getattr(settings, "BALE_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    lines = [
        "📩 درخواست جدید از سایت الکتروگلد",
        f"نام: {inquiry.name}",
        f"شماره تماس: {inquiry.mobile}",
    ]
    if inquiry.email:
        lines.append(f"ایمیل: {inquiry.email}")
    if inquiry.service_slug:
        lines.append(f"خدمت: {inquiry.service_slug}")
    lines.extend(("", "متن درخواست:", inquiry.message))
    text = "\n".join(lines)
    if len(text) > 3900:
        text = text[:3890] + "\n…"

    return send_bale_message(chat_id, text)
