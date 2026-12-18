"""A small, unlisted file-drop endpoint guarded by a shared secret.

The page lives at /upload-center/up1-98723032 on the frontend; the secret is
never part of the URL path, only of the fragment (which browsers never send to
a server) and of the ``X-Upload-Token`` header on each POST here. A blank
``UPLOAD_CENTER_TOKEN`` disables uploads outside DEBUG, mirroring
``SEO_INGEST_TOKEN``. Files land in ``media/upload-center/`` with a timestamp
prefix so repeated names cannot clobber each other.
"""
import hmac
import time

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

SAVE_DIR = settings.MEDIA_ROOT / "upload-center"


def _authorised(request) -> bool:
    token = settings.UPLOAD_CENTER_TOKEN
    sent = request.headers.get("X-Upload-Token", "")
    if token:
        return hmac.compare_digest(token, sent)
    return bool(settings.DEBUG)


@csrf_exempt
@require_POST
def upload_center(request):
    if not _authorised(request):
        return JsonResponse({"error": "Not found."}, status=404)
    files = request.FILES.getlist("files") or ([request.FILES["file"]] if "file" in request.FILES else [])
    if not files:
        return JsonResponse({"error": "No files were sent."}, status=400)
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for index, f in enumerate(files):
        name = f"{stamp}-{index}-{f.name.replace('/', '_')}"
        with (SAVE_DIR / name).open("wb") as out:
            for chunk in f.chunks():
                out.write(chunk)
        saved.append(name)
    return JsonResponse({"saved": saved})
