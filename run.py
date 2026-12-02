#!/usr/bin/env python3
"""یک دستور: python run.py  ← نصب وابستگی‌ها، ساخت دیتابیس، ساخت ادمین و اجرای سایت."""
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
os.chdir(BASE)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def ensure_requirements():
    try:
        import django  # noqa: F401
        import edge_tts  # noqa: F401
        import whitenoise  # noqa: F401
    except ImportError:
        print(">> در حال نصب وابستگی‌ها (فقط بار اول)...")
        cmd = [sys.executable, "-m", "pip", "install", "-r", str(BASE / "requirements.txt")]
        if subprocess.call(cmd) != 0:
            sys.exit("نصب وابستگی‌ها ناموفق بود. دستور  pip install -r requirements.txt  را دستی اجرا کنید.")


def main():
    ensure_requirements()
    import django
    from django.core.management import call_command

    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    call_command("collectstatic", interactive=False, verbosity=0)
    call_command("ensure_admin")

    # قصه‌های نیمه‌کاره‌ی اجرای قبلی را ناموفق علامت بزن
    from core.models import Story
    Story.objects.filter(status__in=["pending", "working"]).update(
        status="failed", error="سرور در حین ساخت متوقف شد؛ دوباره بسازید.")

    host = os.environ.get("HOST", "127.0.0.1")
    port = os.environ.get("PORT", "8000")
    print(f"\n>> سایت آماده است:  http://{host}:{port}/\n   (توقف: Ctrl+C)\n")
    call_command("runserver", f"{host}:{port}", use_reloader=False)


if __name__ == "__main__":
    main()
