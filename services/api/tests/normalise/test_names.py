import json

import pytest

from app.normalise.config import TOOL_NAMES_FILE
from app.normalise.names import is_tool_name, name_key, styled_as_name, tool_names_in
from app.normalise.normalise import UNKNOWN, SkillIndex, normalise
from app.perception.results import Phrase


def names(text: str) -> list[str]:
    return [text[start:end] for start, end in tool_names_in(text)]


def test_the_list_is_sorted_unique_and_credits_its_sources() -> None:
    data = json.loads(TOOL_NAMES_FILE.read_text(encoding="utf-8"))
    assert data["names"] == sorted(set(data["names"]))
    assert "O*NET" in data["source"]
    assert "Stack Overflow" in data["source"]


@pytest.mark.parametrize(
    "word", ["project", "reporting", "design", "team", "data", "office", "fluent"]
)
def test_everyday_words_are_not_in_the_list(word: str) -> None:
    assert word not in json.loads(TOOL_NAMES_FILE.read_text(encoding="utf-8"))["names"]


def test_tool_names_are_found_in_running_text() -> None:
    text = "Terbiasa dengan Grafana, Prometheus dan Google Analytics.\nMemahami kebutuhan bisnis."
    assert names(text) == ["Grafana", "Prometheus", "Google Analytics"]


def test_the_longest_name_wins_and_never_crosses_a_break() -> None:
    assert names("Azure DevOps") == ["Azure DevOps"]
    assert names("Google\nAnalytics") == []


def test_a_name_must_be_written_like_a_name() -> None:
    assert names("we react to events and spring into action") == []
    assert not is_tool_name("kebutuhan")
    assert is_tool_name("Grafana")
    assert not is_tool_name("Grafana dashboards for teams")


@pytest.mark.parametrize("text", ["FortiManager", "ISO27001", "SDLC", "OutSystems", ".NET", "F#"])
def test_words_styled_as_names(text: str) -> None:
    assert styled_as_name(text)


@pytest.mark.parametrize("text", ["Kebutuhan", "Bachelor", "IT", "communication", "Develop"])
def test_plain_words_are_not_styled_as_names(text: str) -> None:
    assert not styled_as_name(text)


def test_versions_and_case_do_not_change_the_key() -> None:
    assert name_key("Grafana 10") == name_key("grafana")
    assert name_key("3.5") == "3.5"


@pytest.mark.parametrize(
    ("text", "label", "named"),
    [
        ("Grafana", "skill", True),
        ("kebutuhan", "knowledge", False),
        ("Develop", "skill", False),
        ("XYZQ", "knowledge", True),
        ("XYZQ", "skill", False),
    ],
)
def test_only_a_name_can_become_an_unknown_requirement(
    index: SkillIndex, text: str, label: str, named: bool
) -> None:
    mention = normalise([Phrase(text, label, 0.9, "posting")], index)[0]
    assert mention.skill_id == UNKNOWN
    assert mention.named is named
