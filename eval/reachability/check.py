import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from api_path import ROOT
from app.knowledge.chaining import decide, explain
from app.knowledge.facts import build_facts, forward_chain
from app.knowledge.graph import load_graph
from app.normalise.normalise import SkillMention, normalise
from app.perception.config import load_settings
from app.perception.extract import extract_posting
from app.perception.results import Phrase
from app.schemas import Experience, SkillResult
from app.uncertainty.bayes import pass_probability

POSTINGS = ROOT / "data" / "postings"
FOLDERS = {"development": POSTINGS, "holdout": POSTINGS / "holdout"}
EXPERIENCED = Experience(match=True, source="extracted", required_years=1, found_years=10)
ROUNDING = 1e-9

MentionReader = Callable[[str], list[SkillMention]]


@dataclass(frozen=True)
class Posting:
    id: str
    text: str
    unknown: tuple[str, ...]


def load(folder: Path) -> list[Posting]:
    entries = [
        json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))
    ]
    return [Posting(entry["id"], entry["text"], tuple(entry["unknown"])) for entry in entries]


def read_mentions(text: str) -> list[SkillMention]:
    return normalise(extract_posting(text).phrases)


def perfect_cv() -> list[SkillMention]:
    confidence = load_settings().name_match_confidence
    return [
        SkillMention(skill_id, skill_id, confidence, 1.0, True, "synonym", None)
        for skill_id in load_graph().ids()
    ]


def names_in(posting: Posting) -> list[Phrase]:
    confidence = load_settings().name_match_confidence
    return [Phrase(name, "listed", confidence, "cv") for name in posting.unknown]


def same_name(shown: str, labelled: str) -> bool:
    longer, shorter = sorted((shown.casefold(), labelled.casefold()), key=len, reverse=True)
    return re.search(rf"(?<!\w){re.escape(shorter)}(?!\w)", longer) is not None


def is_labelled(shown: str, posting: Posting) -> bool:
    return any(same_name(shown, labelled) for labelled in posting.unknown)


def with_missing(skills: list[SkillResult], amount: int) -> list[SkillResult]:
    required = [index for index, skill in enumerate(skills) if skill.must_have]
    gone = set(required[:amount])
    return [
        skill.model_copy(update={"status": "missing", "confidence": 0.0})
        if index in gone
        else skill
        for index, skill in enumerate(skills)
    ]


def chance_by_missing(skills: list[SkillResult]) -> list[float]:
    required = sum(skill.must_have for skill in skills)
    return [
        pass_probability(with_missing(skills, amount), EXPERIENCED).pass_screening
        for amount in range(required + 1)
    ]


def falls(chances: list[float]) -> bool:
    steps = zip(chances, chances[1:], strict=False)
    return all(after <= before + ROUNDING for before, after in steps) and (
        len(chances) == 1 or chances[-1] < chances[0]
    )


def check_posting(posting: Posting, mentions: list[SkillMention]) -> dict[str, object]:
    graph = load_graph()
    known = forward_chain(build_facts(perfect_cv(), mentions, graph, practice="Experience"))
    named = forward_chain(
        build_facts(perfect_cv(), mentions, graph, practice="Experience", names=names_in(posting))
    )
    results = explain(known)
    unknown = [skill.name for skill in results if skill.status == "unknown"]
    noise = [name for name in unknown if not is_labelled(name, posting)]
    shown = [
        labelled for labelled in posting.unknown if any(same_name(n, labelled) for n in unknown)
    ]
    listed = [
        labelled
        for labelled in posting.unknown
        if labelled in shown or any(same_name(n, labelled) for n in known.other_phrases)
    ]
    chances = chance_by_missing(explain(named))
    everything = explain(named)
    return {
        "posting": posting.id,
        "required": sum(skill.must_have for skill in results),
        "labelled_unknown": len(posting.unknown),
        "labelled_shown": len(shown),
        "labelled_shown_or_listed": len(listed),
        "noise": len(noise),
        "other_phrases": len(known.other_phrases),
        "graph_cv_verdict": decide(results).verdict,
        "graph_cv_chance": round(pass_probability(results, EXPERIENCED).pass_screening, 4),
        "naming_cv_verdict": decide(everything).verdict,
        "naming_cv_chance": round(chances[0], 4),
        "all_missing_chance": round(chances[-1], 4),
        "falls": falls(chances),
        "noise_phrases": " | ".join(noise),
        "not_shown": " | ".join(name for name in posting.unknown if name not in shown),
    }


def check(postings: Iterable[Posting], reader: MentionReader = read_mentions) -> pd.DataFrame:
    return pd.DataFrame([check_posting(posting, reader(posting.text)) for posting in postings])


def summary(rows: pd.DataFrame) -> dict[str, float | int]:
    asked = rows[rows["required"] > 0]
    clean = asked[asked["noise"] == 0]
    return {
        "postings": len(rows),
        "with_requirements": len(asked),
        "graph_cv_qualified": int((asked["graph_cv_verdict"] == "qualified").sum()),
        "naming_cv_qualified": int((asked["naming_cv_verdict"] == "qualified").sum()),
        "clean_and_qualified": int((clean["naming_cv_verdict"] == "qualified").sum()),
        "clean": len(clean),
        "noise_per_posting": round(rows["noise"].mean(), 2),
        "labelled_shown_share": round(
            rows["labelled_shown"].sum() / max(1, rows["labelled_unknown"].sum()), 4
        ),
        "labelled_shown_or_listed_share": round(
            rows["labelled_shown_or_listed"].sum() / max(1, rows["labelled_unknown"].sum()), 4
        ),
        "lowest_graph_chance": asked["graph_cv_chance"].min(),
        "highest_graph_chance": asked["graph_cv_chance"].max(),
        "chance_never_rises": bool(rows["falls"].all()),
    }


def target_met(result: dict[str, float | int], settings: dict[str, float]) -> bool:
    return bool(
        result["noise_per_posting"] <= settings["maximumNoisePerPosting"]
        and result["labelled_shown_share"] >= settings["minimumLabelledShown"]
        and result["clean_and_qualified"] == result["clean"]
        and result["chance_never_rises"]
    )
