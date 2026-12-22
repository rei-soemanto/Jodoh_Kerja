import json
from dataclasses import dataclass, field
from functools import cache, cached_property
from pathlib import Path

from app.normalise.config import SKILLS_FILE, SOFT_SKILLS_FILE


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    hours: float
    implies: tuple[str, ...]
    equivalent: tuple[str, ...]
    prereq: tuple[str, ...]


@dataclass(frozen=True)
class SkillGraph:
    skills: dict[str, Skill]
    soft_skills: dict[str, str] = field(default_factory=dict)

    def __contains__(self, skill_id: object) -> bool:
        return skill_id in self.skills

    def __getitem__(self, skill_id: str) -> Skill:
        return self.skills[skill_id]

    def ids(self) -> list[str]:
        return list(self.skills)

    def is_soft(self, skill_id: str) -> bool:
        return skill_id in self.soft_skills

    def knows(self, skill_id: str) -> bool:
        return skill_id in self.skills or skill_id in self.soft_skills

    def name(self, skill_id: str) -> str:
        if skill_id in self.soft_skills:
            return self.soft_skills[skill_id]
        return self.skills[skill_id].name

    @cached_property
    def substitute_map(self) -> dict[str, tuple[str, ...]]:
        return {
            skill_id: tuple(
                other.id
                for other in self.skills.values()
                if other.id != skill_id and skill_id in other.equivalent
            )
            for skill_id in self.skills
        }

    def substitutes(self, skill_id: str) -> tuple[str, ...]:
        return self.substitute_map.get(skill_id, ())


def graph_from(data: dict, soft_data: dict | None = None) -> SkillGraph:
    soft = soft_data["skills"] if soft_data else []
    return SkillGraph(
        {
            entry["id"]: Skill(
                id=entry["id"],
                name=entry["name"],
                hours=entry["hours"],
                implies=tuple(entry["implies"]),
                equivalent=tuple(entry["equivalent"]),
                prereq=tuple(entry["prereq"]),
            )
            for entry in data["skills"]
        },
        {entry["id"]: entry["name"] for entry in soft},
    )


@cache
def load_graph(path: Path = SKILLS_FILE, soft_path: Path = SOFT_SKILLS_FILE) -> SkillGraph:
    return graph_from(
        json.loads(path.read_text(encoding="utf-8")),
        json.loads(soft_path.read_text(encoding="utf-8")),
    )
