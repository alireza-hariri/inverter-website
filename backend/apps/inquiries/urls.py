from django.urls import path

from apps.inquiries.views import ContactInquiryCreateView, bale_webhook

urlpatterns = [
    path("contact-inquiries/", ContactInquiryCreateView.as_view()),
    path("bale/webhook/<str:secret>/", bale_webhook),
]
