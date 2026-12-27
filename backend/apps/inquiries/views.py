import hmac
import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.throttling import AnonRateThrottle

from apps.inquiries.models import ContactInquiry
from apps.inquiries.serializers import ContactInquirySerializer
from apps.inquiries.bale import forward_bale_message, notify_bale, send_bale_message


class InquiryBurstThrottle(AnonRateThrottle):
    rate = "20/min"


class ContactInquiryCreateView(generics.CreateAPIView):
    queryset = ContactInquiry.objects.all()
    serializer_class = ContactInquirySerializer
    permission_classes = []
    throttle_classes = [InquiryBurstThrottle]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def perform_create(self, serializer):
        inquiry = serializer.save()
        notify_bale(inquiry)


@csrf_exempt
@require_POST
def bale_webhook(request, secret):
    """Receive private-chat messages and relay them to the configured staff chat.

    Bale's Bot API webhook configuration documents a URL but no secret header,
    so a long random secret is embedded in the HTTPS webhook path instead.
    """
    expected_secret = getattr(settings, "BALE_WEBHOOK_SECRET", "")
    staff_chat_id = getattr(settings, "BALE_CHAT_ID", "").strip()
    if not expected_secret or not hmac.compare_digest(secret, expected_secret):
        return HttpResponse(status=404)
    if not staff_chat_id or not getattr(settings, "BALE_BOT_TOKEN", "").strip():
        return HttpResponse(status=503)

    try:
        update = json.loads(request.body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponse(status=400)
    message = update.get("message") if isinstance(update, dict) else None
    if not isinstance(message, dict):
        return JsonResponse({"ok": True})

    chat = message.get("chat") or {}
    sender = message.get("from") or {}
    if not isinstance(chat, dict) or not isinstance(sender, dict):
        return JsonResponse({"ok": True})
    source_chat_id = str(chat.get("id", ""))
    if not source_chat_id:
        return JsonResponse({"ok": True})

    text = message.get("text") or message.get("caption") or ""
    if source_chat_id == staff_chat_id:
        # Staff can reply to a customer by using the chat id included in the
        # forwarded notification: `/reply <customer_chat_id> <message>`.
        parts = text.split(maxsplit=2) if isinstance(text, str) else []
        if len(parts) == 3 and parts[0] == "/reply" and parts[1].isdigit():
            sent = send_bale_message(parts[1], parts[2][:4000])
            return JsonResponse({"ok": True}) if sent else HttpResponse(status=503)
        return JsonResponse({"ok": True})

    if chat.get("type") != "private":
        return JsonResponse({"ok": True})
    if not isinstance(text, str):
        text = ""
    if text.strip().split(maxsplit=1)[0:1] == ["/start"]:
        sent = send_bale_message(
            source_chat_id,
            "سلام! پیام یا درخواستتان را همین‌جا بفرستید تا برای پشتیبانی الکتروگلد ارسال شود.",
        )
        return JsonResponse({"ok": True}) if sent else HttpResponse(status=503)

    display_name = " ".join(
        part for part in (sender.get("first_name", ""), sender.get("last_name", "")) if part
    ) or "کاربر بله"
    username = sender.get("username")
    lines = ["📨 پیام جدید به بازوی بلهٔ الکتروگلد", f"نام: {display_name}"]
    if username:
        lines.append(f"نام کاربری: @{username}")
    lines.append(f"شناسه گفتگو: {source_chat_id}")
    if text:
        lines.extend(("", "متن پیام:", text[:3500]))
    else:
        lines.extend(("", "کاربر پیام رسانه‌ای/غیرمتنی فرستاده؛ پیام اصلی بعد از این اعلان فوروارد می‌شود."))

    if not send_bale_message(staff_chat_id, "\n".join(lines)):
        return HttpResponse(status=503)
    if not text and message.get("message_id") is not None:
        if not forward_bale_message(staff_chat_id, source_chat_id, message["message_id"]):
            return HttpResponse(status=503)
    return JsonResponse({"ok": True})
