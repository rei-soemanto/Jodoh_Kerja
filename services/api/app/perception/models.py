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
EMBEDDING_MODEL = "LazarusNLP/all-indo-e5-small-v3"
EMBEDDING_MAX_TOKENS = 128
EMBEDDING_BATCH = 64
OCR_LANGUAGES = ["id", "en"]

Tagger = Callable[[list[str]], list[list[TokenPrediction]]]
Embedder = Callable[[list[str]], np.ndarray]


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


def sentence_embedder(name: str) -> Embedder:
    import torch
    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(name)
    model = AutoModel.from_pretrained(name)
    model.eval()
    width = int(model.config.hidden_size)

    def embed(texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, width), dtype=np.float32)
        rows: list[np.ndarray] = []
        for start in range(0, len(texts), EMBEDDING_BATCH):
            batch = tokenizer(
                texts[start : start + EMBEDDING_BATCH],
                padding=True,
                truncation=True,
                max_length=EMBEDDING_MAX_TOKENS,
                return_tensors="pt",
            )
            with torch.inference_mode():
                hidden = model(**batch).last_hidden_state
            mask = batch["attention_mask"].unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
            rows.append(pooled.numpy())
        return np.concatenate(rows).astype(np.float32)

    return embed


@cache
def load_embedder() -> Embedder:
    return sentence_embedder(EMBEDDING_MODEL)


@cache
def load_models() -> Models:
    return Models(
        cv=token_tagger(CV_MODEL),
        skill=token_tagger(SKILL_MODEL),
        knowledge=token_tagger(KNOWLEDGE_MODEL),
        ocr=ocr_reader(),
    )
