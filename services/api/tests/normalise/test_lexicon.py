import json

import pytest

from app.normalise.config import (
    CALIBRATION_FILE,
    SHARED,
    SKILLS_FILE,
    SOFT_SKILLS_FILE,
    SYNONYMS_FILE,
)
from app.normalise.lexicon import (
    Lexicon,
    find_names,
    lexical_key,
    make_lexicon,
    one_typo_apart,
    resolve,
    split_phrase,
)


def pieces(lexicon: Lexicon, text: str) -> list[tuple[str, str | None]]:
    return [(piece.text, piece.skill_id) for piece in split_phrase(lexicon, text)]


def test_the_dictionary_only_names_graph_skills_and_never_repeats_the_graph() -> None:
    skills = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))["skills"]
    dictionary = json.loads(SYNONYMS_FILE.read_text(encoding="utf-8"))
    graph_keys = {
        lexical_key(text)
        for skill in skills
        for text in [skill["id"], skill["name"], *skill["aliases"]]
    }
    seen: set[str] = set()
    for skill_id, phrases in dictionary["skills"].items():
        assert skill_id in {skill["id"] for skill in skills}, skill_id
        for written in phrases:
            key = lexical_key(written)
            assert key not in graph_keys, written
            assert key not in seen, written
            seen.add(key)
    make_lexicon(skills, dictionary["skills"], dictionary["ignoredWords"])


def test_a_phrase_owned_by_two_skills_is_refused() -> None:
    skills = [
        {"id": "sql", "name": "SQL", "aliases": []},
        {"id": "mysql", "name": "MySQL", "aliases": []},
    ]
    with pytest.raises(ValueError, match="belongs to both"):
        make_lexicon(skills, {"mysql": ["sql"]}, [])


def test_the_threshold_is_a_similarity() -> None:
    data = json.loads((SHARED / "normalise.json").read_text(encoding="utf-8"))
    assert 0 < data["similarityThreshold"] < 1


def test_the_calibration_phrases_use_graph_ids_or_unknown() -> None:
    ids = {
        skill["id"]
        for path in (SKILLS_FILE, SOFT_SKILLS_FILE)
        for skill in json.loads(path.read_text(encoding="utf-8"))["skills"]
    }
    phrases = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))["phrases"]
    assert {item["skill"] for item in phrases} <= ids | {"unknown"}
    assert len({item["text"].casefold() for item in phrases}) == len(phrases)


@pytest.mark.parametrize(
    ("written", "skill_id"),
    [
        ("Postgres", "postgresql"),
        ("basis data", "sql"),
        ("pangkalan data", "sql"),
        ("  PostgreSQL. ", "postgresql"),
        ("Laravel 10", "laravel"),
        ("Python 3.12", "python"),
        ("Vue3", "vue"),
        ("Machine-Learning", "machine-learning"),
        ("UI/UX", "ui-ux-design"),
        ("keamanan siber", "cybersecurity"),
        ("uji coba", "software-testing"),
    ],
)
def test_names_aliases_and_dictionary_phrases_are_found(
    lexicon: Lexicon, written: str, skill_id: str
) -> None:
    piece = resolve(lexicon, written)
    assert (piece.skill_id, piece.matched_by) == (skill_id, "synonym")


def test_a_phrase_naming_several_skills_is_split(lexicon: Lexicon) -> None:
    assert pieces(lexicon, "Python dan SQL") == [("Python", "python"), ("SQL", "sql")]
    assert pieces(lexicon, "HTML/CSS") == [("HTML", "html"), ("CSS", "css")]
    assert pieces(lexicon, "PHP (CodeIgniter/Laravel)") == [
        ("PHP", "php"),
        ("CodeIgniter", None),
        ("Laravel", "laravel"),
    ]
    assert pieces(lexicon, "Docker/Kubernetes/Helm") == [
        ("Docker", "docker"),
        ("Kubernetes", "kubernetes"),
        ("Helm", None),
    ]


def test_a_known_name_inside_a_longer_phrase_is_found(lexicon: Lexicon) -> None:
    assert pieces(lexicon, "CI/CD pipeline") == [("CI/CD pipeline", "ci-cd")]
    assert pieces(lexicon, "pemrograman Python lanjutan") == [("pemrograman Python", "python")]
    assert pieces(lexicon, "Git branching strategy") == [("Git", "git")]


def test_a_known_name_must_stand_alone(lexicon: Lexicon) -> None:
    assert pieces(lexicon, "javascripting") == [("javascripting", None)]
    assert pieces(lexicon, "NestJS") == [("NestJS", None)]
    assert pieces(lexicon, "go-live") == [("go-live", None)]


def test_short_names_count_only_as_a_whole_piece(lexicon: Lexicon) -> None:
    assert pieces(lexicon, "Python/Go") == [("Python", "python"), ("Go", "golang")]
    assert pieces(lexicon, "go live") == [("go live", None)]


def test_short_names_in_running_text_must_be_written_as_in_the_graph(lexicon: Lexicon) -> None:
    text = "scripting (Python/Bash/Go), tim QA, ML engineer. Siap go-live, Go-live, ux, go."
    assert [text[start:end] for start, end in find_names(lexicon, text)] == [
        "Python",
        "Bash",
        "Go",
        "QA",
        "ML",
    ]


def test_filler_words_are_not_skills(lexicon: Lexicon) -> None:
    assert pieces(lexicon, "dengan") == []
    assert pieces(lexicon, "Syarat") == []
    assert pieces(lexicon, "Requirements") == []
    assert pieces(lexicon, "memakai Pandas") == [("Pandas", "pandas")]
    assert pieces(lexicon, "pengalaman 3 tahun") == []
    assert pieces(lexicon, "-") == []
    assert pieces(lexicon, "e.g. Fortigate, Cisco") == [
        ("Fortigate", "fortigate"),
        ("Cisco", "cisco-networking"),
    ]
    assert pieces(lexicon, "tools seperti Trello") == [("Trello", None)]
    assert pieces(lexicon, ".NET dan C#") == [(".NET", "dotnet"), ("C#", "csharp")]


@pytest.mark.parametrize(
    ("written", "known", "close"),
    [
        ("pyhton", "python", True),
        ("laravell", "laravel", True),
        ("exel", "excel", True),
        ("nestjs", "nextjs", False),
        ("phyton", "python", False),
        ("python", "python", False),
        ("mssql", "mysql", False),
    ],
)
def test_one_typo_means_a_swap_an_extra_or_a_missing_letter(
    written: str, known: str, close: bool
) -> None:
    assert one_typo_apart(written, known) is close


def test_a_misspelt_skill_is_corrected(lexicon: Lexicon) -> None:
    for written, skill_id in [
        ("Pyhton", "python"),
        ("Postgress", "postgresql"),
        ("Dokcer", "docker"),
    ]:
        piece = resolve(lexicon, written)
        assert (piece.skill_id, piece.matched_by) == (skill_id, "spelling")


def test_short_or_unrelated_words_are_not_corrected(lexicon: Lexicon) -> None:
    for written in ["Gox", "Rust", "NuxtJS", "Trello", "Jakarta"]:
        assert resolve(lexicon, written).skill_id is None, written
