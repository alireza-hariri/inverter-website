from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from apps.common.upload_center import upload_center, upload_center_file
from apps.content.admin_views import content_backups

def health(request): return JsonResponse({'status': 'ok'})


def _git_sha():
    from pathlib import Path
    import os, subprocess
    sha = os.getenv('GIT_SHA')
    if sha:
        return sha
    try:
        return subprocess.run(
            ['git', 'rev-parse', '--short', 'HEAD'],
            cwd=Path(__file__).resolve().parent.parent, capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except Exception:
        return None


def version(request):
    return JsonResponse({'backend': _git_sha()})

# The admin is where the site's editors and SEO specialist work, so it carries
# the site's name and "View site" opens the public frontend, not the API.
admin.site.site_header = "ElectroGold"
admin.site.site_title = "ElectroGold admin"
admin.site.index_title = "Dashboard"
admin.site.site_url = settings.FRONTEND_URL
urlpatterns = [
    path('admin/content-backups/', admin.site.admin_view(content_backups), name='content-backups'),
    path('admin/', admin.site.urls),
    path('api/health/', health),
    path('api/version/', version),
    path('api/upload-center/', upload_center),
    path('api/upload-center/<str:name>', upload_center_file),
    path('api/token/', TokenObtainPairView.as_view()),
    path('api/token/refresh/', TokenRefreshView.as_view()),
    path('api/users/', include('apps.users.urls')),
    path('api/', include('apps.content.urls')),
    path('api/', include('apps.inquiries.urls')),
    path('api/', include('apps.seo.urls')),
]

# `runserver` does not serve MEDIA_ROOT on its own, so an uploaded or downloaded
# image would 404 in development. Only while DEBUG is on; a real deploy puts
# these behind the web server.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
