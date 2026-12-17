from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateInquiryPhotoStorage(FileSystemStorage):
    """Keep customer-submitted repair photos outside the public media folder."""

    def __init__(self):
        super().__init__(location=settings.BASE_DIR / "private_uploads" / "inquiries")

    def url(self, name):
        raise ValueError("Inquiry photos are private and have no public URL.")
