import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.normalise.normalise import UNKNOWN, SkillMention
from app.schemas import Experience

FIXTURES = Path(__file__).resolve().parents[4] / "shared" / "fixtures"


def mention(
    skill_id: str,
    confidence: float = 0.95,
    ocr: float = 1.0,
    must_have: bool = True,
    text: str | None = None,
) -> SkillMention:
    return SkillMention(
        skill_id=skill_id,
        text=text or skill_id,
        confidence=confidence,
        ocr_confidence=ocr,
        must_have=must_have,
        matched_by=None if skill_id == UNKNOWN else "synonym",
        similarity=None,
    )


@dataclass(frozen=True)
class Case:
    cv: list[SkillMention]
    posting: list[SkillMention]
    experience: Experience


CASES = {
    "junior-data-analyst": Case(
        cv=[mention("python", 0.98), mention("excel", 0.93)],
        posting=[mention("python"), mention("sql"), mention("pandas"), mention("tableau")],
        experience=Experience(match=True, source="extracted", required_years=0, found_years=None),
    ),
    "backend-developer": Case(
        cv=[mention("django", 0.97), mention("postgresql", 0.96), mention("git", 0.95)],
        posting=[
            mention("python"),
            mention("sql"),
            mention("git"),
            mention("docker", must_have=False),
        ],
        experience=Experience(match=True, source="extracted", required_years=1, found_years=2),
    ),
    "junior-backend-docker": Case(
        cv=[mention("python", 0.98), mention("sql", 0.95), mention("docker", 0.62)],
        posting=[mention("python"), mention("sql"), mention("docker")],
        experience=Experience(match=True, source="extracted", required_years=1, found_years=1),
    ),
}


def fixture_report(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / "reports" / f"{name}.json").read_text(encoding="utf-8"))
