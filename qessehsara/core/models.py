from django.conf import settings
from django.db import models
from django.utils import timezone

from . import choices as C


class Story(models.Model):
    STATUS = [
        ("pending", "در صف"),
        ("working", "در حال ساخت"),
        ("ready", "آماده"),
        ("failed", "ناموفق"),
    ]

    title = models.CharField("عنوان", max_length=200, blank=True)
    genre = models.CharField("ژانر", max_length=20, choices=C.GENRES)
    setting = models.CharField("فضا", max_length=20, choices=C.SETTINGS)
    hero = models.CharField("قهرمان", max_length=20, choices=C.HEROES)
    tone = models.CharField("حال‌وهوا", max_length=20, choices=C.TONES)
    length = models.CharField("طول", max_length=10, choices=C.LENGTHS)
    audience = models.CharField("مخاطب", max_length=10, choices=C.AUDIENCES)
    voice = models.CharField("گوینده", max_length=40, choices=C.VOICES)
    with_song = models.BooleanField("آواز", default=True)

    text = models.TextField("متن قصه", blank=True)
    song_title = models.CharField("عنوان آواز", max_length=200, blank=True)
    song_lyrics = models.TextField("متن آواز", blank=True)

    audio = models.FileField("صدای قصه", upload_to="stories/", blank=True)
    song_audio = models.FileField("صدای آواز", upload_to="songs/", blank=True)
    audio_note = models.CharField(max_length=200, blank=True)

    source = models.CharField(max_length=10, default="ai")  # ai | local
    status = models.CharField(max_length=10, choices=STATUS, default="pending", db_index=True)
    error = models.CharField(max_length=300, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="stories"
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "قصه"
        verbose_name_plural = "قصه‌ها"

    def __str__(self):
        return self.title or f"قصه #{self.pk}"

    @property
    def genre_label(self):
        return C.GENRE_LABEL.get(self.genre, self.genre)

    @property
    def genre_emoji(self):
        return C.GENRE_EMOJI.get(self.genre, "📖")

    @property
    def is_busy(self):
        return self.status in ("pending", "working")


class EmailOTP(models.Model):
    """کد یک‌بارمصرف ایمیلی (فقط هش آن ذخیره می‌شود)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_otp")
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(default=timezone.now)
    attempts = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f"OTP({self.user_id})"
