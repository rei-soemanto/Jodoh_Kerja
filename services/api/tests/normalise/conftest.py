import math

import numpy as np
import pytest

from app.normalise.config import SKILLS_FILE, SYNONYMS_FILE, NormaliseSettings
from app.normalise.lexicon import Lexicon, load_lexicon
from app.normalise.normalise import SkillIndex
from app.perception.results import Phrase

WIDTH = 2048
THRESHOLD = 0.84
SETTINGS = NormaliseSettings(similarity_threshold=THRESHOLD, minimum_embedding_words=2)


class FakeEmbedder:
    def __init__(self, near: dict[str, tuple[str, float]]) -> None:
        self.near = {
            text.casefold(): (target.casefold(), score) for text, (target, score) in near.items()
        }
        self.columns: dict[str, int] = {}
        self.calls: list[list[str]] = []

    def column(self, text: str) -> int:
        return self.columns.setdefault(text.casefold(), len(self.columns))

    def vector(self, text: str) -> np.ndarray:
        row = np.zeros(WIDTH, dtype=np.float32)
        key = text.casefold()
        if key in self.near:
            target, score = self.near[key]
            row[self.column(target)] = score
            row[self.column(key)] = math.sqrt(1 - score * score)
        else:
            row[self.column(key)] = 1.0
        return row

    def __call__(self, texts: list[str]) -> np.ndarray:
        self.calls.append(list(texts))
        return np.array([self.vector(text) for text in texts]).reshape(len(texts), WIDTH)


@pytest.fixture(scope="session")
def lexicon() -> Lexicon:
    return load_lexicon(SKILLS_FILE, SYNONYMS_FILE)


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder(
        {
            "Amazon Cloud": ("Amazon Web Services", 0.92),
            "keamanan sistem informasi": ("keamanan informasi", 0.95),
            "Phoenix Framework": ("Node.js", 0.81),
            "Svelte": ("React", 0.75),
            "Apps": ("aplikasi Android", 0.85),
        }
    )


@pytest.fixture
def index(lexicon: Lexicon, embedder: FakeEmbedder) -> SkillIndex:
    return SkillIndex(lexicon, embedder, SETTINGS)


def phrase(
    text: str,
    confidence: float = 0.9,
    must_have: bool = True,
    ocr_confidence: float = 1.0,
) -> Phrase:
    return Phrase(
        text=text,
        label="skill",
        confidence=confidence,
        source="posting",
        ocr_confidence=ocr_confidence,
        must_have=must_have,
    )
