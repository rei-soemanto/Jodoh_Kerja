import json
from dataclasses import dataclass
from functools import cache, cached_property
from pathlib import Path

from app.normalise.config import SKILLS_FILE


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

    def __contains__(self, skill_id: object) -> bool:
        return skill_id in self.skills

    def __getitem__(self, skill_id: str) -> Skill:
        return self.skills[skill_id]

    def ids(self) -> list[str]:
        return list(self.skills)

    def name(self, skill_id: str) -> str:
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


def graph_from(data: dict) -> SkillGraph:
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
        }
    )


@cache
def load_graph(path: Path = SKILLS_FILE) -> SkillGraph:
    return graph_from(json.loads(path.read_text(encoding="utf-8")))
