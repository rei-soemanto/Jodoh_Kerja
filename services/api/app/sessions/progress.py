import threading
from functools import cache
from typing import Literal

Step = Literal["reading_cv", "reading_posting", "matching", "chance", "suggestions"]


class ProgressBoard:
    def __init__(self) -> None:
        self._steps: dict[str, Step] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        with self._lock:
            return len(self._steps)

    def move(self, key: str, step: Step) -> None:
        with self._lock:
            self._steps[key] = step

    def step(self, key: str) -> Step | None:
        with self._lock:
            return self._steps.get(key)

    def finish(self, key: str) -> None:
        with self._lock:
            self._steps.pop(key, None)


@cache
def shared_board() -> ProgressBoard:
    return ProgressBoard()
