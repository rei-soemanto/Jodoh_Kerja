import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SHARED = ROOT / "shared"
SKILLS_FILE = ROOT / "data" / "skills" / "skills.json"
SOFT_SKILLS_FILE = ROOT / "data" / "skills" / "soft-skills.json"
TOOL_NAMES_FILE = ROOT / "data" / "skills" / "tool-names.json"
SYNONYMS_FILE = ROOT / "data" / "synonyms" / "indonesian.json"
CALIBRATION_FILE = ROOT / "data" / "synonyms" / "calibration.json"


@dataclass(frozen=True)
class NormaliseSettings:
    similarity_threshold: float
    minimum_embedding_words: int


@cache
def load_settings() -> NormaliseSettings:
    data = json.loads((SHARED / "normalise.json").read_text(encoding="utf-8"))
    return NormaliseSettings(
        similarity_threshold=data["similarityThreshold"],
        minimum_embedding_words=data["minimumEmbeddingWords"],
    )
