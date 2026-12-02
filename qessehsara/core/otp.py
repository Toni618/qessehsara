"""کد یک‌بارمصرف (OTP) ایمیلی: تولید، ارسال و بررسی امن."""
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import F
from django.utils import timezone

from .models import EmailOTP

logger = logging.getLogger(__name__)


def _hash(user_id: int, code: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def issue(user) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    EmailOTP.objects.update_or_create(
        user=user,
        defaults={"code_hash": _hash(user.pk, code), "created_at": timezone.now(), "attempts": 0},
    )
    return code


def send(user, code: str) -> None:
    minutes = settings.OTP_TTL_SECONDS // 60
    subject = "کد تأیید قصه‌سرا | Qessehsara verification code"
    body = (
        f"سلام {user.username} عزیز،\n\n"
        f"کد تأیید شما در قصه‌سرا: {code}\n"
        f"این کد تا {minutes} دقیقه معتبر است. اگر شما درخواست نکرده‌اید، این ایمیل را نادیده بگیرید.\n\n"
        f"Your Qessehsara verification code: {code}\n"
        f"It is valid for {minutes} minutes. Never share it with anyone.\n"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)


def cooldown_left(user) -> int:
    otp = EmailOTP.objects.filter(user=user).first()
    if not otp:
        return 0
    elapsed = (timezone.now() - otp.created_at).total_seconds()
    return max(0, int(settings.OTP_RESEND_COOLDOWN - elapsed))


def check(user, code: str):
    """(ok, reason) برمی‌گرداند. reason: expired | locked | wrong"""
    otp = EmailOTP.objects.filter(user=user).first()
    if not otp:
        return False, "expired"
    if timezone.now() - otp.created_at > timedelta(seconds=settings.OTP_TTL_SECONDS):
        otp.delete()
        return False, "expired"
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        return False, "locked"
    EmailOTP.objects.filter(pk=otp.pk).update(attempts=F("attempts") + 1)
    if hmac.compare_digest(otp.code_hash, _hash(user.pk, code)):
        otp.delete()
        return True, ""
    return False, "wrong"


def mask_email(email: str) -> str:
    name, _, domain = email.partition("@")
    if len(name) <= 2:
        return f"{name[:1]}***@{domain}"
    return f"{name[:2]}***@{domain}"
