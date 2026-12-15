from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any

import numpy as np

from app.perception.ocr import OcrReader
from app.perception.results import OcrPiece, TokenPrediction

CV_MODEL = "Yousef-Awad/cv-parser-roberta-v2"
SKILL_MODEL = "jjzha/jobbert_skill_extraction"
KNOWLEDGE_MODEL = "jjzha/jobbert_knowledge_extraction"
OCR_LANGUAGES = ["id", "en"]

Tagger = Callable[[list[str]], list[list[TokenPrediction]]]


@dataclass(frozen=True)
class Models:
    cv: Tagger
    skill: Tagger
    knowledge: Tagger
    ocr: OcrReader


def token_tagger(name: str) -> Tagger:
    from transformers import pipeline

    classifier = pipeline(
        "token-classification", model=name, aggregation_strategy="none", device="cpu"
    )

    def tag(segments: list[str]) -> list[list[TokenPrediction]]:
        if not segments:
            return []
        outputs = classifier(segments, ignore_labels=[])
        return [
            [
                TokenPrediction(
                    label=str(token["entity"]),
                    score=float(token["score"]),
                    start=int(token["start"]),
                    end=int(token["end"]),
                )
                for token in output
            ]
            for output in outputs
        ]

    return tag


def piece_from(box: Sequence[Sequence[float]], text: str, confidence: float) -> OcrPiece:
    xs = [float(point[0]) for point in box]
    ys = [float(point[1]) for point in box]
    return OcrPiece(
        text=text, confidence=float(confidence), left=min(xs), top=min(ys), bottom=max(ys)
    )


def ocr_reader() -> OcrReader:
    import easyocr

    reader = easyocr.Reader(OCR_LANGUAGES, gpu=False, verbose=False)

    def read(image: np.ndarray) -> list[OcrPiece]:
        results: list[Any] = reader.readtext(image, detail=1, paragraph=False)
        return [piece_from(box, text, confidence) for box, text, confidence in results]

    return read


@cache
def load_models() -> Models:
    return Models(
        cv=token_tagger(CV_MODEL),
        skill=token_tagger(SKILL_MODEL),
        knowledge=token_tagger(KNOWLEDGE_MODEL),
        ocr=ocr_reader(),
    )
