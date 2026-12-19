from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Counts:
    right: int = 0
    wrong: int = 0
    missed: int = 0

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(
            self.right + other.right, self.wrong + other.wrong, self.missed + other.missed
        )

    @property
    def precision(self) -> float:
        found = self.right + self.wrong
        return self.right / found if found else 0.0

    @property
    def recall(self) -> float:
        wanted = self.right + self.missed
        return self.right / wanted if wanted else 0.0

    @property
    def f1(self) -> float:
        total = 2 * self.right + self.wrong + self.missed
        return 2 * self.right / total if total else 0.0


def compare_sets(found: set, gold: set) -> Counts:
    return Counts(len(found & gold), len(found - gold), len(gold - found))


def total(counts: Iterable[Counts]) -> Counts:
    return sum(counts, Counts())


def score_row(counts: Counts) -> dict[str, float | int]:
    return {
        "right": counts.right,
        "wrong": counts.wrong,
        "missed": counts.missed,
        "precision": round(counts.precision, 4),
        "recall": round(counts.recall, 4),
        "f1": round(counts.f1, 4),
    }
