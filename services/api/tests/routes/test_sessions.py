from app.schemas import MatchReport
from app.sessions.store import SessionStore
from tests.knowledge.cases import fixture_report


def report() -> MatchReport:
    return MatchReport.model_validate(fixture_report("junior-data-analyst"))


def test_a_shared_document_is_forgotten_only_by_the_last_session() -> None:
    forgotten: list[str] = []
    store = SessionStore(lifetime_seconds=60, forget=forgotten.append)
    store.save("one", ("cv-a", "posting"), report())
    store.save("two", ("cv-b", "posting"), report())
    store.delete("one")
    assert forgotten == ["cv-a"]
    store.delete("two")
    assert forgotten == ["cv-a", "cv-b", "posting"]


def test_session_ids_are_long_and_never_repeat() -> None:
    store = SessionStore(lifetime_seconds=60, forget=lambda _: None)
    ids = {store.new_id() for _ in range(200)}
    assert len(ids) == 200
    assert min(len(session_id) for session_id in ids) >= 20


def test_updating_a_missing_session_does_nothing() -> None:
    store = SessionStore(lifetime_seconds=60, forget=lambda _: None)
    assert store.update("gone", report()) is None
    assert len(store) == 0
