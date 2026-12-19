import json
import re
from functools import cache

from app.normalise.config import SKILLS_FILE, SYNONYMS_FILE

SHORT_NAME = 2


def whole_word(name: str) -> str:
    return rf"(?<![\w.#+]){re.escape(name)}(?![\w#+]|\.\w)"


@cache
def dictionary() -> list[tuple[re.Pattern[str], str]]:
    skills = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))["skills"]
    synonyms = json.loads(SYNONYMS_FILE.read_text(encoding="utf-8"))["skills"]
    names: dict[str, str] = {}
    for skill in skills:
        for name in (skill["name"], *skill["aliases"], *synonyms.get(skill["id"], [])):
            names[name] = skill["id"]
    longest_first = sorted(names.items(), key=lambda item: -len(item[0]))
    return [
        (re.compile(whole_word(name), 0 if len(name) <= SHORT_NAME else re.IGNORECASE), skill_id)
        for name, skill_id in longest_first
    ]


def keyword_matches(text: str) -> list[tuple[int, int, str]]:
    taken: list[tuple[int, int, str]] = []
    for pattern, skill_id in dictionary():
        for match in pattern.finditer(text):
            if all(match.end() <= start or end <= match.start() for start, end, _ in taken):
                taken.append((match.start(), match.end(), skill_id))
    return sorted(taken)


def keyword_skills(text: str) -> set[str]:
    return {skill_id for _, _, skill_id in keyword_matches(text)}
