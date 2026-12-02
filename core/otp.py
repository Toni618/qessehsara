"""کد یک‌بارمصرف (OTP) ایمیلی: تولید، ارسال و بررسی امن."""

import hashlib
import hmac
import json
import logging
import os
import secrets
import urllib.error
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import F
from django.utils import timezone

from .models import EmailOTP

logger = logging.getLogger(__name__)


def _hash(user_id: int, code: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode(), f"{user_id}:{code}".encode(), hashlib.sha256
    ).hexdigest()


def issue(user) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    EmailOTP.objects.update_or_create(
        user=user,
        defaults={
            "code_hash": _hash(user.pk, code),
            "created_at": timezone.now(),
            "attempts": 0,
        },
    )
    return code


def send(user, code):
    api_key = os.getenv("RESEND_API_KEY")

    if not api_key:
        raise RuntimeError("RESEND_API_KEY is missing")

    payload = {
        "from": os.getenv("DEFAULT_FROM_EMAIL", "Qessehsara <onboarding@resend.dev>"),
        "to": [user.email],
        "subject": "Qessehsara - Verification Code",
        "text": (
            f"Your Qessehsara verification code is: {code}\n\n"
            "Please use this code to verify your email."
        ),
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        "https://api.resend.com/emails",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))

            if response.status not in (200, 201):
                raise RuntimeError(f"Resend error: {result}")

            return result

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Resend HTTP {error.code}: {details}") from error

    except urllib.error.URLError as error:
        raise RuntimeError(f"Resend connection failed: {error.reason}") from error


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
