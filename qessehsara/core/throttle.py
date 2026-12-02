"""محدودیت ساده‌ی تعداد تلاش (ضد brute-force) بر پایه‌ی کش جنگو."""
from django.core.cache import cache


def hit(key: str, window: int) -> int:
    cache.add(key, 0, window)
    try:
        return cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)
        return 1


def count(key: str) -> int:
    return cache.get(key, 0)


def blocked(key: str, limit: int) -> bool:
    return count(key) >= limit


def reset(key: str) -> None:
    cache.delete(key)
