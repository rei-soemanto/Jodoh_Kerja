import json
from dataclasses import dataclass
from pathlib import Path

from app.normalise.config import CALIBRATION_FILE, load_settings
from app.normalise.lexicon import resolve
from app.normalise.normalise import UNKNOWN, SkillIndex, shared_index

FIRST_THRESHOLD = 0.70
LAST_THRESHOLD = 0.99
STEP = 0.01


@dataclass(frozen=True)
class Case:
    text: str
    skill_id: str


@dataclass(frozen=True)
class Score:
    threshold: float
    correct: int
    wrong: int
    total: int

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0


def load_cases(path: Path) -> list[Case]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Case(item["text"], item["skill"]) for item in data["phrases"]]


def embedding_cases(index: SkillIndex, cases: list[Case]) -> list[Case]:
    return [
        case
        for case in cases
        if resolve(index.lexicon, case.text).skill_id is None and index.embeddable(case.text)
    ]


def thresholds() -> list[float]:
    count = round((LAST_THRESHOLD - FIRST_THRESHOLD) / STEP)
    return [round(FIRST_THRESHOLD + STEP * step, 2) for step in range(count + 1)]


def sweep(index: SkillIndex, cases: list[Case], candidates: list[float]) -> list[Score]:
    nearest = index.closest([case.text for case in cases])
    scores: list[Score] = []
    for threshold in candidates:
        found = [
            closest.skill_id if closest.similarity >= threshold else UNKNOWN for closest in nearest
        ]
        correct = sum(skill == case.skill_id for skill, case in zip(found, cases, strict=True))
        wrong = sum(
            skill not in (case.skill_id, UNKNOWN) for skill, case in zip(found, cases, strict=True)
        )
        scores.append(Score(threshold, correct, wrong, len(cases)))
    return scores


def best_threshold(scores: list[Score]) -> Score:
    safe = [score for score in scores if score.wrong == 0] or scores
    most = max(score.correct for score in safe)
    tied = [score for score in safe if score.correct == most]
    return tied[len(tied) // 2]


def report(index: SkillIndex, cases: list[Case]) -> None:
    usable = embedding_cases(index, cases)
    for case in cases:
        if case not in usable:
            piece = resolve(index.lexicon, case.text)
            found = piece.skill_id or UNKNOWN
            method = piece.matched_by or "one word, not embedded"
            print(f"skipped, {method}: {case.text} -> {found} (expected {case.skill_id})")
    nearest = index.closest([case.text for case in usable])
    for case, found in zip(usable, nearest, strict=True):
        closest = f"closest {found.skill_id:22} expected {case.skill_id}"
        print(f"{found.similarity:.3f}  {case.text!r:40} {closest}")
    scores = sweep(index, usable, thresholds())
    for score in scores:
        accuracy = f"accuracy {score.accuracy:.3f}"
        print(f"threshold {score.threshold:.2f}  {accuracy}  wrong matches {score.wrong}")
    best = best_threshold(scores)
    current = load_settings().similarity_threshold
    print(f"best threshold {best.threshold:.2f} ({best.correct}/{best.total}); current {current}")


if __name__ == "__main__":
    report(shared_index(), load_cases(CALIBRATION_FILE))
