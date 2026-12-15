from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cache

import numpy as np

from app.normalise.config import SKILLS_FILE, SYNONYMS_FILE, NormaliseSettings, load_settings
from app.normalise.lexicon import (
    Lexicon,
    MatchMethod,
    Piece,
    load_lexicon,
    split_phrase,
    word_count,
)
from app.perception.models import Embedder, load_embedder
from app.perception.results import Phrase

UNKNOWN = "unknown"
LEXICAL_ORDER: tuple[MatchMethod, ...] = ("synonym", "spelling")


@dataclass(frozen=True)
class SkillMention:
    skill_id: str
    text: str
    confidence: float
    ocr_confidence: float
    must_have: bool
    matched_by: MatchMethod | None
    similarity: float | None


@dataclass(frozen=True)
class Closest:
    skill_id: str
    similarity: float


def unit_rows(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-12, None)


class SkillIndex:
    def __init__(self, lexicon: Lexicon, embedder: Embedder, settings: NormaliseSettings) -> None:
        self.lexicon = lexicon
        self.embedder = embedder
        self.threshold = settings.similarity_threshold
        self.minimum_words = settings.minimum_embedding_words
        self.target_skills = [skill_id for _, skill_id in lexicon.targets]
        self.target_vectors = unit_rows(embedder([text for text, _ in lexicon.targets]))

    def embeddable(self, text: str) -> bool:
        return word_count(text) >= self.minimum_words

    def closest(self, texts: Sequence[str]) -> list[Closest]:
        if not texts:
            return []
        scores = unit_rows(self.embedder(list(texts))) @ self.target_vectors.T
        best = scores.argmax(axis=1)
        return [
            Closest(self.target_skills[int(column)], float(scores[row, column]))
            for row, column in enumerate(best)
        ]


@cache
def shared_index() -> SkillIndex:
    return SkillIndex(
        load_lexicon(SKILLS_FILE, SYNONYMS_FILE),
        load_embedder(),
        load_settings(),
    )


def mention_from(
    phrase: Phrase, piece: Piece, closest: Closest | None, threshold: float
) -> SkillMention:
    base = SkillMention(
        skill_id=UNKNOWN,
        text=piece.text,
        confidence=phrase.confidence,
        ocr_confidence=phrase.ocr_confidence,
        must_have=phrase.must_have,
        matched_by=None,
        similarity=None,
    )
    if piece.skill_id:
        return replace(base, skill_id=piece.skill_id, matched_by=piece.matched_by)
    if closest and closest.similarity >= threshold:
        return replace(
            base,
            skill_id=closest.skill_id,
            matched_by="embedding",
            similarity=round(closest.similarity, 4),
        )
    return base


def merge_key(mention: SkillMention) -> str:
    if mention.skill_id == UNKNOWN:
        return f"{UNKNOWN}:{mention.text.casefold()}"
    return mention.skill_id


def merge_two(kept: SkillMention, other: SkillMention) -> SkillMention:
    best = max(kept, other, key=lambda mention: (mention.confidence, mention.similarity or 0.0))
    methods = (kept.matched_by, other.matched_by)
    lexical = next((method for method in LEXICAL_ORDER if method in methods), None)
    similarities = [s for s in (kept.similarity, other.similarity) if s is not None]
    embedded = lexical is None and bool(similarities)
    return replace(
        best,
        confidence=max(kept.confidence, other.confidence),
        ocr_confidence=max(kept.ocr_confidence, other.ocr_confidence),
        must_have=kept.must_have or other.must_have,
        matched_by=lexical or best.matched_by,
        similarity=max(similarities) if embedded else None,
    )


def merge_mentions(mentions: list[SkillMention]) -> list[SkillMention]:
    merged: dict[str, SkillMention] = {}
    for mention in mentions:
        key = merge_key(mention)
        merged[key] = merge_two(merged[key], mention) if key in merged else mention
    return list(merged.values())


def normalise(phrases: Sequence[Phrase], index: SkillIndex | None = None) -> list[SkillMention]:
    index = index or shared_index()
    split = [
        (phrase, piece) for phrase in phrases for piece in split_phrase(index.lexicon, phrase.text)
    ]
    unresolved = list(
        dict.fromkeys(
            piece.text
            for _, piece in split
            if piece.skill_id is None and index.embeddable(piece.text)
        )
    )
    nearest = dict(zip(unresolved, index.closest(unresolved), strict=True))
    mentions = [
        mention_from(phrase, piece, nearest.get(piece.text), index.threshold)
        for phrase, piece in split
    ]
    return merge_mentions(mentions)
