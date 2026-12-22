import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

SHARED = Path(__file__).resolve().parents[4] / "shared"


@dataclass(frozen=True)
class PerceptionSettings:
    uncertain_threshold: float
    minimum_cv_skills: int
    ocr_resize_factor: float
    session_lifetime_minutes: float
    cache_entries: int
    sweep_seconds: float
    name_match_confidence: float
    name_mention_confidence: float
    soft_skill_confidence: float


@cache
def load_settings() -> PerceptionSettings:
    data = json.loads((SHARED / "config.json").read_text(encoding="utf-8"))
    return PerceptionSettings(
        uncertain_threshold=data["uncertainThreshold"],
        minimum_cv_skills=data["minimumCvSkills"],
        ocr_resize_factor=data["ocrResizeFactor"],
        session_lifetime_minutes=data["sessionLifetimeMinutes"],
        cache_entries=data["perceptionCacheEntries"],
        sweep_seconds=data["sessionSweepSeconds"],
        name_match_confidence=data["nameMatchConfidence"],
        name_mention_confidence=data["nameMentionConfidence"],
        soft_skill_confidence=data["softSkillConfidence"],
    )
