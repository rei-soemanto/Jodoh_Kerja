import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from api_path import ROOT
from app.knowledge.graph import load_graph
from app.normalise.normalise import UNKNOWN, normalise
from app.perception.extract import extract_posting
from extraction.baseline import keyword_skills
from extraction.scores import Counts, compare_sets, score_row, total

POSTINGS_DIR = ROOT / "data" / "postings"
HOLDOUT_DIR = POSTINGS_DIR / "holdout"
FLYERS_DIR = ROOT / "data" / "flyers"
LANGUAGES = {"en": "English", "id": "Indonesian"}

SkillReader = Callable[[bytes | str], set[str]]


@dataclass(frozen=True)
class Posting:
    id: str
    language: str
    text: str
    skills: frozenset[str]


def load_postings(folder: Path = POSTINGS_DIR) -> list[Posting]:
    postings = []
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        skills = frozenset([*data["mustHave"], *data["preferred"]])
        postings.append(Posting(data["id"], data["lang"], data["text"], skills))
    return postings


def pipeline_skills(source: bytes | str) -> set[str]:
    mentions = normalise(extract_posting(source).phrases)
    graph = load_graph()
    return {mention.skill_id for mention in mentions if mention.skill_id in graph} - {UNKNOWN}


def posting_row(posting: Posting, method: str, found: set[str]) -> dict[str, object]:
    return {
        "posting": posting.id,
        "language": LANGUAGES[posting.language],
        "method": method,
        **score_row(compare_sets(found, set(posting.skills))),
        "found": " ".join(sorted(found)),
        "gold": " ".join(sorted(posting.skills)),
    }


def read_postings(postings: list[Posting], reader: SkillReader = pipeline_skills) -> pd.DataFrame:
    rows = []
    for posting in postings:
        rows.append(posting_row(posting, "baseline", keyword_skills(posting.text)))
        rows.append(posting_row(posting, "jodoh-kerja", reader(posting.text)))
    return pd.DataFrame(rows)


def counts_of(rows: pd.DataFrame) -> Counts:
    return total(
        Counts(int(row.right), int(row.wrong), int(row.missed)) for row in rows.itertuples()
    )


def posting_scores(rows: pd.DataFrame) -> pd.DataFrame:
    scores = []
    for language in LANGUAGES.values():
        for method in ("baseline", "jodoh-kerja"):
            chosen = rows[(rows["language"] == language) & (rows["method"] == method)]
            if len(chosen):
                scores.append(
                    {
                        "data": f"{language} postings",
                        "compared": "skill IDs",
                        "method": method,
                        **score_row(counts_of(chosen)),
                    }
                )
    return pd.DataFrame(scores)


def missing_flyers(postings: list[Posting]) -> list[str]:
    return [posting.id for posting in postings if not (FLYERS_DIR / f"{posting.id}.png").is_file()]


def read_flyers(postings: list[Posting], reader: SkillReader = pipeline_skills) -> pd.DataFrame:
    rows = []
    for posting in postings:
        image = (FLYERS_DIR / f"{posting.id}.png").read_bytes()
        rows.append(posting_row(posting, "text", reader(posting.text)))
        rows.append(posting_row(posting, "image", reader(image)))
    return pd.DataFrame(rows)


def ocr_drop(rows: pd.DataFrame) -> float:
    text = counts_of(rows[rows["method"] == "text"])
    image = counts_of(rows[rows["method"] == "image"])
    return text.f1 - image.f1
