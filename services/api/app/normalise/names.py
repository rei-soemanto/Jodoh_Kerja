import json
import re
from functools import cache
from pathlib import Path

from app.normalise.config import TOOL_NAMES_FILE
from app.normalise.lexicon import VERSION, lexical_key, tidy

TOKEN = re.compile(r"\.?[A-Za-z0-9]+(?:[.'][A-Za-z0-9]+)*[+#]*")
BREAK = re.compile(r"[\n,;:()/|]")
JOINING_WORDS = frozenset({"as", "of", "and", "for"})
MAX_NAME_WORDS = 5
MAX_STYLED_WORDS = 3
ACRONYM = re.compile(r"[A-Z]{3,5}")
STYLED = re.compile(r"[a-z][A-Z]|[A-Za-z]{2,}\d|[A-Za-z][+#]|^\.[A-Za-z]")


@cache
def tool_names(path: Path = TOOL_NAMES_FILE) -> frozenset[str]:
    return frozenset(json.loads(path.read_text(encoding="utf-8"))["names"])


def name_key(text: str) -> str:
    key = lexical_key(text)
    return VERSION.sub("", key) or key


def written_as_name(text: str) -> bool:
    words = text.split()
    return any(char.isupper() for char in text) and all(
        word in JOINING_WORDS or not word[0].isalpha() or any(char.isupper() for char in word)
        for word in words
    )


def tool_names_in(text: str) -> list[tuple[int, int]]:
    tokens = list(TOKEN.finditer(text))
    known = tool_names()
    found: list[tuple[int, int]] = []
    first = 0
    while first < len(tokens):
        for size in range(min(MAX_NAME_WORDS, len(tokens) - first), 0, -1):
            chosen = tokens[first : first + size]
            start, end = chosen[0].start(), chosen[-1].end()
            written = text[start:end]
            if BREAK.search(written) or not written_as_name(written):
                continue
            if " ".join(token.group().lower() for token in chosen) in known:
                found.append((start, end))
                first += size
                break
        else:
            first += 1
    return found


def styled_as_name(text: str) -> bool:
    words = text.split()
    return ACRONYM.fullmatch(text) is not None or (
        len(words) <= MAX_STYLED_WORDS and any(STYLED.search(word) for word in words)
    )


def is_tool_name(text: str) -> bool:
    written = tidy(text)
    return tool_names_in(written) == [(0, len(written))]
