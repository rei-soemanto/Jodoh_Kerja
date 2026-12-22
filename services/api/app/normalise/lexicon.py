import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any, Literal

from app.normalise.config import SKILLS_FILE, SOFT_SKILLS_FILE, SYNONYMS_FILE

LEADING_NOISE = " \t\r\n-–—•·*:;,!?\"'`)]}"
TRAILING_NOISE = LEADING_NOISE + ".([{"
VERSION = re.compile(r"(?:\s+v?\d+(?:\.\d+)*[+x]?)+$")
GLUED_VERSION = re.compile(r"(?<=[a-z]{3})\d+(?:\.\d+)*$")
WORD = re.compile(r"[^\W_]+(?:[.+#'][^\W_]+)*[+#]*")
SEPARATOR = re.compile(r"\s*[/,;&|()\[\]]\s*|\s+(?:dan|and|atau|or|serta|maupun)\s+")
MIN_SCAN_LENGTH = 3
MIN_SPELLING_LENGTH = 4
MIN_SPELLING_TARGET = 5
MatchMethod = Literal["synonym", "spelling", "embedding"]


@dataclass(frozen=True)
class Lexicon:
    keys: dict[str, str]
    targets: list[tuple[str, str]]
    ignored: frozenset[str]
    scanner: re.Pattern[str] | None
    short_scanner: re.Pattern[str] | None = None


@dataclass(frozen=True)
class Piece:
    text: str
    skill_id: str | None
    matched_by: MatchMethod | None


def tidy(text: str) -> str:
    return " ".join(text.split()).lstrip(LEADING_NOISE).rstrip(TRAILING_NOISE)


def lower_same_length(char: str) -> str:
    lowered = char.lower()
    return lowered if len(lowered) == 1 else char


def scan_form(text: str) -> str:
    return "".join(map(lower_same_length, text)).replace("-", " ").replace("_", " ")


def lexical_key(text: str) -> str:
    return " ".join(scan_form(tidy(text)).split())


def word_count(text: str) -> int:
    return len(WORD.findall(text))


def is_filler(text: str, ignored: frozenset[str]) -> bool:
    words = WORD.findall(text.lower())
    return not any(word not in ignored and not word.isdigit() for word in words)


def trim_filler(text: str, ignored: frozenset[str]) -> str:
    words = [
        m
        for m in WORD.finditer(text)
        if m.group().lower() not in ignored and not m.group().isdigit()
    ]
    if not words:
        return ""
    start = words[0].start()
    if start > 0 and text[start - 1] == ".":
        start -= 1
    return text[start : words[-1].end()]


def whole_words(names: list[str], joiners: str = "") -> re.Pattern[str] | None:
    if not names:
        return None
    choices = "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
    return re.compile(rf"(?<![\w.#+{joiners}])(?:{choices})(?![\w#+{joiners}]|\.\w)")


def build_scanner(keys: dict[str, str]) -> re.Pattern[str] | None:
    return whole_words([key for key in keys if len(key) >= MIN_SCAN_LENGTH])


def build_short_scanner(targets: list[tuple[str, str]]) -> re.Pattern[str] | None:
    short = sorted({text for text, _ in targets if len(text.strip()) < MIN_SCAN_LENGTH})
    return whole_words(short, joiners="\\-")


def written_forms(skills: list[dict[str, Any]]) -> list[tuple[str, str]]:
    written: list[tuple[str, str]] = []
    for skill in skills:
        skill_id = str(skill["id"])
        written += [(skill_id, skill_id), (str(skill["name"]), skill_id)]
        written += [(str(alias), skill_id) for alias in skill["aliases"]]
    return written


def make_lexicon(
    skills: list[dict[str, Any]],
    synonyms: dict[str, list[str]],
    ignored: list[str],
    soft_skills: list[dict[str, Any]] | None = None,
) -> Lexicon:
    keys: dict[str, str] = {}
    targets: list[tuple[str, str]] = []
    known_ids = {str(skill["id"]) for skill in skills}
    written = written_forms(skills)
    for skill_id, phrases in synonyms.items():
        if skill_id not in known_ids:
            raise ValueError(f"the synonym dictionary names an unknown skill: {skill_id}")
        written += [(phrase, skill_id) for phrase in phrases]
    soft_written = written_forms(soft_skills or [])
    for text, skill_id in [*written, *soft_written]:
        key = lexical_key(text)
        owner = keys.setdefault(key, skill_id)
        if owner != skill_id:
            raise ValueError(f"{text!r} belongs to both {owner} and {skill_id}")
    for text, skill_id in written:
        if (text, skill_id) not in targets:
            targets.append((text, skill_id))
    return Lexicon(
        keys=keys,
        targets=targets,
        ignored=frozenset(word.lower() for word in ignored),
        scanner=build_scanner(keys),
        short_scanner=build_short_scanner([*targets, *soft_written]),
    )


def load_lexicon(
    skills_file: Path, synonyms_file: Path, soft_skills_file: Path | None = None
) -> Lexicon:
    skills = json.loads(skills_file.read_text(encoding="utf-8"))["skills"]
    dictionary = json.loads(synonyms_file.read_text(encoding="utf-8"))
    soft_skills = (
        json.loads(soft_skills_file.read_text(encoding="utf-8"))["skills"]
        if soft_skills_file is not None
        else []
    )
    return make_lexicon(skills, dictionary["skills"], dictionary["ignoredWords"], soft_skills)


@cache
def shared_lexicon() -> Lexicon:
    return load_lexicon(SKILLS_FILE, SYNONYMS_FILE, SOFT_SKILLS_FILE)


def skill_names_in(text: str) -> list[tuple[int, int]]:
    return find_names(shared_lexicon(), text)


def look_up(lexicon: Lexicon, text: str) -> str | None:
    key = lexical_key(text)
    unversioned = VERSION.sub("", key)
    return (
        lexicon.keys.get(key)
        or lexicon.keys.get(unversioned)
        or lexicon.keys.get(GLUED_VERSION.sub("", unversioned))
    )


def one_typo_apart(written: str, known: str) -> bool:
    if abs(len(written) - len(known)) > 1 or written == known:
        return False
    if len(written) == len(known):
        diff = [i for i, (a, b) in enumerate(zip(written, known, strict=True)) if a != b]
        return (
            len(diff) == 2
            and diff[1] == diff[0] + 1
            and written[diff[0]] == known[diff[1]]
            and written[diff[1]] == known[diff[0]]
        )
    shorter, longer = sorted((written, known), key=len)
    return any(longer[:i] + longer[i + 1 :] == shorter for i in range(len(longer)))


def spelled(lexicon: Lexicon, text: str) -> str | None:
    key = lexical_key(text)
    if len(key) < MIN_SPELLING_LENGTH:
        return None
    owners = {
        skill_id
        for known, skill_id in lexicon.keys.items()
        if max(len(known), len(key)) >= MIN_SPELLING_TARGET and one_typo_apart(key, known)
    }
    return owners.pop() if len(owners) == 1 else None


def resolve(lexicon: Lexicon, text: str) -> Piece:
    found = look_up(lexicon, text)
    if found:
        return Piece(text, found, "synonym")
    corrected = spelled(lexicon, text)
    if corrected:
        return Piece(text, corrected, "spelling")
    return Piece(text, None, None)


def overlaps(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(start < span_end and span_start < end for span_start, span_end in spans)


def split_phrase(lexicon: Lexicon, text: str) -> list[Piece]:
    text = tidy(text)
    if not text or is_filler(text, lexicon.ignored):
        return []
    whole = look_up(lexicon, text)
    if whole:
        return [Piece(text, whole, "synonym")]
    form = scan_form(text)
    found: list[tuple[int, int, str]] = []
    if lexicon.scanner:
        found = [
            (m.start(), m.end(), lexicon.keys[m.group()]) for m in lexicon.scanner.finditer(form)
        ]
    spans = [(start, end) for start, end, _ in found]
    cuts = [m for m in SEPARATOR.finditer(form) if not overlaps(m.start(), m.end(), spans)]
    pieces: list[Piece] = []
    starts = [0, *(m.end() for m in cuts)]
    ends = [*(m.start() for m in cuts), len(text)]
    for start, end in zip(starts, ends, strict=True):
        inside = [item for item in found if start <= item[0] and item[1] <= end]
        if inside:
            pieces += [Piece(text[a:b], skill_id, "synonym") for a, b, skill_id in inside]
            continue
        part = trim_filler(tidy(text[start:end]), lexicon.ignored)
        if not part:
            continue
        pieces.append(resolve(lexicon, part))
    return pieces


def find_names(lexicon: Lexicon, text: str) -> list[tuple[int, int]]:
    names = [] if lexicon.scanner is None else list(lexicon.scanner.finditer(scan_form(text)))
    spans = [match.span() for match in names]
    if lexicon.short_scanner is not None:
        spans += [
            match.span()
            for match in lexicon.short_scanner.finditer(text)
            if not overlaps(match.start(), match.end(), spans)
        ]
    return sorted(spans)
