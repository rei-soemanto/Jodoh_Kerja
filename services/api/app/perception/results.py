from dataclasses import dataclass
from typing import Literal

from app.schemas import ReportWarning

PhraseSource = Literal["cv", "posting"]


@dataclass(frozen=True)
class TokenPrediction:
    label: str
    score: float
    start: int
    end: int


@dataclass(frozen=True)
class OcrPiece:
    text: str
    confidence: float
    left: float
    top: float
    bottom: float


@dataclass(frozen=True)
class Phrase:
    text: str
    label: str
    confidence: float
    source: PhraseSource
    ocr_confidence: float = 1.0
    must_have: bool = True


@dataclass(frozen=True)
class Extraction:
    phrases: list[Phrase]
    experience_years: float | None
    warnings: list[ReportWarning]
    practice: str | None = None
    names: tuple[Phrase, ...] = ()


class UnreadableDocument(Exception):
    pass
