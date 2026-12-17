from dataclasses import dataclass

import pytest

from app.knowledge.chaining import decide, explain
from app.knowledge.facts import build_facts, forward_chain
from app.knowledge.graph import load_graph
from app.normalise.normalise import UNKNOWN, SkillMention
from tests.knowledge.cases import mention


@dataclass(frozen=True)
class Pair:
    name: str
    cv: dict[str, float]
    posting: list[SkillMention]
    verdict: str
    statuses: dict[str, str]


def need(skill_id: str, ocr: float = 1.0, must_have: bool = True) -> SkillMention:
    return mention(skill_id, ocr=ocr, must_have=must_have)


def outside(text: str) -> SkillMention:
    return mention(UNKNOWN, text=text)


PAIRS = [
    Pair(
        "proposal Django and PostgreSQL",
        {"django": 0.97, "postgresql": 0.96, "git": 0.95},
        [need("python"), need("sql"), need("git")],
        "qualified",
        {"Python": "matched", "SQL": "matched", "Git": "matched"},
    ),
    Pair(
        "proposal junior data analyst",
        {"python": 0.98, "excel": 0.93},
        [need("python"), need("sql"), need("pandas"), need("tableau")],
        "not_qualified",
        {"Python": "matched", "SQL": "missing", "pandas": "missing", "Tableau": "missing"},
    ),
    Pair(
        "proposal Docker read with low confidence",
        {"python": 0.98, "sql": 0.95, "docker": 0.62},
        [need("python"), need("sql"), need("docker")],
        "undetermined",
        {"Python": "matched", "SQL": "matched", "Docker": "uncertain"},
    ),
    Pair("Laravel implies PHP", {"laravel": 0.9}, [need("php")], "qualified", {"PHP": "matched"}),
    Pair(
        "Next.js implies React and JavaScript",
        {"nextjs": 0.88},
        [need("javascript"), need("react")],
        "qualified",
        {"JavaScript": "matched", "React": "matched"},
    ),
    Pair("MySQL covers SQL", {"mysql": 0.91}, [need("sql")], "qualified", {"SQL": "matched"}),
    Pair(
        "SQL does not cover MySQL",
        {"sql": 0.91},
        [need("mysql")],
        "not_qualified",
        {"MySQL": "missing"},
    ),
    Pair(
        "missing wins over uncertain",
        {"spring-boot": 0.9},
        [need("java"), need("docker"), need("aws", ocr=0.3)],
        "not_qualified",
        {"Java": "matched", "Docker": "missing", "Amazon Web Services": "uncertain"},
    ),
    Pair(
        "Flutter covers Flutter and Dart",
        {"flutter": 0.93},
        [need("dart"), need("flutter")],
        "qualified",
        {"Dart": "matched", "Flutter": "matched"},
    ),
    Pair(
        "React Native implies JavaScript",
        {"react-native": 0.86},
        [need("javascript")],
        "qualified",
        {"JavaScript": "matched"},
    ),
    Pair(
        "a requirement outside the graph",
        {"python": 0.95},
        [need("python"), outside("Kubernetes")],
        "undetermined",
        {"Python": "matched", "Kubernetes": "unknown"},
    ),
    Pair(
        "a missing preferred skill",
        {"python": 0.95, "git": 0.9},
        [need("python"), need("git"), need("docker", must_have=False)],
        "qualified",
        {"Python": "matched", "Git": "matched", "Docker": "missing"},
    ),
    Pair(
        "a requirement hard to read in the image",
        {"python": 0.95},
        [need("python"), need("docker", ocr=0.4)],
        "undetermined",
        {"Python": "matched", "Docker": "uncertain"},
    ),
    Pair(
        "an unclear image word the CV covers",
        {"docker": 0.9},
        [need("docker", ocr=0.4)],
        "qualified",
        {"Docker": "matched"},
    ),
    Pair(
        "a low confidence skill through R1",
        {"django": 0.5},
        [need("python")],
        "undetermined",
        {"Python": "uncertain"},
    ),
    Pair(
        "an empty CV",
        {},
        [need("sql"), need("excel")],
        "not_qualified",
        {"SQL": "missing", "Microsoft Excel": "missing"},
    ),
    Pair(
        "Cisco networking without Linux",
        {"cisco-networking": 0.9},
        [need("computer-networking"), need("linux")],
        "not_qualified",
        {"Computer Networking": "matched", "Linux": "missing"},
    ),
    Pair(
        "Oracle covers SQL but Linux is unsure",
        {"oracle-database": 0.9, "linux": 0.65},
        [need("sql"), need("linux")],
        "undetermined",
        {"SQL": "matched", "Linux": "uncertain"},
    ),
    Pair(
        "Vue and TypeScript without HTML and CSS",
        {"vue": 0.88, "typescript": 0.9},
        [need("javascript"), need("html"), need("css")],
        "not_qualified",
        {"JavaScript": "matched", "HTML": "missing", "CSS": "missing"},
    ),
    Pair(
        "Pandas implies Python for machine learning",
        {"machine-learning": 0.9, "pandas": 0.8},
        [need("python"), need("machine-learning"), need("pandas")],
        "qualified",
        {"Python": "matched", "Machine Learning": "matched", "pandas": "matched"},
    ),
]


def test_there_are_twenty_pairs() -> None:
    assert len(PAIRS) == 20


@pytest.mark.parametrize("pair", PAIRS, ids=lambda pair: pair.name)
def test_each_pair_gets_its_known_verdict(pair: Pair) -> None:
    cv = [mention(skill_id, confidence) for skill_id, confidence in pair.cv.items()]
    results = explain(forward_chain(build_facts(cv, pair.posting, load_graph(), 0.7)))
    assert {result.name: result.status for result in results} == pair.statuses
    assert decide(results).verdict == pair.verdict
