import logging
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient

from app.knowledge.graph import load_graph
from app.main import app
from app.normalise.normalise import UNKNOWN, SkillMention
from app.perception.cache import document_key
from app.perception.notices import report_warning
from app.perception.results import Extraction, Phrase
from app.routes import match as match_routes
from app.routes.pipeline import Pipeline, Source
from app.sessions.store import SessionStore
from tests.knowledge.cases import CASES, FIXTURES, Case, fixture_report

PDF = b"%PDF-1.7 invented cv"
PNG = b"\x89PNG\r\n\x1a\n invented flyer"


def text_of(kind: str, name: str) -> str:
    return (FIXTURES / kind / f"{name}.txt").read_text(encoding="utf-8")


def as_phrases(mentions: Sequence[SkillMention], source: str) -> list[Phrase]:
    return [
        Phrase(
            text=mention.text,
            label="skill",
            confidence=mention.confidence,
            source=source,
            ocr_confidence=mention.ocr_confidence,
            must_have=mention.must_have,
        )
        for mention in mentions
    ]


def fake_normalise(phrases: Sequence[Phrase]) -> list[SkillMention]:
    graph = load_graph()
    return [
        SkillMention(
            skill_id=phrase.text if phrase.text in graph else UNKNOWN,
            text=phrase.text,
            confidence=phrase.confidence,
            ocr_confidence=phrase.ocr_confidence,
            must_have=phrase.must_have,
            matched_by=None,
            similarity=None,
        )
        for phrase in phrases
    ]


@dataclass
class FakeReader:
    kind: str
    documents: dict[Source, Extraction] = field(default_factory=dict)
    seen: list[Source] = field(default_factory=list)

    def add(self, source: Source, extraction: Extraction) -> None:
        self.documents[source] = extraction

    def __call__(self, source: Source) -> Extraction:
        self.seen.append(source)
        return self.documents[source]


def cv_extraction(case: Case) -> Extraction:
    return Extraction(as_phrases(case.cv, "cv"), case.experience.found_years, [])


def posting_extraction(case: Case) -> Extraction:
    required = case.experience.required_years or None
    return Extraction(as_phrases(case.posting, "posting"), required, [])


@dataclass
class Clock:
    now: float = 0.0

    def __call__(self) -> float:
        return self.now


@dataclass
class World:
    client: TestClient
    store: SessionStore
    clock: Clock
    forgotten: list[str]
    cv_reader: FakeReader
    posting_reader: FakeReader


@pytest.fixture
def world() -> Iterator[World]:
    cv_reader = FakeReader("cv")
    posting_reader = FakeReader("posting")
    for name, case in CASES.items():
        cv_reader.add(text_of("cvs", name), cv_extraction(case))
        posting_reader.add(text_of("postings", name), posting_extraction(case))
    pipeline = Pipeline(
        read_cv=cv_reader,
        read_posting=posting_reader,
        normalise=fake_normalise,
        graph=load_graph,
    )
    clock = Clock()
    forgotten: list[str] = []
    store = SessionStore(lifetime_seconds=60, forget=forgotten.append, clock=clock)
    app.dependency_overrides[match_routes.get_pipeline] = lambda: pipeline
    app.dependency_overrides[match_routes.get_store] = lambda: store
    yield World(TestClient(app), store, clock, forgotten, cv_reader, posting_reader)
    app.dependency_overrides.clear()


def post_case(client: TestClient, name: str) -> dict:
    response = client.post(
        "/match",
        data={"cvText": text_of("cvs", name), "postingText": text_of("postings", name)},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("name", sorted(CASES))
def test_match_returns_the_fixture_report(world: World, name: str) -> None:
    report = post_case(world.client, name)
    expected = fixture_report(name)
    assert report.pop("sessionId")
    expected.pop("sessionId")
    for key in ("skills", "verdict", "rulesUsed", "experience", "learningSuggestions", "warnings"):
        assert report[key] == expected[key]
    for key, value in expected["probability"].items():
        assert report["probability"][key] == pytest.approx(value, abs=1e-5)


def test_a_session_is_kept_until_it_is_deleted(world: World) -> None:
    report = post_case(world.client, "junior-backend-docker")
    session_id = report["sessionId"]
    assert world.store.get(session_id) is not None
    response = world.client.delete(f"/match/{session_id}")
    assert response.status_code == 204
    assert world.store.get(session_id) is None
    cv = text_of("cvs", "junior-backend-docker")
    posting = text_of("postings", "junior-backend-docker")
    assert world.forgotten == [document_key("cv", cv), document_key("posting", posting)]
    assert world.client.delete(f"/match/{session_id}").status_code == 404


def test_a_session_ends_after_its_lifetime(world: World) -> None:
    session_id = post_case(world.client, "junior-data-analyst")["sessionId"]
    world.clock.now = 61
    response = world.client.post(f"/match/{session_id}/experience", json={"match": True})
    assert response.status_code == 404
    assert len(world.forgotten) == 2


def test_correcting_the_experience_recomputes_only_the_probability(world: World) -> None:
    report = post_case(world.client, "junior-backend-docker")
    response = world.client.post(f"/match/{report['sessionId']}/experience", json={"match": False})
    assert response.status_code == 200
    corrected = response.json()
    assert corrected["experience"] == {
        "match": False,
        "source": "user",
        "requiredYears": 1,
        "foundYears": 1,
    }
    assert corrected["probability"]["expMatch"] == 0
    must_have_all = report["probability"]["mustHaveAll"]
    assert corrected["probability"]["pass"] == pytest.approx(
        must_have_all * 0.35 + (1 - must_have_all) * 0.03
    )
    for key in ("verdict", "skills", "learningSuggestions"):
        assert corrected[key] == report[key]
    assert world.store.get(report["sessionId"]).report.experience.source == "user"


def test_an_unclear_experience_warns_until_the_user_sets_it(world: World) -> None:
    case = CASES["junior-backend-docker"]
    world.cv_reader.add("cv without dates", Extraction(as_phrases(case.cv, "cv"), None, []))
    world.posting_reader.add(
        "needs two years", Extraction(as_phrases(case.posting, "posting"), 2, [])
    )
    response = world.client.post(
        "/match", data={"cvText": "cv without dates", "postingText": "needs two years"}
    )
    report = response.json()
    assert report["experience"]["match"] is None
    assert report["probability"]["expMatch"] == 0.5
    assert [warning["code"] for warning in report["warnings"]] == ["experience_unclear"]
    corrected = world.client.post(
        f"/match/{report['sessionId']}/experience", json={"match": True}
    ).json()
    assert corrected["warnings"] == []
    assert corrected["probability"]["expMatch"] == 1


def test_an_unknown_requirement_adds_a_warning(world: World) -> None:
    case = CASES["junior-data-analyst"]
    phrases = [*as_phrases(case.posting, "posting"), Phrase("Kubernetes", "skill", 0.9, "posting")]
    world.posting_reader.add("with kubernetes", Extraction(phrases, None, []))
    report = world.client.post(
        "/match",
        data={"cvText": text_of("cvs", "junior-data-analyst"), "postingText": "with kubernetes"},
    ).json()
    assert report["skills"][-1]["status"] == "unknown"
    assert "unknown_requirement" in [warning["code"] for warning in report["warnings"]]


def test_reaching_the_node_limit_adds_a_warning(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.search.astar.node_limit", lambda: 0)
    report = post_case(world.client, "junior-data-analyst")
    assert report["learningSuggestions"]["algorithm"] == "greedy"
    assert report["warnings"] == [report_warning("path_not_optimal").model_dump(by_alias=True)]


def test_files_are_read_as_bytes(world: World) -> None:
    case = CASES["junior-data-analyst"]
    world.cv_reader.add(PDF, cv_extraction(case))
    world.posting_reader.add(PNG, posting_extraction(case))
    response = world.client.post(
        "/match",
        files={
            "cv": ("cv.pdf", PDF, "application/pdf"),
            "postingImage": ("flyer.png", PNG, "image/png"),
        },
    )
    assert response.status_code == 200, response.text
    assert world.cv_reader.seen == [PDF]
    assert world.posting_reader.seen == [PNG]


@pytest.mark.parametrize(
    ("data", "files"),
    [
        ({"postingText": "x"}, {}),
        ({"cvText": "x", "postingText": "x"}, {"cv": ("cv.pdf", PDF, "application/pdf")}),
        ({"cvText": "x"}, {}),
        ({"cvText": "   ", "postingText": "x"}, {}),
    ],
)
def test_exactly_one_cv_and_one_posting_are_needed(world: World, data: dict, files: dict) -> None:
    response = world.client.post("/match", data=data, files=files or None)
    assert response.status_code == 422
    assert len(world.store) == 0


def test_a_file_of_the_wrong_type_is_refused(world: World) -> None:
    response = world.client.post(
        "/match",
        data={"postingText": "x"},
        files={"cv": ("cv.pdf", b"not a pdf", "application/pdf")},
    )
    assert response.status_code == 415


def test_a_file_over_the_limit_is_refused(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(match_routes, "upload_limit", lambda: 8)
    response = world.client.post(
        "/match",
        data={"postingText": "x"},
        files={"cv": ("cv.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 413


def test_the_cv_text_never_reaches_the_logs(world: World, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    post_case(world.client, "junior-backend-docker")
    assert "SINTA CONTOH" not in caplog.text
    assert "Sidoarjo" not in caplog.text


def test_the_web_app_may_call_the_api(world: World) -> None:
    response = world.client.options(
        "/match",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_an_unknown_session_is_not_found(world: World) -> None:
    response = world.client.post("/match/nope/experience", json={"match": True})
    assert response.status_code == 404
