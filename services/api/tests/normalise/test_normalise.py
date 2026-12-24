from app.normalise.calibrate import Case, best_threshold, embedding_cases, sweep, thresholds
from app.normalise.lexicon import Lexicon
from app.normalise.normalise import UNKNOWN, SkillIndex, SkillMention, normalise
from tests.normalise.conftest import SETTINGS, THRESHOLD, FakeEmbedder, phrase


def only(mentions: list[SkillMention]) -> SkillMention:
    assert len(mentions) == 1, mentions
    return mentions[0]


def test_an_alias_maps_to_its_skill_by_synonym(index: SkillIndex) -> None:
    mention = only(normalise([phrase("Postgres", confidence=0.88)], index))
    assert mention.skill_id == "postgresql"
    assert mention.matched_by == "synonym"
    assert mention.similarity is None
    assert mention.confidence == 0.88
    assert mention.text == "Postgres"


def test_an_indonesian_phrase_maps_through_the_dictionary(index: SkillIndex) -> None:
    mention = only(normalise([phrase("basis data")], index))
    assert (mention.skill_id, mention.matched_by) == ("sql", "synonym")


def test_a_phrase_with_no_close_skill_is_unknown(index: SkillIndex) -> None:
    mention = only(normalise([phrase("analisis data", confidence=0.7)], index))
    assert mention.skill_id == UNKNOWN
    assert mention.matched_by is None
    assert mention.similarity is None
    assert mention.text == "analisis data"
    assert mention.confidence == 0.7


def test_a_close_paraphrase_maps_by_embedding(index: SkillIndex) -> None:
    mention = only(normalise([phrase("Amazon Cloud")], index))
    assert (mention.skill_id, mention.matched_by) == ("aws", "embedding")
    assert mention.similarity is not None and mention.similarity >= THRESHOLD


def test_a_similarity_below_the_threshold_stays_unknown(index: SkillIndex) -> None:
    mentions = normalise([phrase("Phoenix Framework"), phrase("Svelte")], index)
    assert [mention.skill_id for mention in mentions] == [UNKNOWN, UNKNOWN]


def test_a_single_unknown_word_is_never_embedded(index: SkillIndex, embedder: FakeEmbedder) -> None:
    mention = only(normalise([phrase("Apps")], index))
    assert mention.skill_id == UNKNOWN
    assert embedder.calls[1:] == []


def test_a_misspelt_skill_maps_by_spelling(index: SkillIndex) -> None:
    mention = only(normalise([phrase("Pyhton")], index))
    assert (mention.skill_id, mention.matched_by) == ("python", "spelling")


def test_the_phrase_values_are_kept(index: SkillIndex) -> None:
    mention = only(
        normalise([phrase("Docker", confidence=0.62, must_have=False, ocr_confidence=0.55)], index)
    )
    assert mention.confidence == 0.62
    assert mention.ocr_confidence == 0.55
    assert mention.must_have is False


def test_one_phrase_can_name_several_skills(index: SkillIndex) -> None:
    mentions = normalise([phrase("Python dan SQL", confidence=0.8)], index)
    assert [(m.skill_id, m.text, m.confidence) for m in mentions] == [
        ("python", "Python", 0.8),
        ("sql", "SQL", 0.8),
    ]


def test_filler_phrases_are_left_out(index: SkillIndex) -> None:
    assert normalise([phrase("dengan"), phrase("pengalaman 2 tahun")], index) == []


def test_repeats_of_a_skill_become_one_mention(index: SkillIndex) -> None:
    mention = only(
        normalise(
            [
                phrase("Postgres", confidence=0.7, must_have=False, ocr_confidence=0.6),
                phrase("PostgreSQL", confidence=0.9, must_have=True, ocr_confidence=0.95),
            ],
            index,
        )
    )
    assert mention.skill_id == "postgresql"
    assert mention.text == "PostgreSQL"
    assert mention.confidence == 0.9
    assert mention.ocr_confidence == 0.95
    assert mention.must_have is True


def test_a_lexical_match_wins_over_an_embedding_match(index: SkillIndex) -> None:
    mention = only(normalise([phrase("Amazon Cloud", 0.95), phrase("AWS", 0.6)], index))
    assert (mention.skill_id, mention.matched_by, mention.similarity) == ("aws", "synonym", None)
    assert mention.confidence == 0.95


def test_different_unknown_phrases_stay_apart(index: SkillIndex) -> None:
    mentions = normalise([phrase("Grafana"), phrase("grafana"), phrase("Trello")], index)
    assert [(m.skill_id, m.text) for m in mentions] == [
        (UNKNOWN, "Grafana"),
        (UNKNOWN, "Trello"),
    ]


def test_skill_texts_are_embedded_once_and_phrases_in_one_batch(
    lexicon: Lexicon, embedder: FakeEmbedder
) -> None:
    index = SkillIndex(lexicon, embedder, SETTINGS)
    assert len(embedder.calls) == 1
    phrases = ["Amazon Cloud", "Python", "Trello", "kerja sama tim", "Amazon Cloud"]
    normalise([phrase(text) for text in phrases], index)
    assert embedder.calls[1:] == [["Amazon Cloud", "kerja sama tim"]]
    normalise([phrase("Python")], index)
    assert len(embedder.calls) == 2


def test_the_calibration_picks_the_middle_of_the_safe_range(index: SkillIndex) -> None:
    cases = [
        Case("Amazon Cloud", "aws"),
        Case("keamanan sistem informasi", "cybersecurity"),
        Case("Phoenix Framework", UNKNOWN),
        Case("Svelte", UNKNOWN),
        Case("Postgres", "postgresql"),
        Case("Apps", UNKNOWN),
    ]
    usable = embedding_cases(index, cases)
    assert Case("Postgres", "postgresql") not in usable
    assert Case("Apps", UNKNOWN) not in usable
    scores = sweep(index, usable, thresholds())
    best = best_threshold(scores)
    assert Case("Svelte", UNKNOWN) not in usable
    assert (best.correct, best.total) == (3, 3)
    assert best.wrong == 0
    assert best.threshold == 0.87
    assert any(score.wrong for score in scores)
    assert thresholds()[0] == 0.7 and thresholds()[-1] == 0.99
