import json
from pathlib import Path
from typing import Any

import pandas as pd

from app.schemas import Experience, SkillResult
from app.uncertainty.bayes import LEVELS, BayesTable, load_table, pass_probability
from charts import INK, SERIES, SURFACE, label_axes, new_chart, save
from probability_check.network import pgmpy_pass

CASES_FILE = Path(__file__).with_name("cases.json")


def load_cases() -> dict[str, Any]:
    return json.loads(CASES_FILE.read_text(encoding="utf-8"))


def skill_result(number: int, skill: dict[str, Any]) -> SkillResult:
    return SkillResult(
        id=f"skill-{number}",
        name=f"Skill {number}",
        status=skill["status"],
        source="cv" if skill["status"] == "matched" else "posting",
        must_have=skill["mustHave"],
        confidence=skill["confidence"],
        requirement_confidence=skill["requirementConfidence"],
        explanation="Evaluation case.",
        trace=[],
    )


def our_pass(case: dict[str, Any]) -> tuple[dict[str, float], float]:
    experience = Experience(
        match=case["experience"],
        source="unknown" if case["experience"] is None else "extracted",
        required_years=None,
        found_years=None,
    )
    skills = [skill_result(number, skill) for number, skill in enumerate(case["skills"], start=1)]
    answer = pass_probability(skills, experience)
    return answer.skills_met.model_dump(), answer.pass_screening


def library_pass(case: dict[str, Any], table: BayesTable) -> float:
    chances = []
    for skill in case["skills"]:
        if skill["mustHave"]:
            unknown = skill["status"] == "unknown"
            covered = table.unknown_skill_prior if unknown else skill["confidence"]
            chances.append(1 - skill["requirementConfidence"] * (1 - covered))
    given = case["experience"]
    experience = table.exp_match_prior if given is None else float(given)
    return pgmpy_pass(chances, experience, table)


def compare(cases: list[dict[str, Any]]) -> pd.DataFrame:
    table = load_table()
    rows = []
    for number, case in enumerate(cases, start=1):
        levels, ours = our_pass(case)
        hand = case["hand"]["pass"]
        library = library_pass(case, table)
        rows.append(
            {
                "case": number,
                "name": case["name"],
                **{level: round(levels[level], 9) for level in LEVELS},
                **{f"hand_{level}": case["hand"]["skillsMet"][level] for level in LEVELS},
                "ours": round(ours, 9),
                "hand": hand,
                "pgmpy": round(library, 9),
                "difference_hand": round(abs(ours - hand), 9),
                "difference_pgmpy": round(abs(ours - library), 9),
                "working": case["working"],
            }
        )
    return pd.DataFrame(rows)


def target_met(results: pd.DataFrame, tolerance: float) -> bool:
    largest = results[["difference_hand", "difference_pgmpy"]].max().max()
    levels = max((results[level] - results[f"hand_{level}"]).abs().max() for level in LEVELS)
    return bool(largest < tolerance and levels < tolerance)


def draw(results: pd.DataFrame, path: Path) -> None:
    figure, axes = new_chart(
        "Chance of passing: our code, by hand and pgmpy",
        f"P(PassScreening) on {len(results)} cases",
    )
    marks = (("ours", "Our code", 14, "o"), ("hand", "By hand", 9, "s"), ("pgmpy", "pgmpy", 5, "D"))
    for colour, (column, name, size, shape) in zip(SERIES, marks, strict=True):
        axes.plot(
            results["case"],
            results[column],
            linestyle="none",
            marker=shape,
            markersize=size,
            color=colour,
            markeredgecolor=SURFACE,
            label=name,
        )
    axes.set_ylim(0, 1)
    axes.set_xticks(results["case"])
    label_axes(axes, "Case", "P(PassScreening)")
    axes.legend(frameon=False, labelcolor=INK, loc="upper right", ncols=3)
    figure.subplots_adjust(left=0.09, right=0.98, top=0.83, bottom=0.12)
    save(figure, path)
