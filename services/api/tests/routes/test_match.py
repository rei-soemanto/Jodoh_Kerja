import asyncio
import logging
import threading
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field, replace

import pytest
from fastapi.testclient import TestClient

from app.knowledge.graph import load_graph
from app.main import app, sweep_expired
from app.normalise.normalise import UNKNOWN, SkillMention
from app.perception.cache import document_key
from app.perception.notices import report_warning
from app.perception.results import Extraction, Phrase, UnreadableDocument
from app.routes import match as match_routes
from app.routes.pipeline import Pipeline, Source
from app.sessions.progress import ProgressBoard, Step
from app.sessions.store import SessionStore
from tests.knowledge.cases import CASES, FIXTURES, Case, fixture_report

PDF = b"%PDF-1.7 invented cv"
PNG = b"\x89PNG\r\n\x1a\n invented flyer"
KEY = "0123456789abcdef" * 2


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
            named=phrase.text != "kebutuhan",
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
    board: ProgressBoard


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
    board = ProgressBoard()
    app.dependency_overrides[match_routes.get_store] = lambda: store
    app.dependency_overrides[match_routes.get_board] = lambda: board
    yield World(TestClient(app), store, clock, forgotten, cv_reader, posting_reader, board)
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
    assert report["probability"]["pass"] == pytest.approx(expected["probability"]["pass"], abs=1e-5)
    assert report["probability"]["skillsMet"] == pytest.approx(
        expected["probability"]["skillsMet"], abs=1e-5
    )
    assert report["probability"]["expMatch"] == expected["probability"]["expMatch"]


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
    met = report["probability"]["skillsMet"]
    assert corrected["probability"]["skillsMet"] == met
    assert corrected["probability"]["pass"] == pytest.approx(
        met["all"] * 0.55 + met["most"] * 0.35 + met["some"] * 0.15 + met["few"] * 0.04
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
    phrases = [*as_phrases(case.posting, "posting"), Phrase("Grafana", "skill", 0.9, "posting")]
    world.posting_reader.add("with grafana", Extraction(phrases, None, []))
    report = world.client.post(
        "/match",
        data={"cvText": text_of("cvs", "junior-data-analyst"), "postingText": "with grafana"},
    ).json()
    assert report["skills"][-1]["status"] == "unknown"
    assert "unknown_requirement" in [warning["code"] for warning in report["warnings"]]


def test_a_skill_outside_the_graph_is_matched_by_its_name_in_the_cv(world: World) -> None:
    case = CASES["backend-developer"]
    listed = replace(cv_extraction(case), names=(Phrase("Grafana", "listed", 0.98, "cv"),))
    asked = [*as_phrases(case.posting, "posting"), Phrase("grafana", "tool", 0.98, "posting")]
    world.cv_reader.add("cv with grafana", listed)
    world.posting_reader.add("wants grafana", Extraction(asked, None, []))
    report = world.client.post(
        "/match", data={"cvText": "cv with grafana", "postingText": "wants grafana"}
    ).json()
    grafana = next(skill for skill in report["skills"] if skill["name"] == "grafana")
    assert grafana["status"] == "matched"
    assert [entry["rule"] for entry in grafana["trace"]] == ["R9"]
    assert report["verdict"] == "qualified"
    assert "R9" in report["rulesUsed"]
    assert report["warnings"] == []


def test_text_that_names_no_tool_is_reported_but_not_counted(world: World) -> None:
    case = CASES["backend-developer"]
    plain = post_case(world.client, "backend-developer")
    phrases = [*as_phrases(case.posting, "posting"), Phrase("kebutuhan", "skill", 0.9, "posting")]
    world.posting_reader.add("with noise", Extraction(phrases, 1, []))
    noisy = world.client.post(
        "/match",
        data={"cvText": text_of("cvs", "backend-developer"), "postingText": "with noise"},
    ).json()
    assert noisy["otherPhrases"] == ["kebutuhan"]
    for key in ("verdict", "skills", "probability"):
        assert noisy[key] == plain[key]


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


def test_every_step_is_reported_in_order(world: World) -> None:
    steps: list[Step] = []
    pipeline = app.dependency_overrides[match_routes.get_pipeline]()
    name = "junior-data-analyst"
    pipeline.run("id", text_of("cvs", name), text_of("postings", name), steps.append)
    assert steps == ["reading_cv", "reading_posting", "matching", "chance", "suggestions"]


def test_the_progress_is_readable_while_a_match_runs(world: World) -> None:
    reached = threading.Event()
    release = threading.Event()
    extraction = posting_extraction(CASES["junior-data-analyst"])

    def slow_reader(_: Source) -> Extraction:
        reached.set()
        assert release.wait(10)
        return extraction

    pipeline = app.dependency_overrides[match_routes.get_pipeline]()
    slow = Pipeline(pipeline.read_cv, slow_reader, pipeline.normalise, pipeline.graph)
    app.dependency_overrides[match_routes.get_pipeline] = lambda: slow
    cv = text_of("cvs", "junior-data-analyst")
    codes: list[int] = []

    def send(client: TestClient) -> None:
        data = {"cvText": cv, "postingText": "slow", "progressKey": KEY}
        codes.append(client.post("/match", data=data).status_code)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("app.main.warm_up", lambda: None)
        with TestClient(app) as client:
            sender = threading.Thread(target=send, args=(client,))
            sender.start()
            assert reached.wait(10)
            during = client.get(f"/match/progress/{KEY}").json()
            release.set()
            sender.join(10)
            after = client.get(f"/match/progress/{KEY}").json()
    assert codes == [200]
    assert during == {"step": "reading_posting"}
    assert after == {"step": None}
    assert len(world.board) == 0


def test_a_short_progress_key_is_refused(world: World) -> None:
    response = world.client.post(
        "/match", data={"cvText": "x", "postingText": "x", "progressKey": "1"}
    )
    assert response.status_code == 422


def test_an_image_that_cannot_be_opened_is_refused(world: World) -> None:
    def broken_reader(_: Source) -> Extraction:
        raise UnreadableDocument

    pipeline = app.dependency_overrides[match_routes.get_pipeline]()
    broken = Pipeline(pipeline.read_cv, broken_reader, pipeline.normalise, pipeline.graph)
    app.dependency_overrides[match_routes.get_pipeline] = lambda: broken
    response = world.client.post(
        "/match",
        data={"cvText": text_of("cvs", "junior-data-analyst"), "progressKey": KEY},
        files={"postingImage": ("flyer.png", PNG, "image/png")},
    )
    assert response.status_code == 415
    assert len(world.store) == 0
    assert len(world.board) == 0


def test_expired_sessions_are_removed_without_a_new_request(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    post_case(world.client, "junior-data-analyst")
    world.clock.now = 61
    waits: list[float] = []

    async def one_sweep(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) > 1:
            raise asyncio.CancelledError

    monkeypatch.setattr("app.main.asyncio.sleep", one_sweep)
    monkeypatch.setattr("app.main.shared_store", lambda: world.store)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(sweep_expired())
    assert waits[0] > 0
    assert len(world.forgotten) == 2
