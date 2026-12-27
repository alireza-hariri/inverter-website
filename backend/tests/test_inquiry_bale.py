from unittest.mock import Mock, patch

import requests
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


@override_settings(BALE_BOT_TOKEN="123:secret", BALE_CHAT_ID="98765", BALE_TIMEOUT=6)
class BaleInquiryNotificationTests(TestCase):
    def post_inquiry(self):
        return APIClient().post(
            "/api/contact-inquiries/",
            {
                "name": "Test customer",
                "mobile": "09120000000",
                "email": "customer@example.com",
                "service": "inverter-repair",
                "message": "The drive shows an error.",
                "language": "fa",
            },
            format="json",
        )

    @patch("apps.inquiries.bale.requests.post")
    def test_new_inquiry_is_sent_to_the_private_bale_chat(self, post):
        response = Mock()
        response.json.return_value = {"ok": True}
        post.return_value = response

        result = self.post_inquiry()

        self.assertEqual(result.status_code, 201)
        post.assert_called_once()
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://tapi.bale.ai/bot123:secret/sendMessage")
        self.assertEqual(kwargs["json"]["chat_id"], "98765")
        self.assertIn("Test customer", kwargs["json"]["text"])
        self.assertIn("09120000000", kwargs["json"]["text"])
        self.assertIn("The drive shows an error.", kwargs["json"]["text"])
        self.assertEqual(kwargs["timeout"], 6)

    @patch("apps.inquiries.bale.requests.post", side_effect=requests.Timeout)
    def test_bale_timeout_does_not_discard_the_saved_inquiry(self, post):
        result = self.post_inquiry()

        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["name"], "Test customer")
        post.assert_called_once()

    @override_settings(BALE_BOT_TOKEN="", BALE_CHAT_ID="")
    @patch("apps.inquiries.bale.requests.post")
    def test_notification_is_skipped_until_server_credentials_are_configured(self, post):
        result = self.post_inquiry()

        self.assertEqual(result.status_code, 201)
        post.assert_not_called()


@override_settings(
    BALE_BOT_TOKEN="123:secret",
    BALE_CHAT_ID="98765",
    BALE_WEBHOOK_SECRET="private-hook-secret",
)
class BaleWebhookTests(TestCase):
    def post_update(self, payload, secret="private-hook-secret"):
        return APIClient().post(
            f"/api/bale/webhook/{secret}/",
            payload,
            format="json",
        )

    @patch("apps.inquiries.views.send_bale_message", return_value=True)
    def test_private_message_is_relayed_to_staff(self, send_message):
        result = self.post_update({
            "message": {
                "message_id": 51,
                "chat": {"id": 23456, "type": "private"},
                "from": {"first_name": "Customer", "username": "customer"},
                "text": "Please call me about an inverter repair.",
            },
        })

        self.assertEqual(result.status_code, 200)
        send_message.assert_called_once()
        chat_id, text = send_message.call_args.args
        self.assertEqual(chat_id, "98765")
        self.assertIn("Customer", text)
        self.assertIn("@customer", text)
        self.assertIn("23456", text)
        self.assertIn("Please call me about an inverter repair.", text)

    @patch("apps.inquiries.views.send_bale_message", return_value=True)
    def test_start_gets_a_welcome_message(self, send_message):
        result = self.post_update({
            "message": {
                "message_id": 1,
                "chat": {"id": 23456, "type": "private"},
                "from": {"first_name": "Customer"},
                "text": "/start",
            },
        })

        self.assertEqual(result.status_code, 200)
        send_message.assert_called_once()
        self.assertEqual(send_message.call_args.args[0], "23456")
        self.assertIn("پیام یا درخواستتان", send_message.call_args.args[1])

    @patch("apps.inquiries.views.send_bale_message")
    def test_webhook_rejects_wrong_secret(self, send_message):
        result = self.post_update({"message": {}}, secret="wrong-secret")

        self.assertEqual(result.status_code, 404)
        send_message.assert_not_called()

    @patch("apps.inquiries.views.send_bale_message", return_value=True)
    def test_non_text_message_is_forwarded_to_staff(self, send_message):
        with patch("apps.inquiries.views.forward_bale_message", return_value=True) as forward:
            result = self.post_update({
                "message": {
                    "message_id": 52,
                    "chat": {"id": 23456, "type": "private"},
                    "from": {"first_name": "Customer"},
                    "photo": [{"file_id": "example"}],
                },
            })

        self.assertEqual(result.status_code, 200)
        forward.assert_called_once_with("98765", "23456", 52)

    @patch("apps.inquiries.views.send_bale_message", return_value=True)
    def test_staff_can_reply_to_the_chat_id_from_a_notification(self, send_message):
        result = self.post_update({
            "message": {
                "message_id": 81,
                "chat": {"id": 98765, "type": "private"},
                "from": {"first_name": "Owner"},
                "text": "/reply 23456 We will call you shortly.",
            },
        })

        self.assertEqual(result.status_code, 200)
        send_message.assert_called_once_with("23456", "We will call you shortly.")
