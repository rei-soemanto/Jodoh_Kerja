import hashlib
import random
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from api_path import ROOT
from app.normalise.lexicon import shared_lexicon, split_phrase
from app.perception.extract import extract_posting
from extraction.baseline import keyword_matches
from extraction.scores import Counts, compare_sets, score_row, total

NERSKILL_FILE = ROOT / "eval" / ".cache" / "NERSkill.Id.txt"
NERSKILL_PAGE = "https://data.mendeley.com/datasets/5s8r9ndfvc/3"
NERSKILL_SHA256 = "5506d596a885e93d315b8965dbcc619d1208f656fb8ea2755cec37ca3124cc0a"
TAG_PREFIXES = ("B-", "I-")
SKILL_KINDS = frozenset({"hskill", "tech"})

TextSpan = tuple[int, int]


@dataclass(frozen=True)
class Sentence:
    text: str
    skills: frozenset[TextSpan]
    soft_skills: frozenset[TextSpan]


def is_tag(value: str) -> bool:
    return value == "O" or value.startswith(TAG_PREFIXES)


def split_row(line: str) -> tuple[str, str, str] | None:
    cells = [cell.strip() for cell in (line.split("\t") if "\t" in line else line.split())]
    if len(cells) < 2 or not is_tag(cells[-1]) or not cells[-2]:
        return None
    return (cells[0] if len(cells) > 2 else "", cells[-2], cells[-1])


def sentence_from(rows: list[tuple[str, str]]) -> Sentence:
    text = ""
    spans: list[tuple[int, int, str]] = []
    for word, tag in rows:
        start = len(text) + 1 if text else 0
        text = f"{text} {word}" if text else word
        kind = tag[2:].casefold()
        if tag.startswith("I-") and spans and spans[-1][2] == kind and spans[-1][1] == start - 1:
            spans[-1] = (spans[-1][0], len(text), kind)
        elif tag != "O":
            spans.append((start, len(text), kind))
    return Sentence(
        text=text,
        skills=frozenset((a, b) for a, b, kind in spans if kind in SKILL_KINDS),
        soft_skills=frozenset((a, b) for a, b, kind in spans if kind not in SKILL_KINDS),
    )


def parse_sentences(content: str) -> list[Sentence]:
    sentences: list[Sentence] = []
    rows: list[tuple[str, str]] = []
    current = ""

    def close() -> None:
        if rows:
            sentences.append(sentence_from(rows))
        rows.clear()

    for line in content.splitlines():
        if not line.strip():
            close()
            current = ""
            continue
        row = split_row(line)
        if row is None:
            continue
        number, word, tag = row
        if number and number != current:
            close()
            current = number
        rows.append((word, tag))
    close()
    return sentences


def load_sentences(path: Path = NERSKILL_FILE, sha256: str = NERSKILL_SHA256) -> list[Sentence]:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"{path.name} is not the published version 3 file from {NERSKILL_PAGE}")
    return parse_sentences(data.decode("utf-8-sig", errors="replace"))


def sample(sentences: list[Sentence], size: int, seed: int) -> list[Sentence]:
    if size <= 0 or size >= len(sentences):
        return sentences
    return random.Random(seed).sample(sentences, size)


def overlaps(one: TextSpan, other: TextSpan) -> bool:
    return one[0] < other[1] and other[0] < one[1]


def only_soft(span: TextSpan, sentence: Sentence) -> bool:
    return any(overlaps(span, soft) for soft in sentence.soft_skills) and not any(
        overlaps(span, skill) for skill in sentence.skills
    )


def phrase_spans(text: str, phrases: list[str]) -> set[TextSpan]:
    return {
        match.span()
        for phrase in phrases
        if phrase
        for match in re.finditer(rf"(?<!\w){re.escape(phrase)}(?!\w)", text)
    }


def skill_pieces(phrases: list[str]) -> list[str]:
    lexicon = shared_lexicon()
    return [piece.text for phrase in phrases for piece in split_phrase(lexicon, phrase)]


def pipeline_spans(text: str) -> set[TextSpan]:
    return phrase_spans(
        text, skill_pieces([phrase.text for phrase in extract_posting(text).phrases])
    )


def baseline_spans(text: str) -> set[TextSpan]:
    return {(start, end) for start, end, _ in keyword_matches(text)}


def exact(found: set[TextSpan], gold: frozenset[TextSpan]) -> Counts:
    return compare_sets(found, set(gold))


def partial(found: set[TextSpan], gold: frozenset[TextSpan]) -> Counts:
    right = sum(any(overlaps(span, skill) for span in found) for skill in gold)
    wrong = sum(not any(overlaps(span, skill) for skill in gold) for span in found)
    return Counts(right, wrong, len(gold) - right)


def sentence_scores(sentences: list[Sentence]) -> pd.DataFrame:
    readers = {"baseline": baseline_spans, "jodoh-kerja": pipeline_spans}
    found = {
        method: [
            {span for span in reader(sentence.text) if not only_soft(span, sentence)}
            for sentence in sentences
        ]
        for method, reader in readers.items()
    }
    return pd.DataFrame(
        [
            {
                "data": "NERSkill.Id sentences",
                "compared": name,
                "method": method,
                **score_row(
                    total(
                        measure(spans, sentence.skills)
                        for spans, sentence in zip(found[method], sentences, strict=True)
                    )
                ),
            }
            for name, measure in (("exact spans", exact), ("overlapping spans", partial))
            for method in readers
        ]
    )
