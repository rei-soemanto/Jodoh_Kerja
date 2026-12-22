import hashlib
from pathlib import Path

import pandas as pd
import pytest

from extraction.baseline import keyword_skills
from extraction.nerskill import (
    Sentence,
    exact,
    load_sentences,
    only_soft,
    parse_sentences,
    partial,
    phrase_spans,
    sample,
    skill_pieces,
)
from extraction.postings import (
    Posting,
    load_postings,
    ocr_drop,
    posting_row,
    posting_scores,
    read_postings,
)
from extraction.scores import Counts, compare_sets

WORDS = "akrab\tO\nasp.net\tB-Tech\ncore\tI-Tech\n(c#)\tB-Tech\nteamwork\tB-SSkill\n"


def test_counts_give_precision_recall_and_f1() -> None:
    counts = compare_sets({"python", "sql", "git"}, {"python", "sql", "docker", "java"})
    assert counts == Counts(2, 1, 2)
    assert counts.precision == pytest.approx(2 / 3)
    assert counts.recall == pytest.approx(0.5)
    assert counts.f1 == pytest.approx(4 / 7)
    assert Counts().f1 == 0


def test_the_baseline_matches_whole_names_only() -> None:
    assert keyword_skills("Menguasai Python dan MySQL") == {"python", "mysql"}
    assert "java" not in keyword_skills("JavaScript developer")
    assert "golang" not in keyword_skills("We go further")


def test_there_are_thirty_postings_with_both_methods() -> None:
    postings = load_postings()
    assert len(postings) == 30
    rows = read_postings(postings[:2], reader=lambda source: set())
    assert list(rows["method"]) == ["baseline", "jodoh-kerja"] * 2


def test_perfect_reading_scores_one() -> None:
    postings = [posting for posting in load_postings() if posting.skills]
    gold = {posting.text: set(posting.skills) for posting in postings}
    scores = posting_scores(read_postings(postings, reader=lambda source: gold[source]))
    ours = scores[scores["method"] == "jodoh-kerja"]
    assert set(ours["f1"]) == {1.0}


def test_the_ocr_drop_compares_the_two_readings() -> None:
    posting = Posting("id-01", "id", "", frozenset({"python", "sql"}))
    rows = pd.DataFrame(
        [
            posting_row(posting, "text", {"python", "sql"}),
            posting_row(posting, "image", {"python"}),
        ]
    )
    assert ocr_drop(rows) == pytest.approx(1 - 2 / 3)


@pytest.mark.parametrize(
    "content",
    [
        WORDS + "\nsql\tB-Tech\n",
        "Sentence#\tWord\tTag\n"
        + "".join(f"1\t{line}\n" for line in WORDS.splitlines())
        + "2\tsql\tB-Tech\n",
    ],
)
def test_sentences_are_read_with_or_without_a_number_column(content: str) -> None:
    sentences = parse_sentences(content)
    assert [sentence.text for sentence in sentences] == ["akrab asp.net core (c#) teamwork", "sql"]
    first = sentences[0]
    assert {first.text[a:b] for a, b in first.skills} == {"asp.net core", "(c#)"}
    assert {first.text[a:b] for a, b in first.soft_skills} == {"teamwork"}


def test_spans_are_compared_exactly_and_by_overlap() -> None:
    gold = frozenset({(0, 12), (20, 23)})
    found = {(0, 7), (20, 23), (30, 35)}
    assert exact(found, gold) == Counts(1, 2, 1)
    assert partial(found, gold) == Counts(2, 1, 0)


def test_soft_skills_do_not_count_against_either_method() -> None:
    sentence = Sentence("teamwork python", frozenset({(9, 15)}), frozenset({(0, 8)}))
    assert only_soft((0, 8), sentence)
    assert not only_soft((9, 15), sentence)
    assert not only_soft((0, 15), sentence)


def test_every_occurrence_of_a_phrase_becomes_a_span() -> None:
    assert phrase_spans("sql dan sql", ["sql"]) == {(0, 3), (8, 11)}


def test_a_phrase_is_found_only_as_whole_words() -> None:
    assert phrase_spans("MySQL dan SQL", ["SQL"]) == {(10, 13)}


def test_phrases_are_split_and_trimmed_as_the_app_does() -> None:
    assert skill_pieces(["dan", "Menguasai Python", "Python/Go", "Memahami konsep"]) == [
        "Python",
        "Python",
        "Go",
        "konsep",
    ]


def test_the_sample_is_fixed_by_the_seed() -> None:
    sentences = [Sentence(str(n), frozenset(), frozenset()) for n in range(50)]
    assert sample(sentences, 5, 1) == sample(sentences, 5, 1)
    assert len(sample(sentences, 5, 1)) == 5
    assert sample(sentences, 0, 1) == sentences


def test_a_changed_dataset_file_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "NERSkill.Id.txt"
    path.write_bytes(WORDS.encode())
    with pytest.raises(ValueError):
        load_sentences(path)
    digest = hashlib.sha256(WORDS.encode()).hexdigest()
    assert len(load_sentences(path, digest)) == 1
