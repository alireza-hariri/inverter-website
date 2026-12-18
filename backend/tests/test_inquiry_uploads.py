from io import BytesIO
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework.test import APIClient

from apps.inquiries.models import ContactInquiry


class ContactInquiryPhotoTests(TestCase):
    def test_photo_is_saved_privately_and_not_returned_in_public_response(self):
        image = BytesIO()
        Image.new("RGB", (4, 4), color="navy").save(image, format="PNG")
        photo = SimpleUploadedFile(f"device-{uuid4().hex}.png", image.getvalue(), content_type="image/png")
        client = APIClient()

        response = client.post("/api/contact-inquiries/", {
            "name": "Test user",
            "mobile": "09120000000",
            "message": "The inverter displays an error.",
            "language": "en",
            "photo": photo,
        }, format="multipart")

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("photo", response.data)
        inquiry = ContactInquiry.objects.get(pk=response.data["id"])
        stored_file = Path(settings.BASE_DIR) / "private_uploads" / "inquiries" / inquiry.photo.name
        self.assertTrue(stored_file.is_file())
        self.assertFalse((Path(settings.MEDIA_ROOT) / inquiry.photo.name).exists())
        self.addCleanup(inquiry.photo.storage.delete, inquiry.photo.name)
