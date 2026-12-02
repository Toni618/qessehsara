import os
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "اگر هیچ ادمینی وجود ندارد، یکی می‌سازد (رمز تصادفی یا از ADMIN_PASSWORD)."

    def handle(self, *args, **options):
        User = get_user_model()
        if User.objects.filter(is_superuser=True).exists():
            return
        username = os.environ.get("ADMIN_USERNAME", "admin")
        email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
        given = os.environ.get("ADMIN_PASSWORD", "")
        password = given or secrets.token_urlsafe(12)
        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write("\n" + "=" * 56)
        self.stdout.write("  ادمین ساخته شد / ADMIN ACCOUNT CREATED")
        self.stdout.write(f"  username: {username}")
        if given:
            self.stdout.write("  password: (همان ADMIN_PASSWORD شما)")
        else:
            self.stdout.write(f"  password: {password}")
            path = settings.BASE_DIR / "ADMIN_LOGIN.txt"
            path.write_text(f"username: {username}\npassword: {password}\n"
                            "بعد از اولین ورود این فایل را پاک کنید.\n", encoding="utf-8")
            try:
                path.chmod(0o600)
            except OSError:
                pass
            self.stdout.write("  (در فایل ADMIN_LOGIN.txt هم ذخیره شد؛ بعد از ورود پاکش کنید)")
        self.stdout.write("=" * 56 + "\n")
