import hashlib
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from functools import cache

from app.perception.config import load_settings
from app.perception.results import Extraction


def document_key(kind: str, source: bytes | str) -> str:
    data = source if isinstance(source, bytes) else source.encode("utf-8")
    return f"{kind}:{hashlib.sha256(data).hexdigest()}"


class PerceptionCache:
    def __init__(
        self,
        lifetime_seconds: float,
        max_entries: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._lifetime = lifetime_seconds
        self._max_entries = max_entries
        self._clock = clock
        self._entries: OrderedDict[str, tuple[float, Extraction]] = OrderedDict()
        self._lock = threading.Lock()

    def __len__(self) -> int:
        with self._lock:
            self._drop_expired(self._clock())
            return len(self._entries)

    def remember(self, key: str, compute: Callable[[], Extraction]) -> Extraction:
        with self._lock:
            self._drop_expired(self._clock())
            entry = self._entries.get(key)
            if entry is not None:
                self._entries.move_to_end(key)
                return entry[1]
        value = compute()
        with self._lock:
            self._entries[key] = (self._clock() + self._lifetime, value)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
        return value

    def forget(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)

    def purge(self) -> None:
        with self._lock:
            self._drop_expired(self._clock())

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def _drop_expired(self, now: float) -> None:
        expired = [key for key, (expires, _) in self._entries.items() if expires <= now]
        for key in expired:
            del self._entries[key]


@cache
def shared_cache() -> PerceptionCache:
    settings = load_settings()
    return PerceptionCache(
        lifetime_seconds=settings.session_lifetime_minutes * 60,
        max_entries=settings.cache_entries,
    )
