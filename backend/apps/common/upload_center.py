"""A small, unlisted file drop guarded by a shared secret.

The page lives at /upload-center/up1-98723032 on the frontend; the secret
travels in the URL fragment (which browsers never send to a server) and, on
each request here, in the ``X-Upload-Token`` header. A blank
``UPLOAD_CENTER_TOKEN`` disables every operation outside DEBUG, mirroring
``SEO_INGEST_TOKEN``.

Files land in ``media/upload-center/`` with a timestamp prefix so repeated
names cannot clobber each other. Uploads have no size cap: Django streams
large bodies to temporary files and this view copies them through in chunks.
The other verbs make the drop behave like a tiny personal drive:

* ``GET /api/upload-center/``          list files (name, size, modified)
* ``POST /api/upload-center/``         upload one or more ``files`` parts
* ``GET /api/upload-center/<name>``    download one file
* ``DELETE /api/upload-center/<name>`` delete one file
"""
import hmac
import time

from django.conf import settings
from django.http import FileResponse, HttpResponseNotAllowed, JsonResponse
from django.views.decorators.csrf import csrf_exempt

SAVE_DIR = settings.MEDIA_ROOT / "upload-center"


def _authorised(request) -> bool:
    token = settings.UPLOAD_CENTER_TOKEN
    sent = request.headers.get("X-Upload-Token", "")
    if token:
        return hmac.compare_digest(token, sent)
    return bool(settings.DEBUG)


def _safe_name(name: str) -> str:
    """Reject anything that could escape the upload directory."""
    if not name or "/" in name or "\\" in name or name in (".", ".."):
        return ""
    return name


def _listing():
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for path in SAVE_DIR.iterdir():
        if path.is_file():
            stat = path.stat()
            items.append({"name": path.name, "size": stat.st_size, "modified": stat.st_mtime})
    items.sort(key=lambda item: item["modified"], reverse=True)
    return items


@csrf_exempt
def upload_center(request):
    if not _authorised(request):
        return JsonResponse({"error": "Not found."}, status=404)
    if request.method == "POST":
        files = request.FILES.getlist("files")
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
    if request.method == "GET":
        return JsonResponse({"files": _listing()})
    return HttpResponseNotAllowed(["GET", "POST"])


@csrf_exempt
def upload_center_file(request, name):
    if not _authorised(request):
        return JsonResponse({"error": "Not found."}, status=404)
    name = _safe_name(name)
    path = SAVE_DIR / name if name else None
    if not path or not path.is_file():
        return JsonResponse({"error": "Not found."}, status=404)
    if request.method == "GET":
        response = FileResponse(path.open("rb"), as_attachment=True)
        response["Content-Length"] = str(path.stat().st_size)
        return response
    if request.method == "DELETE":
        path.unlink()
        return JsonResponse({"deleted": name})
    return HttpResponseNotAllowed(["GET", "DELETE"])
