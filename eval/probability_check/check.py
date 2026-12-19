import json
from pathlib import Path
from typing import Any

import pandas as pd

from app.schemas import Experience, SkillResult
from app.uncertainty.bayes import BayesTable, load_table, pass_probability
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


def our_pass(case: dict[str, Any]) -> tuple[float, float]:
    experience = Experience(
        match=case["experience"],
        source="unknown" if case["experience"] is None else "extracted",
        required_years=None,
        found_years=None,
    )
    skills = [skill_result(number, skill) for number, skill in enumerate(case["skills"], start=1)]
    answer = pass_probability(skills, experience)
    return answer.must_have_all, answer.pass_screening


def library_pass(case: dict[str, Any], table: BayesTable) -> float:
    chances = [
        1 - skill["requirementConfidence"] * (1 - skill["confidence"])
        for skill in case["skills"]
        if skill["mustHave"] and skill["status"] != "unknown"
    ]
    given = case["experience"]
    experience = table.exp_match_prior if given is None else float(given)
    return pgmpy_pass(chances, experience, table)


def compare(cases: list[dict[str, Any]]) -> pd.DataFrame:
    table = load_table()
    rows = []
    for number, case in enumerate(cases, start=1):
        must_have, ours = our_pass(case)
        hand = case["hand"]["pass"]
        library = library_pass(case, table)
        rows.append(
            {
                "case": number,
                "name": case["name"],
                "must_have_all": round(must_have, 9),
                "hand_must_have_all": case["hand"]["mustHaveAll"],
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
    must_have = (results["must_have_all"] - results["hand_must_have_all"]).abs().max()
    return bool(largest < tolerance and must_have < tolerance)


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
    axes.set_ylim(0, 0.7)
    axes.set_xticks(results["case"])
    label_axes(axes, "Case", "P(PassScreening)")
    axes.legend(frameon=False, labelcolor=INK, loc="upper right", ncols=3)
    figure.subplots_adjust(left=0.09, right=0.98, top=0.83, bottom=0.12)
    save(figure, path)
