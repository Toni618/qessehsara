import logging
import os
import re
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login as auth_login, logout as auth_logout
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST, require_http_methods

from . import ai, generation, music, otp, throttle
from . import choices as C
from .forms import GenerateForm, LoginForm, OTPForm, RegisterForm
from .models import EmailOTP, Story

logger = logging.getLogger(__name__)
User = get_user_model()

OTP_MESSAGES = {
    "wrong": "کد اشتباه است.",
    "expired": "کد منقضی شده است. یک کد تازه بگیرید.",
    "locked": "تعداد تلاش‌های اشتباه زیاد بود. یک کد تازه بگیرید.",
}


def client_ip(request) -> str:
    if settings.TRUST_PROXY:
        fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def staff_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


# ------------------------------------------------------------------ صفحات عمومی
def home(request):
    stories = Story.objects.filter(status="ready")[:6]
    counts = dict(Story.objects.filter(status="ready").values_list("genre").annotate(n=Count("id")))
    genres = [(k, label, C.GENRE_EMOJI[k], counts.get(k, 0)) for k, label in C.GENRES]
    return render(request, "home.html", {"stories": stories, "genres": genres})


def story_list(request):
    qs = Story.objects.filter(status="ready")
    genre = request.GET.get("genre", "")
    if genre in C.GENRE_LABEL:
        qs = qs.filter(genre=genre)
    else:
        genre = ""
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(request, "story_list.html", {
        "page": page, "genre": genre, "genre_label": C.GENRE_LABEL.get(genre, ""),
        "genres": [(k, label, C.GENRE_EMOJI[k]) for k, label in C.GENRES],
    })


@login_required
def story_detail(request, pk):
    story = get_object_or_404(Story, pk=pk, status="ready")
    return render(request, "story_detail.html", {
        "story": story,
        "paragraphs": [p.strip() for p in story.text.splitlines() if p.strip()],
        "song_lines": [p.strip() for p in story.song_lyrics.splitlines() if p.strip()],
        "tone_label": C.TONE_LABEL.get(story.tone, ""),
        "voice_label": C.VOICE_LABEL.get(story.voice, ""),
        "narr_style": C.NARRATION_STYLE.get(story.tone, C.NARRATION_STYLE["calm"]),
        "song_style": C.SONG_STYLE.get(story.tone, C.SONG_STYLE["calm"]),
    })


# ------------------------------------------------------------------ ثبت‌نام / OTP / ورود
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST":
        ip = client_ip(request)
        if throttle.hit(f"reg:{ip}", 3600) > 15:
            messages.error(request, "تعداد تلاش‌ها زیاد بود؛ کمی بعد دوباره امتحان کنید.")
        elif form.is_valid():
            user = form.save()
            try:
                otp.send(user, otp.issue(user))
            except Exception:  # noqa: BLE001
                logger.exception("Sending OTP email failed")
                user.delete()
                messages.error(request, "ارسال ایمیل ناموفق بود. تنظیمات ایمیل را بررسی کنید یا بعداً دوباره تلاش کنید.")
            else:
                request.session["pending_uid"] = user.pk
                messages.success(request, "کد تأیید به ایمیل شما ارسال شد.")
                return redirect("verify")
    return render(request, "register.html", {"form": form})


def _pending_user(request):
    uid = request.session.get("pending_uid")
    return User.objects.filter(pk=uid, is_active=False).first() if uid else None


@require_http_methods(["GET", "POST"])
def verify(request):
    user = _pending_user(request)
    if not user:
        messages.info(request, "ابتدا ثبت‌نام کنید یا وارد شوید.")
        return redirect("login")
    form = OTPForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ip = client_ip(request)
        if throttle.hit(f"otp:{ip}", 900) > 20:
            messages.error(request, "تلاش‌های زیاد؛ ۱۵ دقیقه بعد دوباره امتحان کنید.")
        else:
            ok, reason = otp.check(user, form.cleaned_data["code"])
            if ok:
                user.is_active = True
                user.save(update_fields=["is_active"])
                request.session.pop("pending_uid", None)
                auth_login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                messages.success(request, f"خوش آمدید {user.username}! حساب شما فعال شد.")
                return redirect("home")
            messages.error(request, OTP_MESSAGES[reason])
    return render(request, "verify.html", {
        "form": form, "email": otp.mask_email(user.email), "wait": otp.cooldown_left(user),
    })


@require_POST
def resend_otp(request):
    user = _pending_user(request)
    if not user:
        return redirect("login")
    wait = otp.cooldown_left(user)
    if wait:
        messages.error(request, f"لطفاً {wait} ثانیه صبر کنید.")
    else:
        try:
            otp.send(user, otp.issue(user))
            messages.success(request, "کد تازه ارسال شد.")
        except Exception:  # noqa: BLE001
            logger.exception("Resending OTP failed")
            messages.error(request, "ارسال ایمیل ناموفق بود.")
    return redirect("verify")


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = LoginForm(request.POST or None)
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    if request.method == "POST" and form.is_valid():
        ident = form.cleaned_data["identifier"].strip().lower()
        password = form.cleaned_data["password"]
        key = f"login:{client_ip(request)}:{ident}"
        if throttle.blocked(key, 5):
            messages.error(request, "تلاش‌های ناموفق زیاد بود؛ ۱۰ دقیقه بعد دوباره امتحان کنید.")
        else:
            user = (User.objects.filter(username__iexact=ident).first()
                    or User.objects.filter(email__iexact=ident).first())
            if user is None:
                make_password(password)  # هم‌زمان‌سازی زمان پاسخ
            if user and user.check_password(password):
                if user.is_active:
                    throttle.reset(key)
                    auth_login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                    if url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                                       require_https=request.is_secure()):
                        return redirect(nxt)
                    return redirect("home")
                if EmailOTP.objects.filter(user=user).exists():
                    if not otp.cooldown_left(user):
                        try:
                            otp.send(user, otp.issue(user))
                        except Exception:  # noqa: BLE001
                            logger.exception("Sending OTP email failed")
                    request.session["pending_uid"] = user.pk
                    messages.info(request, "حساب شما هنوز تأیید نشده است. کد را وارد کنید.")
                    return redirect("verify")
                messages.error(request, "این حساب غیرفعال است.")
            else:
                throttle.hit(key, 600)
                messages.error(request, "نام کاربری/ایمیل یا رمز عبور درست نیست.")
    return render(request, "login.html", {"form": form, "next": nxt})


@require_POST
def logout_view(request):
    auth_logout(request)
    return redirect("home")


# ------------------------------------------------------------------ پنل ادمین (انتخاب ژانر و ...)
@staff_required
def panel(request):
    stories = list(Story.objects.all()[:40])
    return render(request, "panel.html", {
        "form": GenerateForm(),
        "stories": stories,
        "busy": any(s.is_busy for s in stories),
        "ai_status": ai.describe(),
        "ai_on": ai.configured(),
    })


@staff_required
@require_POST
def panel_generate(request):
    form = GenerateForm(request.POST)
    if not form.is_valid():
        messages.error(request, "فرم نامعتبر است.")
        return redirect("panel")
    if Story.objects.filter(status__in=["pending", "working"]).count() >= 3:
        messages.error(request, "چند قصه در حال ساخت است؛ کمی صبر کنید.")
        return redirect("panel")
    story = Story.objects.create(created_by=request.user, **form.resolved())
    generation.start(story.pk)
    messages.success(request, "ساخت قصه شروع شد؛ چند لحظه‌ی دیگر آماده می‌شود.")
    return redirect("panel")


@staff_required
@require_POST
def panel_delete(request, pk):
    get_object_or_404(Story, pk=pk).delete()
    messages.success(request, "قصه حذف شد.")
    return redirect("panel")


# ------------------------------------------------------------------ پخش فایل صوتی (فقط کاربر واردشده؛ با پشتیبانی Range)
def _file_response(request, path, content_type):
    if not os.path.isfile(path):
        raise Http404
    size = os.path.getsize(path)
    start, end, status = 0, size - 1, 200
    rng = request.headers.get("Range", "").strip()
    if rng:
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng)
        if m and (m.group(1) or m.group(2)):
            if m.group(1) == "":
                start = max(size - int(m.group(2)), 0)
            else:
                start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            if start > end or start >= size:
                resp = HttpResponse(status=416)
                resp["Content-Range"] = f"bytes */{size}"
                return resp
            status = 206
    length = end - start + 1

    def chunks():
        with open(path, "rb") as fh:
            fh.seek(start)
            left = length
            while left > 0:
                data = fh.read(min(64 * 1024, left))
                if not data:
                    break
                left -= len(data)
                yield data

    resp = StreamingHttpResponse(chunks(), status=status, content_type=content_type)
    resp["Content-Length"] = str(length)
    resp["Accept-Ranges"] = "bytes"
    resp["Cache-Control"] = "private, max-age=3600"
    if status == 206:
        resp["Content-Range"] = f"bytes {start}-{end}/{size}"
    return resp


@login_required
def story_audio(request, pk):
    story = get_object_or_404(Story, pk=pk, status="ready")
    if not story.audio:
        raise Http404
    return _file_response(request, story.audio.path, "audio/mpeg")


@login_required
def song_audio(request, pk):
    story = get_object_or_404(Story, pk=pk, status="ready")
    if not story.song_audio:
        raise Http404
    return _file_response(request, story.song_audio.path, "audio/mpeg")


@login_required
def music_file(request, style):
    if style not in music.STYLES:
        raise Http404
    return _file_response(request, music.ensure(style), "audio/wav")
