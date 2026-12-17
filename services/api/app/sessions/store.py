import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cache

from app.perception.cache import shared_cache
from app.perception.config import load_settings
from app.schemas import MatchReport


@dataclass(frozen=True)
class Session:
    id: str
    expires_at: float
    documents: tuple[str, ...]
    report: MatchReport


class SessionStore:
    def __init__(
        self,
        lifetime_seconds: float,
        forget: Callable[[str], None],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._lifetime = lifetime_seconds
        self._forget = forget
        self._clock = clock
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        self.purge()
        with self._lock:
            return len(self._sessions)

    def new_id(self) -> str:
        return secrets.token_urlsafe(16)

    def save(self, session_id: str, documents: tuple[str, ...], report: MatchReport) -> Session:
        self.purge()
        session = Session(session_id, self._clock() + self._lifetime, documents, report)
        with self._lock:
            self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        self.purge()
        with self._lock:
            return self._sessions.get(session_id)

    def update(self, session_id: str, report: MatchReport) -> Session | None:
        self.purge()
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            updated = replace(session, report=report)
            self._sessions[session_id] = updated
            return updated

    def delete(self, session_id: str) -> bool:
        with self._lock:
            session = self._sessions.pop(session_id, None)
        if session is None:
            return False
        self._release(session)
        return True

    def purge(self) -> None:
        now = self._clock()
        with self._lock:
            expired = [session for session in self._sessions.values() if session.expires_at <= now]
            for session in expired:
                del self._sessions[session.id]
        for session in expired:
            self._release(session)

    def _release(self, session: Session) -> None:
        with self._lock:
            still_used = {key for other in self._sessions.values() for key in other.documents}
        for key in session.documents:
            if key not in still_used:
                self._forget(key)


@cache
def shared_store() -> SessionStore:
    return SessionStore(
        lifetime_seconds=load_settings().session_lifetime_minutes * 60,
        forget=shared_cache().forget,
    )
