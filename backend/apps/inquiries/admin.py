import os

from django.contrib import admin
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html

from apps.inquiries.models import ContactInquiry


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "mobile", "service_slug", "language", "status", "has_photo", "created_at")
    list_filter = ("status", "language", "service_slug", "created_at")
    search_fields = ("name", "mobile", "email", "message")
    readonly_fields = ("photo_download", "created_at", "updated_at")
    fields = ("name", "mobile", "email", "message", "service_slug", "language",
              "photo_download", "status", "notes", "created_at", "updated_at")

    def get_urls(self):
        extra = [
            path("<path:object_id>/photo/", self.admin_site.admin_view(self.download_photo),
                 name="inquiries_contactinquiry_photo"),
        ]
        return extra + super().get_urls()

    @admin.display(description="Uploaded photo")
    def has_photo(self, obj):
        return bool(obj.photo)

    @admin.display(description="Uploaded photo")
    def photo_download(self, obj):
        if not obj.photo:
            return "—"
        url = reverse("admin:inquiries_contactinquiry_photo", args=(obj.pk,))
        return format_html('<a href="{}">Download attached photo</a>', url)

    def download_photo(self, request, object_id):
        inquiry = get_object_or_404(ContactInquiry, pk=object_id)
        if not inquiry.photo:
            raise Http404
        return FileResponse(
            inquiry.photo.open("rb"),
            as_attachment=True,
            filename=os.path.basename(inquiry.photo.name),
        )
