import pytest

from app.uncertainty.bayes import load_table
from probability_check.check import compare, load_cases, target_met
from probability_check.network import pgmpy_pass


def test_every_case_matches_the_hand_calculation_and_pgmpy() -> None:
    data = load_cases()
    assert len(data["cases"]) == 10
    assert target_met(compare(data["cases"]), data["tolerance"])


def test_a_wrong_hand_value_misses_the_target() -> None:
    data = load_cases()
    data["cases"][0]["hand"]["pass"] += 0.002
    assert not target_met(compare(data["cases"]), data["tolerance"])


def test_the_library_network_reads_the_table() -> None:
    table = load_table()
    assert pgmpy_pass([1.0], 0.0, table) == pytest.approx(table.pass_given[("all", False)])
    assert pgmpy_pass([0.0], 1.0, table) == pytest.approx(table.pass_given[("few", True)])
    assert pgmpy_pass([1.0, 1.0, 0.0], 1.0, table) == pytest.approx(
        table.pass_given[("most", True)]
    )
    assert pgmpy_pass([1.0, 0.0, 0.0], 0.0, table) == pytest.approx(
        table.pass_given[("some", False)]
    )
