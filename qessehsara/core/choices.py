"""گزینه‌هایی که ادمین می‌تواند انتخاب کند. هوش مصنوعی بقیه‌ی کار را انجام می‌دهد."""

GENRES = [
    ("fairy", "افسانه و پریان"),
    ("adventure", "ماجراجویی"),
    ("moral", "حکایت پندآموز"),
    ("lullaby", "قصه‌ی شب‌بخیر"),
    ("epic", "حماسی و پهلوانی"),
    ("humor", "طنز و خنده"),
    ("mystery", "معمایی و رازآلود"),
    ("scifi", "علمی‌تخیلی"),
    ("romance", "عاشقانه"),
]
GENRE_EMOJI = {
    "fairy": "🧚", "adventure": "🧭", "moral": "📜", "lullaby": "🌙", "epic": "⚔️",
    "humor": "😄", "mystery": "🗝️", "scifi": "🚀", "romance": "🌹",
}

SETTINGS = [
    ("mountain", "کوهستان"),
    ("desert", "کویر"),
    ("forest", "جنگل‌های شمال"),
    ("sea", "دریا و جنوب"),
    ("village", "روستا"),
    ("bazaar", "بازار قدیمی"),
    ("castle", "قلعه و کاخ"),
    ("isfahan", "اصفهان قدیم"),
]

HEROES = [
    ("child", "کودک کنجکاو"),
    ("brave_girl", "دختر شجاع"),
    ("simple_boy", "پسر ساده‌دل"),
    ("wise_elder", "پیرمرد خردمند"),
    ("kind_granny", "پیرزن مهربان"),
    ("prince", "شاهزاده‌ی جوان"),
    ("shepherd", "چوپان نیک‌دل"),
    ("animal", "حیوان سخنگو"),
    ("warrior", "پهلوان دلیر"),
]

TONES = [
    ("calm", "آرام و شبانه"),
    ("joyful", "شاد و پرانرژی"),
    ("epic", "حماسی و باشکوه"),
    ("mysterious", "پررمز و راز"),
]

LENGTHS = [
    ("short", "کوتاه (حدود ۳ دقیقه)"),
    ("medium", "متوسط (حدود ۶ دقیقه)"),
    ("long", "بلند (حدود ۱۰ دقیقه)"),
]
LENGTH_WORDS = {"short": 450, "medium": 900, "long": 1500}

AUDIENCES = [
    ("kids", "کودکان"),
    ("teens", "نوجوانان"),
    ("adults", "بزرگسالان"),
]

VOICES = [
    ("fa-IR-DilaraNeural", "صدای زن (گرم و مهربان)"),
    ("fa-IR-FaridNeural", "صدای مرد (گرم و عمیق)"),
]

# لحن صدا و آواز برای هر حالت (سرعت و زیر/بمی صدا برای edge-tts)
NARRATION_STYLE = {
    "calm": {"rate": "-12%", "pitch": "-2Hz"},
    "joyful": {"rate": "+0%", "pitch": "+2Hz"},
    "epic": {"rate": "-5%", "pitch": "-4Hz"},
    "mysterious": {"rate": "-10%", "pitch": "-3Hz"},
}
SONG_STYLE = {
    "calm": {"rate": "-28%", "pitch": "+4Hz"},
    "joyful": {"rate": "-8%", "pitch": "+8Hz"},
    "epic": {"rate": "-18%", "pitch": "-2Hz"},
    "mysterious": {"rate": "-24%", "pitch": "+0Hz"},
}

GENRE_LABEL = dict(GENRES)
SETTING_LABEL = dict(SETTINGS)
HERO_LABEL = dict(HEROES)
TONE_LABEL = dict(TONES)
LENGTH_LABEL = dict(LENGTHS)
AUDIENCE_LABEL = dict(AUDIENCES)
VOICE_LABEL = dict(VOICES)
