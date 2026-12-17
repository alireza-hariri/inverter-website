"""Local, versionable snapshots of the site's editorial content."""

import json
import logging
import re
import shutil
import sqlite3
import subprocess
import tempfile
from itertools import chain
from pathlib import Path

from django.conf import settings
from django.core import serializers
from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.models import Model
from django.utils import timezone

from apps.content.models import Article, Brand, FaqItem, Service


FORMAT = "electrogold-content-backup"
VERSION = 1
MAX_BACKUP_BYTES = 20 * 1024 * 1024
FILENAME_RE = re.compile(r"^content-\d{8}-\d{6}-\d{6}\.json$")
CONTENT_MODELS: tuple[type[Model], ...] = (Service, Brand, Article, FaqItem)
MODEL_BY_LABEL = {model._meta.label_lower: model for model in CONTENT_MODELS}
logger = logging.getLogger(__name__)


def backup_directory() -> Path:
    """The generated snapshots live in the local repo and can be committed normally."""
    return Path(getattr(settings, "CONTENT_EXPORT_DIR", settings.BASE_DIR / "content_exports"))


def create_backup() -> Path:
    folder = backup_directory()
    folder.mkdir(parents=True, exist_ok=True)
    rows = chain(*(model.objects.order_by("pk") for model in CONTENT_MODELS))
    payload = {
        "format": FORMAT,
        "version": VERSION,
        "exported_at": timezone.now().isoformat(),
        "includes": [model._meta.label_lower for model in CONTENT_MODELS],
        "records": json.loads(serializers.serialize("json", rows)),
    }
    stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S-%f")
    destination = folder / f"content-{stamp}.json"
    temporary = folder / f".{destination.name}.tmp"
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(destination)
    return destination


def available_backups() -> list[dict]:
    folder = backup_directory()
    if not folder.is_dir():
        return []

    result = []
    for path in sorted(folder.iterdir(), reverse=True):
        if not FILENAME_RE.fullmatch(path.name) or not path.is_file():
            continue
        try:
            if path.resolve().parent != folder.resolve():
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if (not isinstance(payload, dict) or payload.get("format") != FORMAT
                or payload.get("version") != VERSION):
            continue
        result.append({
            "name": path.name,
            "size": path.stat().st_size,
            "exported_at": payload.get("exported_at", ""),
            "count": len(payload.get("records", [])) if isinstance(payload.get("records"), list) else 0,
        })
    return result


def _read_backup(filename: str) -> tuple[Path, list]:
    if not FILENAME_RE.fullmatch(filename):
        raise ValueError("نام فایل پشتیبان معتبر نیست.")
    folder = backup_directory().resolve()
    path = (folder / filename).resolve()
    if path.parent != folder or not path.is_file():
        raise ValueError("فایل پشتیبان پیدا نشد.")
    if path.stat().st_size > MAX_BACKUP_BYTES:
        raise ValueError("حجم فایل پشتیبان بیش از حد مجاز است.")

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("فایل پشتیبان JSON معتبر نیست.") from exc
    if (not isinstance(payload, dict) or payload.get("format") != FORMAT
            or payload.get("version") != VERSION):
        raise ValueError("فرمت یا نسخهٔ فایل پشتیبان پشتیبانی نمی‌شود.")
    records = payload.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("فایل پشتیبان خالی یا نامعتبر است؛ برای جلوگیری از پاک‌شدن محتوا بارگذاری نشد.")
    if len(records) > 50_000:
        raise ValueError("تعداد رکوردهای فایل پشتیبان بیش از حد مجاز است.")

    for record in records:
        if not isinstance(record, dict) or record.get("model") not in MODEL_BY_LABEL:
            raise ValueError("فایل شامل نوع داده‌ای خارج از محدودهٔ پشتیبان محتواست.")
    try:
        deserialized = list(serializers.deserialize("json", json.dumps(records, ensure_ascii=False)))
    except Exception as exc:
        raise ValueError("ساختار یکی از رکوردهای فایل پشتیبان معتبر نیست.") from exc
    if not deserialized:
        raise ValueError("فایل پشتیبان رکورد قابل‌بازیابی ندارد.")

    order = {model._meta.label_lower: index for index, model in enumerate(CONTENT_MODELS)}
    deserialized.sort(key=lambda item: order[item.object._meta.label_lower])
    return path, deserialized


def restore_backup(filename: str) -> int:
    """Replace the four editorial tables atomically; leave users, inquiries and SEO settings alone."""
    _, objects = _read_backup(filename)
    with transaction.atomic():
        # Remove dependants before their referenced records.
        FaqItem.objects.all().delete()
        Article.objects.all().delete()
        Brand.objects.all().delete()
        Service.objects.all().delete()
        for item in objects:
            item.save()
        # Keep auto-increment sequences valid on databases that need an explicit reset.
        with connection.cursor() as cursor:
            for sql in connection.ops.sequence_reset_sql(no_style(), CONTENT_MODELS):
                cursor.execute(sql)
    return len(objects)


# --- whole-database restore (SQLite) ---

MAX_DB_BYTES = 512 * 1024 * 1024
SQLITE_HEADER = b"SQLite format 3\x00"
REQUIRED_TABLES = ("django_migrations", "django_content_type", "auth_user")


def database_path() -> Path:
    return Path(settings.DATABASES["default"]["NAME"])


def validate_sqlite_upload(fileobj) -> None:
    """Raise ValueError unless the upload is a healthy SQLite file with Django tables."""
    fileobj.seek(0, 2)
    size = fileobj.tell()
    fileobj.seek(0)
    if size < 100:
        raise ValueError("فایل ارسالی خیلی کوچک است و نمی‌تواند یک دیتابیس معتبر باشد.")
    if size > MAX_DB_BYTES:
        raise ValueError("فایل پشتیبان بیش از حد مجاز است (حداکثر ۵۱۲ مگابایت).")
    header = fileobj.read(len(SQLITE_HEADER))
    fileobj.seek(0)
    if header != SQLITE_HEADER:
        raise ValueError("فایل ارسالی یک دیتابیس SQLite معتبر نیست.")
    try:
        with tempfile.NamedTemporaryFile(suffix=".sqlite3") as probe:
            shutil.copyfileobj(fileobj, probe)
            probe.flush()
            con = sqlite3.connect(probe.name)
            try:
                result = con.execute("PRAGMA integrity_check").fetchone()
                if result is None or result[0] != "ok":
                    raise ValueError("فایل دیتابیس آسیب‌دیده است (integrity_check ناموفق بود).")
                names = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            finally:
                con.close()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("فایل ارسالی قابل بازکردن به‌عنوان دیتابیس SQLite نیست.") from exc
    missing = [name for name in REQUIRED_TABLES if name not in names]
    if missing:
        raise ValueError(f"جداول ضروری دیتابیس در فایل نیست: {', '.join(missing)}")


def restore_database(fileobj) -> Path:
    """Validate the upload, keep a timestamped copy of the live db, then swap files atomically."""
    validate_sqlite_upload(fileobj)
    target = database_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S")
    backup_path = target.with_name(f"{target.name}.bak-{stamp}")
    if target.exists():
        shutil.copy2(target, backup_path)

    fileobj.seek(0)
    temporary = target.with_name(f".{target.name}.upload-{stamp}.tmp")
    with temporary.open("wb") as handle:
        shutil.copyfileobj(fileobj, handle)
        handle.flush()
        import os
        os.fsync(handle.fileno())

    from django.db import connections
    connections.close_all()
    temporary.replace(target)
    logger.warning("Database replaced from admin upload; previous copy kept at %s", backup_path)
    _restart_gunicorn_if_running()
    return backup_path


def _restart_gunicorn_if_running() -> bool:
    """Old workers keep the replaced file open via their file descriptors; restart them.

    Runs detached so the admin request that triggered the restore can finish first.
    Returns True when a restart was scheduled.
    """
    try:
        found = subprocess.run(
            ["pgrep", "-f", "gunicorn wsgi_prod:application"],
            capture_output=True, text=True, timeout=5,
        ).stdout.split()
    except Exception:
        return False
    if not found:
        return False
    script = (
        "sleep 2; "
        "pkill -f 'uv run --with gunicorn' 2>/dev/null; "
        "pkill -f 'gunicorn wsgi_prod:application' 2>/dev/null; sleep 3; "
        "pkill -9 -f 'gunicorn wsgi_prod:application' 2>/dev/null; "
        "cd /home/hariri/inverter-website/backend && "
        "setsid nohup uv run --with gunicorn --with whitenoise "
        "gunicorn wsgi_prod:application -w 3 -b 0.0.0.0:8010 "
        "--chdir /home/hariri/inverter-website/backend > /tmp/backend.log 2>&1 < /dev/null &"
    )
    subprocess.Popen(["bash", "-c", script], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True
