import json

import pytest

from app.knowledge.graph import load_graph
from app.normalise.normalise import UNKNOWN, SkillMention
from reachability.__main__ import SETTINGS_FILE
from reachability.check import FOLDERS, Posting, check, falls, load, same_name, summary, target_met


def mention(skill_id: str, text: str, named: bool = True) -> SkillMention:
    return SkillMention(skill_id, text, 0.98, 1.0, True, None, None, named)


MENTIONS = {
    "clean": [mention("python", "Python"), mention(UNKNOWN, "Grafana")],
    "noisy": [mention("python", "Python"), mention(UNKNOWN, "GPA")],
    "filtered": [mention("python", "Python"), mention(UNKNOWN, "kebutuhan", named=False)],
}
POSTINGS = [
    Posting("clean", "clean", ("Grafana",)),
    Posting("noisy", "noisy", ()),
    Posting("filtered", "filtered", ()),
]


def test_the_two_folders_hold_the_two_sets() -> None:
    assert len(load(FOLDERS["development"])) == 30
    assert len(load(FOLDERS["holdout"])) == 12


def test_each_kind_of_phrase_is_counted_once() -> None:
    rows = check(POSTINGS, lambda text: MENTIONS[text]).set_index("posting")
    assert rows["noise"].to_dict() == {"clean": 0, "noisy": 1, "filtered": 0}
    assert rows["labelled_shown"].to_dict() == {"clean": 1, "noisy": 0, "filtered": 0}
    assert rows["other_phrases"].to_dict() == {"clean": 0, "noisy": 0, "filtered": 1}
    assert rows["graph_cv_verdict"].to_dict() == {
        "clean": "undetermined",
        "noisy": "undetermined",
        "filtered": "qualified",
    }
    assert rows.loc["clean", "naming_cv_verdict"] == "qualified"
    assert rows["graph_cv_chance"]["filtered"] > rows["graph_cv_chance"]["clean"]


def test_the_target_needs_every_part() -> None:
    settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    result = summary(check(POSTINGS, lambda text: MENTIONS[text]))
    assert target_met(result, settings)
    for change in (
        {"noise_per_posting": 3},
        {"labelled_shown_share": 0.5},
        {"clean_and_qualified": 0},
        {"chance_never_rises": False},
    ):
        assert not target_met(result | change, settings)


def test_a_rising_or_flat_chance_is_caught() -> None:
    assert falls([0.8, 0.5, 0.5, 0.1])
    assert not falls([0.8, 0.5, 0.6])
    assert not falls([0.5, 0.5])


@pytest.mark.parametrize(
    ("shown", "labelled", "same"),
    [("SuccessFactors", "SAP SuccessFactors", True), ("Go", "Google", False)],
)
def test_names_are_compared_as_whole_words(shown: str, labelled: str, same: bool) -> None:
    assert same_name(shown, labelled) is same


def test_the_graph_is_not_empty() -> None:
    assert len(load_graph().ids()) == 74
