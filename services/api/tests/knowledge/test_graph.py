import json
import re
from pathlib import Path
from typing import Any

import pytest

SKILLS_FILE = Path(__file__).resolve().parents[4] / "data" / "skills" / "skills.json"
SKILL_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINKS = ("implies", "equivalent", "prereq")
PROPOSAL_SKILLS = {
    "python",
    "excel",
    "sql",
    "pandas",
    "tableau",
    "django",
    "postgresql",
    "mysql",
    "git",
    "docker",
}


@pytest.fixture(scope="module")
def skills() -> list[dict[str, Any]]:
    return json.loads(SKILLS_FILE.read_text(encoding="utf-8"))["skills"]


def test_every_skill_has_the_required_fields(skills: list[dict[str, Any]]) -> None:
    fields = {"id", "name", "aliases", "hours", "hoursSource", *LINKS}
    for skill in skills:
        assert set(skill) == fields, skill.get("id")
        assert SKILL_ID.fullmatch(skill["id"]), skill["id"]
        assert skill["name"].strip()
        assert skill["hours"] > 0, skill["id"]
        assert skill["hoursSource"].startswith("https://"), skill["id"]
        assert all(isinstance(alias, str) and alias.strip() for alias in skill["aliases"])


def test_skill_ids_are_unique(skills: list[dict[str, Any]]) -> None:
    ids = [skill["id"] for skill in skills]
    assert len(ids) == len(set(ids))


def test_a_name_or_alias_points_to_one_skill(skills: list[dict[str, Any]]) -> None:
    owner: dict[str, str] = {}
    for skill in skills:
        for written in {skill["name"].casefold(), *(a.casefold() for a in skill["aliases"])}:
            assert owner.setdefault(written, skill["id"]) == skill["id"], written


def test_every_link_points_to_another_known_skill(skills: list[dict[str, Any]]) -> None:
    ids = {skill["id"] for skill in skills}
    for skill in skills:
        for link in LINKS:
            targets = skill[link]
            assert len(targets) == len(set(targets)), (skill["id"], link)
            assert skill["id"] not in targets, (skill["id"], link)
            assert set(targets) <= ids, (skill["id"], link, set(targets) - ids)


def test_prerequisites_have_no_cycle(skills: list[dict[str, Any]]) -> None:
    prereq = {skill["id"]: skill["prereq"] for skill in skills}
    state: dict[str, str] = {}

    def visit(skill_id: str, path: list[str]) -> None:
        if state.get(skill_id) == "done":
            return
        assert state.get(skill_id) != "open", " -> ".join([*path, skill_id])
        state[skill_id] = "open"
        for target in prereq[skill_id]:
            visit(target, [*path, skill_id])
        state[skill_id] = "done"

    for skill_id in prereq:
        visit(skill_id, [])


def test_the_proposal_skills_are_in_the_graph(skills: list[dict[str, Any]]) -> None:
    assert PROPOSAL_SKILLS <= {skill["id"] for skill in skills}
