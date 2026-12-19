import json
from functools import cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.perception.results import UnreadableDocument
from app.routes.pipeline import Pipeline, Source, default_pipeline, with_experience
from app.schemas import Contract, MatchReport
from app.sessions.progress import ProgressBoard, Step, shared_board
from app.sessions.store import SessionStore, shared_store

CONFIG_FILE = Path(__file__).resolve().parents[4] / "shared" / "config.json"
PDF_SIGNATURE = b"%PDF"
IMAGE_SIGNATURES = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")
PROGRESS_KEY = r"^[0-9a-f]{32}$"

router = APIRouter()


class ExperienceCorrection(Contract):
    match: bool


class MatchProgress(Contract):
    step: Step | None


@cache
def upload_limit() -> int:
    data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    return int(data["maxUploadMegabytes"] * 1024 * 1024)


def get_pipeline() -> Pipeline:
    return default_pipeline()


def get_store() -> SessionStore:
    return shared_store()


def get_board() -> ProgressBoard:
    return shared_board()


async def read_upload(upload: UploadFile, signatures: tuple[bytes, ...], kind: str) -> bytes:
    data = await upload.read(upload_limit() + 1)
    if len(data) > upload_limit():
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, f"The {kind} file is too large.")
    if not data.startswith(signatures):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"The {kind} file is not a supported type."
        )
    return data


def one_of(file: UploadFile | None, text: str | None, what: str) -> None:
    given = (file is not None) + (text is not None and text.strip() != "")
    if given != 1:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Send exactly one {what}, as a file or as text."
        )


@router.post("/match")
async def create_match(
    pipeline: Annotated[Pipeline, Depends(get_pipeline)],
    store: Annotated[SessionStore, Depends(get_store)],
    board: Annotated[ProgressBoard, Depends(get_board)],
    cv: Annotated[UploadFile | None, File()] = None,
    cv_text: Annotated[str | None, Form(alias="cvText")] = None,
    posting_text: Annotated[str | None, Form(alias="postingText")] = None,
    posting_image: Annotated[UploadFile | None, File(alias="postingImage")] = None,
    progress_key: Annotated[str | None, Form(alias="progressKey", pattern=PROGRESS_KEY)] = None,
) -> MatchReport:
    one_of(cv, cv_text, "CV")
    one_of(posting_image, posting_text, "job posting")
    cv_source: Source = (
        await read_upload(cv, (PDF_SIGNATURE,), "CV") if cv is not None else str(cv_text)
    )
    posting_source: Source = (
        await read_upload(posting_image, IMAGE_SIGNATURES, "job posting")
        if posting_image is not None
        else str(posting_text)
    )
    session_id = store.new_id()

    def report_step(step: Step) -> None:
        if progress_key is not None:
            board.move(progress_key, step)

    try:
        result = await run_in_threadpool(
            pipeline.run, session_id, cv_source, posting_source, report_step
        )
    except UnreadableDocument as error:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "The job posting image cannot be opened."
        ) from error
    finally:
        if progress_key is not None:
            board.finish(progress_key)
    store.save(session_id, result.documents, result.report)
    return result.report


@router.get("/match/progress/{progress_key}")
async def match_progress(
    progress_key: str, board: Annotated[ProgressBoard, Depends(get_board)]
) -> MatchProgress:
    return MatchProgress(step=board.step(progress_key))


@router.post("/match/{session_id}/experience")
def correct_experience(
    session_id: str,
    correction: ExperienceCorrection,
    store: Annotated[SessionStore, Depends(get_store)],
) -> MatchReport:
    session = store.get(session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This session has ended.")
    report = with_experience(session.report, correction.match)
    store.update(session_id, report)
    return report


@router.delete("/match/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def end_session(session_id: str, store: Annotated[SessionStore, Depends(get_store)]) -> Response:
    if not store.delete(session_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This session has ended.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
