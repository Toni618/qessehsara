"""تبدیل متن به صدا با edge-tts (صداهای عصبی فارسی: دلارا و فرید)."""
import asyncio
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    text = re.sub(r"[*_#>`~=]+", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def synthesize(text: str, voice: str, out_path, rate: str = "+0%", pitch: str = "+0Hz", timeout: int = 900):
    """(ok, error_message) برمی‌گرداند و هرگز استثنا پرتاب نمی‌کند."""
    try:
        import edge_tts
    except ImportError:
        return False, "edge-tts نصب نیست"

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".part")

    async def go():
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        await asyncio.wait_for(comm.save(str(tmp)), timeout)

    try:
        asyncio.run(go())
        if not tmp.exists() or tmp.stat().st_size < 1024:
            raise RuntimeError("خروجی صدا خالی بود")
        tmp.replace(out)
        return True, ""
    except Exception as exc:  # noqa: BLE001
        logger.warning("TTS failed: %s", exc)
        tmp.unlink(missing_ok=True)
        return False, (str(exc) or exc.__class__.__name__)[:150]
