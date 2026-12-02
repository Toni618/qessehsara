"""ساخت قصه در پس‌زمینه: متن (هوش مصنوعی) ← صدای گوینده ← آواز ← موسیقی."""
import logging
import threading

from django.conf import settings
from django.db import connections

from . import ai, music, tts
from . import choices as C
from .models import Story

logger = logging.getLogger(__name__)
_slots = threading.Semaphore(2)

BROWSER_NOTE = "سرویس صدا در دسترس نبود؛ متن با صدای مرورگر خوانده می‌شود."


def start(story_id: int) -> None:
    threading.Thread(target=_run, args=(story_id,), daemon=True, name=f"story-{story_id}").start()


def _run(story_id: int) -> None:
    try:
        with _slots:
            _generate(story_id)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Story %s generation failed", story_id)
        msg = (str(exc) or exc.__class__.__name__)[:280]
        Story.objects.filter(pk=story_id).update(status="failed", error=msg)
    finally:
        connections.close_all()


def _generate(story_id: int) -> None:
    story = Story.objects.get(pk=story_id)
    story.status, story.error = "working", ""
    story.save(update_fields=["status", "error"])

    data = ai.generate_story(story)
    story.title = data["title"]
    story.text = data["story"]
    story.song_title = data["song_title"]
    story.song_lyrics = data["song_lyrics"]
    story.source = data["source"]
    story.save()

    media = settings.MEDIA_ROOT
    notes = []

    # صدای راوی
    style = C.NARRATION_STYLE.get(story.tone, C.NARRATION_STYLE["calm"])
    ok, err = tts.synthesize(tts.clean_text(story.text), story.voice, media / "stories" / f"{story.pk}.mp3",
                             rate=style["rate"], pitch=style["pitch"])
    if ok:
        story.audio.name = f"stories/{story.pk}.mp3"
    else:
        notes.append(BROWSER_NOTE)
        logger.warning("Narration TTS failed for story %s: %s", story.pk, err)

    # آواز
    if story.with_song and story.song_lyrics.strip():
        sstyle = C.SONG_STYLE.get(story.tone, C.SONG_STYLE["calm"])
        lines = [ln.strip() for ln in story.song_lyrics.splitlines() if ln.strip()]
        sung = " ...\n".join(lines) + " ..."
        ok, err = tts.synthesize(tts.clean_text(sung), story.voice, media / "songs" / f"{story.pk}.mp3",
                                 rate=sstyle["rate"], pitch=sstyle["pitch"])
        if ok:
            story.song_audio.name = f"songs/{story.pk}.mp3"
        elif BROWSER_NOTE not in notes:
            notes.append(BROWSER_NOTE)
        music.ensure(story.tone)

    story.audio_note = " ".join(notes)[:200]
    story.status = "ready"
    story.save()
