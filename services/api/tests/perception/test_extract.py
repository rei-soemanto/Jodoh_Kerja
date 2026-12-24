from collections.abc import Callable

import pytest

from app.perception.cache import PerceptionCache, document_key
from app.perception.extract import (
    Span,
    combine_spans,
    extract_cv,
    extract_posting,
    merge_spans,
    preference_units,
    split_segments,
)
from app.perception.models import Models
from app.perception.results import Extraction, OcrPiece, Phrase, TokenPrediction


def by_text(phrases: list[Phrase]) -> dict[str, Phrase]:
    return {phrase.text: phrase for phrase in phrases}


def token(label: str, score: float, start: int, end: int) -> TokenPrediction:
    return TokenPrediction(label=label, score=score, start=start, end=end)


def test_subwords_join_their_word_and_punctuation_is_trimmed() -> None:
    text = "Menguasai PostgreSQL, Git"
    predictions = [
        token("O", 0.99, 0, 9),
        token("B-SKILL", 0.9, 10, 16),
        token("I-SKILL", 0.2, 16, 20),
        token("O", 0.6, 20, 21),
        token("B-SKILL", 0.8, 22, 25),
    ]
    spans = merge_spans(text, predictions, frozenset({"SKILL"}), "skill")
    assert [(text[span.start : span.end], span.confidence) for span in spans] == [
        ("PostgreSQL", 0.9),
        ("Git", 0.8),
    ]


def test_a_line_break_ends_a_phrase() -> None:
    text = "Django\n- Git\n\nPENDIDIKAN"
    predictions = [
        token("B-SKILL", 0.7, 0, 6),
        token("I-SKILL", 0.7, 6, 7),
        token("I-SKILL", 0.7, 7, 8),
        token("B-SKILL", 0.9, 9, 12),
        token("I-SKILL", 0.5, 12, 14),
        token("I-SKILL", 0.5, 14, 24),
    ]
    spans = merge_spans(text, predictions, frozenset({"SKILL"}), "skill")
    assert [text[span.start : span.end] for span in spans] == ["Django", "Git", "PENDIDIKAN"]


def test_labels_without_a_type_are_merged() -> None:
    text = "build and maintain APIs"
    predictions = [
        token("B", 0.9, 0, 5),
        token("I", 0.7, 6, 9),
        token("I", 0.8, 10, 18),
        token("I", 0.6, 19, 23),
    ]
    spans = merge_spans(text, predictions, frozenset({""}), "skill")
    assert [text[span.start : span.end] for span in spans] == ["build and maintain APIs"]
    assert spans[0].confidence == pytest.approx(0.75)


def test_other_cv_labels_are_dropped() -> None:
    text = "Junior Developer Python"
    predictions = [
        token("B-JOB_TITLE", 0.9, 0, 6),
        token("I-JOB_TITLE", 0.9, 7, 16),
        token("I-SKILL", 0.8, 17, 23),
    ]
    spans = merge_spans(text, predictions, frozenset({"SKILL"}), "skill")
    assert [text[span.start : span.end] for span in spans] == ["Python"]


def test_overlapping_spans_from_both_posting_models_are_combined() -> None:
    combined = combine_spans(
        [
            Span(0, 23, "skill", 0.8),
            Span(19, 23, "knowledge", 0.9),
            Span(30, 36, "knowledge", 0.95),
        ]
    )
    assert combined == [Span(0, 23, "knowledge", 0.9), Span(30, 36, "knowledge", 0.95)]


def test_long_text_is_split_at_line_and_word_limits() -> None:
    text = "satu dua tiga\nempat\nlima enam tujuh delapan"
    segments = split_segments(text, max_words=3)
    assert [segment.text for segment in segments] == [
        "satu dua tiga",
        "empat",
        "lima enam tujuh",
        "delapan",
    ]
    for segment in segments:
        assert text[segment.start : segment.start + len(segment.text)] == segment.text


def test_cv_skills_come_with_confidence(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    read_fixture: Callable[[str, str], str],
) -> None:
    extraction = extract_cv(read_fixture("cvs", "junior-backend-docker"), make_models(), cache)
    phrases = by_text(extraction.phrases)
    assert set(phrases) == {"Python", "SQL", "docker", "kueri", "kueri SQL"}
    assert phrases["kueri SQL"].confidence == 0.93
    assert phrases["docker"].confidence == 0.62
    assert phrases["kueri"].confidence == 0.6
    assert all(phrase.source == "cv" and phrase.label == "skill" for phrase in phrases.values())
    assert extraction.experience_years == 1.0
    assert extraction.warnings == []


def test_repeated_skills_keep_the_highest_confidence(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    read_fixture: Callable[[str, str], str],
) -> None:
    extraction = extract_cv(read_fixture("cvs", "junior-data-analyst"), make_models(), cache)
    texts = [phrase.text for phrase in extraction.phrases]
    assert texts.count("Python") == 1
    assert {"Python", "Microsoft Excel", "Excel"} <= set(texts)


def test_pdf_cv_with_few_skills_asks_for_text(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    make_pdf: Callable[[list[str]], bytes],
) -> None:
    extraction = extract_cv(make_pdf(["KEAHLIAN", "Python"]), make_models(), cache)
    assert [phrase.text for phrase in extraction.phrases] == ["Python"]
    assert [warning.code for warning in extraction.warnings] == ["few_skills_found"]


def test_scanned_pdf_cv_gives_only_the_scanned_warning(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    make_pdf: Callable[[list[str]], bytes],
) -> None:
    extraction = extract_cv(make_pdf([]), make_models(), cache)
    assert extraction.phrases == []
    assert [warning.code for warning in extraction.warnings] == ["scanned_pdf"]


def test_text_posting_marks_preferred_skills(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    read_fixture: Callable[[str, str], str],
) -> None:
    extraction = extract_posting(
        read_fixture("postings", "backend-developer"), make_models(), cache
    )
    phrases = by_text(extraction.phrases)
    assert phrases["Python"].must_have is True
    assert phrases["SQL"].must_have is True
    assert phrases["Git"].must_have is True
    assert phrases["Docker"].must_have is False
    assert "Build and maintain APIs" not in phrases
    assert phrases["Python"].label == "knowledge"
    assert all(phrase.ocr_confidence == 1.0 for phrase in phrases.values())
    assert extraction.experience_years == 1.0
    assert extraction.warnings == []


@pytest.mark.parametrize(
    ("text", "preferred"),
    [
        ("Syarat:\n- Python\nNilai plus:\n- Docker\n", {"Python": False, "Docker": True}),
        ("Menguasai Python. Docker diutamakan.", {"Python": False, "Docker": True}),
        ("Requirements\n- Python\n- Docker (nice-to-have)\n", {"Python": False, "Docker": True}),
        ("Preferred\n- Docker\nSyarat\n- Python\n", {"Python": False, "Docker": True}),
        ("Requirements\nStrong Python\nNice to have\nDocker\n", {"Python": False, "Docker": True}),
        ("Nilai plus\nDocker\nSyarat\nMenguasai Python\n", {"Python": False, "Docker": True}),
        ("Diutamakan Docker\nMenguasai Python\n", {"Python": False, "Docker": True}),
    ],
)
def test_cue_words_mark_a_sentence_or_a_section(text: str, preferred: dict[str, bool]) -> None:
    units = preference_units(text)
    for word, expected in preferred.items():
        start = text.index(word)
        assert any(u.start <= start < u.end and u.preferred for u in units) is expected


def test_image_posting_keeps_the_ocr_confidence(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    make_png: Callable[..., bytes],
) -> None:
    pieces = [
        OcrPiece("LOWONGAN", 0.99, left=0, top=0, bottom=10),
        OcrPiece("Menguasai", 0.97, left=0, top=20, bottom=30),
        OcrPiece("Python", 0.96, left=60, top=21, bottom=31),
        OcrPiece("Terbiasa", 0.95, left=0, top=40, bottom=50),
        OcrPiece("Docker", 0.41, left=60, top=40, bottom=50),
    ]
    extraction = extract_posting(make_png(), make_models(pieces), cache)
    phrases = by_text(extraction.phrases)
    assert phrases["Python"].ocr_confidence == 0.96
    assert phrases["Docker"].ocr_confidence == 0.41
    assert phrases["Docker"].must_have is True
    assert [warning.code for warning in extraction.warnings] == ["low_ocr_confidence"]


def test_results_are_cached_per_document(
    make_models: Callable[..., Models],
    cache: PerceptionCache,
    read_fixture: Callable[[str, str], str],
) -> None:
    models = make_models()
    text = read_fixture("cvs", "backend-developer")
    first = extract_cv(text, models, cache)
    second = extract_cv(text, models, cache)
    assert first is second
    assert models.cv.calls == 1
    cache.forget(document_key("cv", text))
    extract_cv(text, models, cache)
    assert models.cv.calls == 2


def test_cache_entries_expire_and_are_bounded() -> None:
    now = [0.0]
    cache = PerceptionCache(lifetime_seconds=10, max_entries=2, clock=lambda: now[0])
    empty = Extraction(phrases=[], experience_years=None, warnings=[])
    cache.remember("a", lambda: empty)
    cache.remember("b", lambda: empty)
    cache.remember("c", lambda: empty)
    assert len(cache) == 2
    now[0] = 11
    assert len(cache) == 0


def silent_models(make_models: Callable[..., Models]) -> Models:
    models = make_models()
    for tagger in (models.cv, models.skill, models.knowledge):
        tagger.vocabulary = {}
    return models


def test_skill_names_the_models_miss_are_still_found(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = (
        "PROFIL\nSuka belajar Docker.\n\nKEAHLIAN\n- Python, Microsoft Excel\n\n"
        "PROYEK\nDashboard dengan Tableau\n"
    )
    phrases = by_text(extract_cv(text, silent_models(make_models), cache).phrases)
    assert set(phrases) == {"Docker", "Python", "Microsoft Excel", "Tableau"}
    assert phrases["Python"].confidence == 0.98
    assert phrases["Microsoft Excel"].confidence == 0.98
    assert phrases["Docker"].confidence == 0.6
    assert phrases["Tableau"].confidence == 0.6


@pytest.mark.parametrize(
    ("text", "expected"), [("KEAHLIAN\nPython, Docker", 0.98), ("Docker", 0.62)]
)
def test_a_name_the_model_also_tags_keeps_the_higher_confidence(
    make_models: Callable[..., Models], cache: PerceptionCache, text: str, expected: float
) -> None:
    phrases = by_text(extract_cv(text, make_models(), cache).phrases)
    assert phrases["Docker"].confidence == expected


@pytest.mark.parametrize("heading", ["Skills", "Technical Skills:", "Kemampuan", "Keterampilan"])
def test_every_skills_heading_counts(
    make_models: Callable[..., Models], cache: PerceptionCache, heading: str
) -> None:
    text = f"{heading}\nPython\nPendidikan\nSQL dasar"
    phrases = by_text(extract_cv(text, silent_models(make_models), cache).phrases)
    assert phrases["Python"].confidence == 0.98
    assert phrases["SQL"].confidence == 0.6


def test_short_skill_names_are_found_in_a_posting(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Syarat\n- Scripting (Python/Bash/Go)\n- Pernah ikut go-live aplikasi\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert set(phrases) == {"Python", "Bash", "Go"}
    assert phrases["Go"].must_have is True


def test_a_model_phrase_wins_over_a_name_inside_it(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Build and maintain APIs for our delivery platform\nStrong Python skills\n"
    texts = [phrase.text for phrase in extract_posting(text, make_models(), cache).phrases]
    assert "Build and maintain APIs" in texts
    assert "APIs" not in texts


def test_only_requirement_sections_are_read_when_the_post_has_them(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = (
        "LOWONGAN Backend Developer\nTentang kami\nKami memakai Docker di Jakarta\n"
        "Persyaratan:\n- Menguasai Python\nKeahlian teknis:\n- SQL\n"
        "Benefit:\n- Belajar Kotlin gratis\n"
    )
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert set(phrases) == {"Python", "SQL"}


def test_headings_still_count_when_the_bullets_are_lost(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Designer\nWho you are\nFluent in Figma\nNice to have\nDocker\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert {name: phrase.must_have for name, phrase in phrases.items()} == {
        "Figma": True,
        "Docker": False,
    }


def test_a_post_with_only_an_optional_section_is_read_whole(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Kami butuh orang yang menguasai Python\nNilai plus:\n- Docker\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert {name: phrase.must_have for name, phrase in phrases.items()} == {
        "Python": True,
        "Docker": False,
    }


def test_a_post_without_requirement_headings_is_read_whole(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Kami mencari developer yang menguasai Python dan Docker."
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert set(phrases) == {"Python", "Docker"}


def test_a_whole_name_replaces_model_fragments_inside_it(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    models = silent_models(make_models)
    models.skill.vocabulary = {"sama": ("", 0.67), "dalam": ("", 0.7)}
    text = "Kualifikasi\n- Mampu bekerja sama dalam tim\n- Menguasai PHP dan framework Laravel\n"
    texts = [phrase.text for phrase in extract_posting(text, models, cache).phrases]
    assert "bekerja sama" in texts
    assert "sama" not in texts


@pytest.mark.parametrize(
    "line", ["- Sertifikasi preferred: AWS", "- Hands-on experience in testing:"]
)
def test_a_labelled_bullet_does_not_start_a_section(
    make_models: Callable[..., Models], cache: PerceptionCache, line: str
) -> None:
    text = f"- Menguasai Python dan Docker\n{line}\n- SQL\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert {"Python", "Docker", "SQL"} <= set(phrases)


@pytest.mark.parametrize(
    "wrapped",
    [
        "- Pengalaman 1 tahun di\nbidang operasional",
        "- Pengalaman 1 tahun di\n\nbidang operasional",
        "- Pengalaman 1 tahun mengelola sistem\ndan aplikasi internal",
        "- Menguasai Git dan\nSQL Server",
        "- Menguasai Git, MySQL,\nSQL Server",
        "- Menguasai salah satu dari\nBahasa Pemrograman Berikut:",
    ],
)
def test_a_wrapped_line_does_not_end_the_section(
    make_models: Callable[..., Models], cache: PerceptionCache, wrapped: str
) -> None:
    text = f"Persyaratan:\n{wrapped}\n- Python\n- Docker\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert {"Python", "Docker"} <= set(phrases)


def test_a_wrapped_line_keeps_the_optional_section(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Requirements:\n- Python\nNice to have:\n- Worked with\ncloud tools\n- Docker\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert phrases["Python"].must_have is True
    assert phrases["Docker"].must_have is False


@pytest.mark.parametrize("heading", ["Yang kami tawarkan", "What you get", "Benefits"])
def test_an_unknown_heading_after_a_bullet_still_ends_the_section(
    make_models: Callable[..., Models], cache: PerceptionCache, heading: str
) -> None:
    text = f"Persyaratan:\n- Menguasai Python\n{heading}\n- Belajar Docker\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert set(phrases) == {"Python"}


def test_names_in_a_posting_keep_the_preference_and_ocr_confidence(
    make_models: Callable[..., Models], cache: PerceptionCache, make_png: Callable[..., bytes]
) -> None:
    pieces = [
        OcrPiece("Syarat:", 0.99, 0, 0, 10),
        OcrPiece("- Kotlin", 0.4, 0, 20, 30),
        OcrPiece("Nilai plus:", 0.99, 0, 40, 50),
        OcrPiece("- Flutter", 0.95, 0, 60, 70),
    ]
    models = silent_models(make_models)
    models = Models(models.cv, models.skill, models.knowledge, make_models(pieces).ocr)
    phrases = by_text(extract_posting(make_png(), models, cache).phrases)
    assert phrases["Kotlin"].must_have is True
    assert phrases["Kotlin"].ocr_confidence == 0.4
    assert phrases["Flutter"].must_have is False


def test_a_posting_shows_tools_the_models_miss(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "Syarat\n- Terbiasa dengan Grafana dan CI/CD\n"
    phrases = by_text(extract_posting(text, silent_models(make_models), cache).phrases)
    assert set(phrases) == {"Grafana", "CI/CD"}
    assert phrases["Grafana"].label == "tool"


def test_the_cv_keeps_every_listed_item_as_a_name(
    make_models: Callable[..., Models], cache: PerceptionCache
) -> None:
    text = "KEAHLIAN\nMonitoring: Zabbix, Fiori\n\nPROYEK\nDashboard Grafana untuk toko\n"
    extraction = extract_cv(text, silent_models(make_models), cache)
    names = {phrase.text: phrase.confidence for phrase in extraction.names}
    assert extraction.phrases == []
    assert names["Zabbix"] == names["Fiori"] == 0.98
    assert names["Grafana"] == 0.6
