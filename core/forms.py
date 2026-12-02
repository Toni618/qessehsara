import random

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator

from . import choices as C
from .models import EmailOTP

User = get_user_model()

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
RANDOM = ("?", "🎲 تصادفی")


def _pending(qs):
    """کاربران ثبت‌نام‌شده که هنوز کد را تأیید نکرده‌اند (قابل جایگزینی)."""
    return [u for u in qs if not u.is_active and not u.is_staff and EmailOTP.objects.filter(user=u).exists()]


def _taken(qs):
    return any(u not in _pending(qs) for u in qs)


class RegisterForm(forms.Form):
    username = forms.CharField(
        label="نام کاربری", min_length=3, max_length=30,
        validators=[RegexValidator(r"^[A-Za-z0-9_]+$", "فقط حروف انگلیسی، عدد و _ مجاز است.")],
        widget=forms.TextInput(attrs={"autocomplete": "username", "dir": "ltr"}),
    )
    email = forms.EmailField(
        label="ایمیل (کد تأیید به آن ارسال می‌شود)",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "dir": "ltr"}),
    )
    password1 = forms.CharField(
        label="رمز عبور", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "dir": "ltr"}),
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "dir": "ltr"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"]
        if _taken(list(User.objects.filter(username__iexact=username))):
            raise forms.ValidationError("این نام کاربری قبلاً گرفته شده است.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if _taken(list(User.objects.filter(email__iexact=email))):
            raise forms.ValidationError("با این ایمیل قبلاً ثبت‌نام شده است.")
        return email

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "رمزها یکسان نیستند.")
        elif p1:
            try:
                validate_password(p1, user=User(username=data.get("username", ""), email=data.get("email", "")))
            except forms.ValidationError as exc:
                self.add_error("password1", exc)
        return data

    def save(self):
        d = self.cleaned_data
        for user in _pending(list(User.objects.filter(username__iexact=d["username"]))
                             + list(User.objects.filter(email__iexact=d["email"]))):
            user.delete()
        return User.objects.create_user(d["username"], d["email"], d["password1"], is_active=False)


class LoginForm(forms.Form):
    identifier = forms.CharField(
        label="نام کاربری یا ایمیل", max_length=254,
        widget=forms.TextInput(attrs={"autocomplete": "username", "dir": "ltr"}),
    )
    password = forms.CharField(
        label="رمز عبور", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "dir": "ltr"}),
    )


class OTPForm(forms.Form):
    code = forms.CharField(
        label="کد ۶ رقمی", max_length=12,
        widget=forms.TextInput(attrs={"autocomplete": "one-time-code", "inputmode": "numeric", "dir": "ltr",
                                      "placeholder": "------", "autofocus": "autofocus"}),
    )

    def clean_code(self):
        code = self.cleaned_data["code"].translate(_DIGITS).replace(" ", "")
        if not (code.isdigit() and len(code) == 6):
            raise forms.ValidationError("کد باید ۶ رقم باشد.")
        return code


class GenerateForm(forms.Form):
    """ادمین فقط گزینه‌ها را انتخاب می‌کند؛ هوش مصنوعی قصه را می‌نویسد."""

    genre = forms.ChoiceField(label="ژانر", choices=[RANDOM] + C.GENRES, initial="?")
    setting = forms.ChoiceField(label="فضای قصه", choices=[RANDOM] + C.SETTINGS, initial="?")
    hero = forms.ChoiceField(label="قهرمان", choices=[RANDOM] + C.HEROES, initial="?")
    tone = forms.ChoiceField(label="حال‌وهوا", choices=[RANDOM] + C.TONES, initial="?")
    length = forms.ChoiceField(label="طول قصه", choices=C.LENGTHS, initial="medium")
    audience = forms.ChoiceField(label="مخاطب", choices=C.AUDIENCES, initial="kids")
    voice = forms.ChoiceField(label="گوینده", choices=C.VOICES, initial=C.VOICES[0][0])
    with_song = forms.BooleanField(label="آواز / ترانه هم داشته باشد", required=False, initial=True)

    def resolved(self) -> dict:
        d = dict(self.cleaned_data)
        for key, options in (("genre", C.GENRES), ("setting", C.SETTINGS), ("hero", C.HEROES), ("tone", C.TONES)):
            if d[key] == "?":
                d[key] = random.choice(options)[0]
        if d["genre"] == "romance" and d["audience"] == "kids":
            d["audience"] = "adults"
        if d["genre"] == "lullaby" and self.cleaned_data["tone"] == "?":
            d["tone"] = "calm"
        return d
