"""ساخت قصه با هوش مصنوعی (Anthropic یا هر سرویس سازگار با OpenAI)."""
import json
import logging
import re
import urllib.error
import urllib.request

from django.conf import settings

from . import choices as C
from . import local_stories

logger = logging.getLogger(__name__)


class AIError(Exception):
    pass


def configured() -> bool:
    return bool(settings.AI_API_KEY)


def describe() -> str:
    if not configured():
        return "کلید هوش مصنوعی تنظیم نشده؛ از موتور ساده‌ی محلی استفاده می‌شود."
    return f"هوش مصنوعی فعال: {settings.AI_PROVIDER} / {settings.AI_MODEL}"


SYSTEM_PROMPT = """You are a master Persian storyteller (قصه‌گو) with a warm, grandparent-like voice.
Write in fluent, natural, beautiful Persian (Farsi). Your text will be READ ALOUD by a text-to-speech voice, so:
- No markdown, no headings inside the story, no emojis, no parentheses, no stage directions.
- Do not use Latin letters or digits; write numbers in words.
- Use short to medium sentences and natural punctuation (، . ؟ !) so the narrator can breathe.
- Separate paragraphs with a blank line.
- Open in the classic Iranian way when it fits (e.g. «یکی بود، یکی نبود»), and close with a gentle traditional-style ending.
- Draw on the spirit of Iranian folk tales, poetry and culture, but make the story ORIGINAL; never copy existing stories, songs or poems.
- Keep the content strictly appropriate for the requested audience (gentle and safe for children).
Follow the requested output format exactly."""


def build_prompt(story):
    words = C.LENGTH_WORDS.get(story.length, 900)
    lines = [
        "Write an original Persian story with these properties:",
        f"- Genre: {C.GENRE_LABEL.get(story.genre, story.genre)}",
        f"- Setting: {C.SETTING_LABEL.get(story.setting, story.setting)}",
        f"- Main character: {C.HERO_LABEL.get(story.hero, story.hero)} (invent a fitting Persian name)",
        f"- Mood: {C.TONE_LABEL.get(story.tone, story.tone)}",
        f"- Audience: {C.AUDIENCE_LABEL.get(story.audience, story.audience)}",
        f"- Length: about {words} Persian words",
        "",
        "Output format — use exactly these marker lines, each alone on its own line, and nothing outside them:",
        "===TITLE===",
        "(a short, charming Persian title, no quotes)",
        "===STORY===",
        "(the story text)",
    ]
    if story.with_song:
        lines += [
            "===SONG_TITLE===",
            "(a short Persian title for the song)",
            "===SONG===",
            "(an original singable song that fits the story: 8 to 12 short lines in simple rhymed couplets, "
            + ("a gentle lullaby" if story.tone == "calm" else "matching the mood")
            + ", plain text, one line per verse line)",
        ]
    return SYSTEM_PROMPT, "\n".join(lines)


def _http_json(url, payload, headers, timeout=300):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        body = exc.read()[:300].decode("utf-8", "replace")
        raise AIError(f"خطای سرویس هوش مصنوعی (HTTP {exc.code}): {body}") from None
    except urllib.error.URLError as exc:
        raise AIError(f"اتصال به سرویس هوش مصنوعی ممکن نشد: {exc.reason}") from None
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise AIError(f"پاسخ نامعتبر یا timeout از سرویس هوش مصنوعی: {exc.__class__.__name__}") from None


def _call(system, user, words):
    if settings.AI_PROVIDER == "anthropic":
        data = _http_json(
            f"{settings.AI_BASE_URL}/v1/messages",
            {
                "model": settings.AI_MODEL,
                "max_tokens": min(16000, int(words * 5) + 2000),
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
            {"x-api-key": settings.AI_API_KEY, "anthropic-version": "2023-06-01"},
        )
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    data = _http_json(
        f"{settings.AI_BASE_URL}/chat/completions",
        {
            "model": settings.AI_MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        },
        {"Authorization": f"Bearer {settings.AI_API_KEY}"},
    )
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise AIError("ساختار پاسخ سرویس هوش مصنوعی نامنتظره بود.") from None


def parse(raw: str, want_song: bool) -> dict:
    parts = re.split(r"^\s*===([A-Z_]+)===\s*$", raw, flags=re.M)
    found = {}
    for i in range(1, len(parts) - 1, 2):
        found[parts[i]] = parts[i + 1].strip()
    title = found.get("TITLE", "").strip(" \"«»\n")
    text = found.get("STORY", "")
    if len(text) < 150:
        raise AIError("متن قصه از مدل دریافت نشد یا خیلی کوتاه بود.")
    return {
        "title": title[:200] or "قصه‌ی تازه",
        "story": text,
        "song_title": found.get("SONG_TITLE", "").strip(" \"«»\n")[:200] if want_song else "",
        "song_lyrics": found.get("SONG", "") if want_song else "",
    }


def generate_story(story) -> dict:
    """دیکشنری title/story/song_title/song_lyrics/source را برمی‌گرداند."""
    if not configured():
        data = local_stories.generate(story)
        data["source"] = "local"
    else:
        system, user = build_prompt(story)
        words = C.LENGTH_WORDS.get(story.length, 900)
        last = None
        for attempt in range(2):
            try:
                data = parse(_call(system, user, words), story.with_song)
                data["source"] = "ai"
                break
            except AIError as exc:
                last = exc
                logger.warning("AI attempt %s failed: %s", attempt + 1, exc)
        else:
            raise last
    if not story.with_song:
        data["song_title"], data["song_lyrics"] = "", ""
    return data
