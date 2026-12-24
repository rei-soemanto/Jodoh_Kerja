import re
from collections.abc import Callable
from dataclasses import dataclass, replace

from app.normalise.lexicon import overlaps, skill_names_in
from app.normalise.names import tool_names_in
from app.perception.cache import PerceptionCache, document_key, shared_cache
from app.perception.config import load_settings
from app.perception.experience import cv_years, posting_years, practice_heading
from app.perception.models import Models, Tagger, load_models
from app.perception.notices import report_warning
from app.perception.ocr import OcrText, read_image
from app.perception.pdf import read_pdf
from app.perception.results import Extraction, Phrase, TokenPrediction
from app.perception.sections import inside, skills_section_ranges
from app.schemas import ReportWarning

MAX_SEGMENT_WORDS = 100
CV_SKILL_KINDS = frozenset({"SKILL"})
POSTING_KINDS = frozenset({""})
PREFERRED_CUES = ("nilai plus", "diutamakan", "preferred", "nice to have")
REQUIRED_CUES = (
    "syarat",
    "persyaratan",
    "kualifikasi",
    "requirements",
    "qualifications",
    "must have",
    "what we(?:'re| are) looking for",
    "who you are",
    "kriteria",
)
REQUIREMENT_WORDS = (
    *REQUIRED_CUES,
    "requirements?",
    "qualifications?",
    "skills?",
    "keahlian",
    "kemampuan",
    "kompetensi",
    "experience",
    "pengalaman",
    "pendidikan",
    "education",
)
OTHER_SECTIONS = (
    "tugas",
    "tugas dan tanggung jawab",
    "tanggung jawab",
    "deskripsi pekerjaan",
    "job description",
    "job descriptions",
    "responsibilities",
    "job responsibilities",
    "what you will do",
    "benefit",
    "benefits",
    "fasilitas",
    "tentang kami",
    "about us",
    "about the role",
    "penempatan",
    "lokasi",
    "cara melamar",
    "how to apply",
)


def cue_pattern(cues: tuple[str, ...]) -> str:
    return "|".join(cue.replace(" ", r"[\s-]+") for cue in cues)


PREFERRED = re.compile(rf"\b(?:{cue_pattern(PREFERRED_CUES)})\b", re.I)
SECTION_NAME = re.compile(
    rf"^(?:{cue_pattern(PREFERRED_CUES + REQUIRED_CUES + OTHER_SECTIONS)})\s*:?$", re.I
)
REQUIREMENT_SECTION = re.compile(
    rf"\b(?:{cue_pattern(REQUIREMENT_WORDS + PREFERRED_CUES)})\b", re.I
)
MAX_HEADING_WORDS = 5
UNFINISHED_WORDS = (
    "dan",
    "atau",
    "serta",
    "di",
    "ke",
    "dari",
    "pada",
    "dalam",
    "untuk",
    "dengan",
    "sebagai",
    "seperti",
    "and",
    "or",
    "of",
    "in",
    "on",
    "with",
    "to",
    "for",
    "as",
    "the",
    "a",
    "an",
)
UNFINISHED = re.compile(rf"(?:[,/&]|\b(?:{'|'.join(UNFINISHED_WORDS)}))\s*$", re.I)
MAX_LISTED_WORDS = 5
LIST_ITEM = re.compile(r"[^\n,;:|•()/]+")
TOOL = "tool"
BULLET = re.compile(r"^\s*(?:[-•*·▪●–]|\d+[.)])\s*")
SENTENCE_END = re.compile(r"(?<=[.!?;])\s+")
LEADING_NOISE = "([{\"'•*·-–"
TRAILING_NOISE = ".,;:!?)]}\"'"


@dataclass(frozen=True)
class Segment:
    start: int
    text: str


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    label: str
    confidence: float


@dataclass(frozen=True)
class Word:
    start: int
    end: int
    label: str
    score: float


@dataclass(frozen=True)
class Unit:
    start: int
    end: int
    preferred: bool


def line_ranges(text: str) -> list[tuple[int, int]]:
    ranges = []
    position = 0
    for line in text.splitlines(keepends=True):
        content = line.rstrip("\r\n")
        ranges.append((position, position + len(content)))
        position += len(line)
    return ranges


def split_segments(text: str, max_words: int = MAX_SEGMENT_WORDS) -> list[Segment]:
    pieces: list[tuple[int, int, int]] = []
    for start, end in line_ranges(text):
        words = list(re.finditer(r"\S+", text[start:end]))
        for first in range(0, len(words), max_words):
            chunk = words[first : first + max_words]
            pieces.append((start + chunk[0].start(), start + chunk[-1].end(), len(chunk)))
    segments: list[Segment] = []
    group: list[tuple[int, int, int]] = []
    for piece in pieces:
        if group and sum(count for _, _, count in group) + piece[2] > max_words:
            segments.append(Segment(group[0][0], text[group[0][0] : group[-1][1]]))
            group = []
        group.append(piece)
    if group:
        segments.append(Segment(group[0][0], text[group[0][0] : group[-1][1]]))
    return segments


def bio_parts(label: str) -> tuple[str, str]:
    if label in ("O", ""):
        return "O", ""
    prefix, dash, kind = label.partition("-")
    if prefix in ("B", "I") and (dash or label in ("B", "I")):
        return prefix, kind
    return "I", label


def group_words(text: str, predictions: list[TokenPrediction]) -> list[Word]:
    words: list[Word] = []
    joinable = False
    for token in sorted(predictions, key=lambda item: item.start):
        piece = text[token.start : token.end]
        if token.end <= token.start or not piece.strip():
            if "\n" in piece or "\r" in piece:
                words.append(Word(token.start, token.end, "O", 1.0))
            joinable = False
            continue
        if joinable and words and token.start <= words[-1].end and not piece[0].isspace():
            last = words[-1]
            words[-1] = Word(last.start, max(last.end, token.end), last.label, last.score)
        else:
            words.append(Word(token.start, token.end, token.label, token.score))
        joinable = True
    return words


def trimmed(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and (text[start] in LEADING_NOISE or text[start].isspace()):
        start += 1
    while end > start and (text[end - 1] in TRAILING_NOISE or text[end - 1].isspace()):
        end -= 1
    return start, end


def merge_spans(
    text: str, predictions: list[TokenPrediction], kinds: frozenset[str], label: str
) -> list[Span]:
    spans: list[Span] = []
    current: list[Word] = []
    current_kind = ""

    def close() -> None:
        if not current:
            return
        start, end = trimmed(text, current[0].start, current[-1].end)
        if start < end:
            score = sum(word.score for word in current) / len(current)
            spans.append(Span(start, end, label, score))
        current.clear()

    for word in group_words(text, predictions):
        tag, kind = bio_parts(word.label)
        if tag == "O" or kind not in kinds:
            close()
            continue
        if tag == "B" or not current or kind != current_kind:
            close()
            current_kind = kind
        current.append(word)
    close()
    return spans


def tag_text(text: str, tagger: Tagger, kinds: frozenset[str], label: str) -> list[Span]:
    segments = split_segments(text)
    if not segments:
        return []
    spans: list[Span] = []
    for segment, predictions in zip(
        segments, tagger([segment.text for segment in segments]), strict=True
    ):
        shifted = [
            TokenPrediction(
                token.label, token.score, token.start + segment.start, token.end + segment.start
            )
            for token in predictions
        ]
        spans.extend(merge_spans(text, shifted, kinds, label))
    return spans


def combine_spans(spans: list[Span]) -> list[Span]:
    combined: list[Span] = []
    for span in sorted(spans, key=lambda item: (item.start, -item.end)):
        if combined and span.start < combined[-1].end:
            last = combined[-1]
            stronger = span if span.confidence > last.confidence else last
            combined[-1] = Span(
                last.start,
                max(last.end, span.end),
                stronger.label,
                max(last.confidence, span.confidence),
            )
        else:
            combined.append(span)
    return combined


def with_names(text: str, found: list[Span], confidence: Callable[[int], float]) -> list[Span]:
    kept = list(found)
    added: list[Span] = []
    for start, end in skill_names_in(text):
        touching = [span for span in kept if span.start < end and start < span.end]
        if any(span.start < start or end < span.end for span in touching):
            continue
        kept = [span for span in kept if all(span is not other for other in touching)]
        label = touching[0].label if touching else "skill"
        best = max([confidence(start), *(span.confidence for span in touching)])
        added.append(Span(start, end, label, best))
    return sorted([*kept, *added], key=lambda span: span.start)


def tool_spans(text: str, confidence: Callable[[int], float]) -> list[Span]:
    skills = skill_names_in(text)
    return [
        Span(start, end, TOOL, confidence(start))
        for start, end in tool_names_in(text)
        if not overlaps(start, end, skills)
    ]


def listed_items(text: str, listed: list[tuple[int, int]]) -> list[tuple[int, int]]:
    items = []
    for start, end in listed:
        for match in LIST_ITEM.finditer(text, start, end):
            first, last = trimmed(text, *match.span())
            if first < last and len(text[first:last].split()) <= MAX_LISTED_WORDS:
                items.append((first, last))
    return items


def is_heading(line: str, previous_line: str | None, next_line: str | None) -> bool:
    stripped = line.strip()
    if not stripped or BULLET.match(stripped):
        return False
    if SECTION_NAME.match(stripped):
        return True
    if previous_line is not None and UNFINISHED.search(previous_line):
        return False
    if stripped.endswith(":"):
        return True
    return (
        len(stripped.split()) <= 4
        and not stripped[0].islower()
        and next_line is not None
        and BULLET.match(next_line) is not None
    )


def neighbours(
    text: str, ranges: list[tuple[int, int]], index: int
) -> tuple[str | None, str | None]:
    previous = text[slice(*ranges[index - 1])] if index else None
    following = text[slice(*ranges[index + 1])] if index + 1 < len(ranges) else None
    return previous, following


def preference_units(text: str) -> list[Unit]:
    ranges = [(start, end) for start, end in line_ranges(text) if text[start:end].strip()]
    units: list[Unit] = []
    section_preferred = False
    for index, (start, end) in enumerate(ranges):
        line = text[start:end]
        if is_heading(line, *neighbours(text, ranges, index)):
            section_preferred = PREFERRED.search(line) is not None
            units.append(Unit(start, end, section_preferred))
            continue
        position = start
        for sentence in SENTENCE_END.split(line):
            sentence_start = text.index(sentence, position)
            sentence_end = sentence_start + len(sentence)
            preferred = section_preferred or PREFERRED.search(sentence) is not None
            units.append(Unit(sentence_start, sentence_end, preferred))
            position = sentence_end
    return units


def requirement_heading(line: str, previous_line: str | None, next_line: str | None) -> bool:
    label = line.strip().removesuffix(":")
    return (
        len(label.split()) <= MAX_HEADING_WORDS
        and REQUIREMENT_SECTION.search(label) is not None
        and is_heading(line, previous_line, next_line)
    )


def requirement_ranges(text: str) -> list[tuple[int, int]] | None:
    lines = [(start, end) for start, end in line_ranges(text) if text[start:end].strip()]
    ranges: list[tuple[int, int]] = []
    opened: int | None = None
    names_required = False
    for index, (start, end) in enumerate(lines):
        line = text[start:end]
        around = neighbours(text, lines, index)
        labelled = requirement_heading(line, *around)
        if not labelled and not is_heading(line, *around):
            continue
        if opened is not None:
            ranges.append((opened, start))
            opened = None
        if labelled:
            opened = start
            names_required = names_required or PREFERRED.search(line) is None
    if opened is not None:
        ranges.append((opened, len(text)))
    return ranges if names_required else None


def is_preferred(units: list[Unit], start: int) -> bool:
    return any(unit.start <= start < unit.end and unit.preferred for unit in units)


def unique_phrases(phrases: list[Phrase]) -> list[Phrase]:
    kept: dict[str, Phrase] = {}
    for phrase in phrases:
        key = " ".join(phrase.text.split()).casefold()
        existing = kept.get(key)
        if existing is None:
            kept[key] = phrase
            continue
        stronger = phrase if phrase.confidence > existing.confidence else existing
        kept[key] = replace(
            existing,
            label=stronger.label,
            confidence=max(existing.confidence, phrase.confidence),
            ocr_confidence=max(existing.ocr_confidence, phrase.ocr_confidence),
            must_have=existing.must_have or phrase.must_have,
        )
    return list(kept.values())


def read_cv(source: bytes | str, models: Models) -> Extraction:
    warnings: list[ReportWarning] = []
    if isinstance(source, bytes):
        pdf = read_pdf(source)
        text = pdf.text
        warnings.extend(pdf.warnings)
    else:
        text = source
    settings = load_settings()
    listed = skills_section_ranges(text)

    def name_confidence(start: int) -> float:
        if inside(listed, start):
            return settings.name_match_confidence
        return settings.name_mention_confidence

    spans = with_names(text, tag_text(text, models.cv, CV_SKILL_KINDS, "skill"), name_confidence)
    names = tool_spans(text, name_confidence) + [
        Span(start, end, "listed", settings.name_match_confidence)
        for start, end in listed_items(text, listed)
    ]

    def unique(chosen: list[Span]) -> list[Phrase]:
        return unique_phrases(
            [
                Phrase(
                    text=text[span.start : span.end],
                    label=span.label,
                    confidence=span.confidence,
                    source="cv",
                )
                for span in chosen
            ]
        )

    phrases = unique(spans)
    if (
        isinstance(source, bytes)
        and text.strip()
        and len(phrases) < load_settings().minimum_cv_skills
    ):
        warnings.append(report_warning("few_skills_found"))
    return Extraction(
        phrases=phrases,
        experience_years=cv_years(text),
        warnings=warnings,
        practice=practice_heading(text),
        names=tuple(unique([*spans, *names])),
    )


def read_posting(source: bytes | str, models: Models) -> Extraction:
    settings = load_settings()
    ocr: OcrText | None = None
    if isinstance(source, bytes):
        ocr = read_image(source, models.ocr, settings.ocr_resize_factor)
        text = ocr.text
    else:
        text = source
    spans = with_names(
        text,
        combine_spans(
            tag_text(text, models.skill, POSTING_KINDS, "skill")
            + tag_text(text, models.knowledge, POSTING_KINDS, "knowledge")
        ),
        lambda _: settings.name_match_confidence,
    )
    spans += tool_spans(text, lambda _: settings.name_match_confidence)
    units = preference_units(text)
    sections = requirement_ranges(text)
    phrases = unique_phrases(
        [
            Phrase(
                text=text[span.start : span.end],
                label=span.label,
                confidence=span.confidence,
                source="posting",
                ocr_confidence=ocr.confidence_between(span.start, span.end) if ocr else 1.0,
                must_have=not is_preferred(units, span.start),
            )
            for span in sorted(spans, key=lambda item: item.start)
            if sections is None or inside(sections, span.start)
        ]
    )
    warnings: list[ReportWarning] = []
    if any(phrase.ocr_confidence < settings.uncertain_threshold for phrase in phrases):
        warnings.append(report_warning("low_ocr_confidence"))
    return Extraction(phrases=phrases, experience_years=posting_years(text), warnings=warnings)


def extract_cv(
    source: bytes | str, models: Models | None = None, cache: PerceptionCache | None = None
) -> Extraction:
    store = cache if cache is not None else shared_cache()
    return store.remember(
        document_key("cv", source), lambda: read_cv(source, models or load_models())
    )


def extract_posting(
    source: bytes | str, models: Models | None = None, cache: PerceptionCache | None = None
) -> Extraction:
    store = cache if cache is not None else shared_cache()
    return store.remember(
        document_key("posting", source), lambda: read_posting(source, models or load_models())
    )
