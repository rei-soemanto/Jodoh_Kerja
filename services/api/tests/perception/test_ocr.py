from collections.abc import Callable
from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from app.perception.ocr import arrange_lines, prepare_image, read_image
from app.perception.results import OcrPiece, UnreadableDocument


def piece(text: str, confidence: float, left: float, top: float) -> OcrPiece:
    return OcrPiece(text=text, confidence=confidence, left=left, top=top, bottom=top + 10)


def test_image_is_enlarged_and_gray() -> None:
    buffer = BytesIO()
    Image.new("RGB", (40, 20), (200, 30, 30)).save(buffer, format="PNG")
    image = prepare_image(buffer.getvalue(), factor=2)
    assert image.mode == "L"
    assert image.size == (80, 40)


def test_pieces_are_put_in_reading_order() -> None:
    text = arrange_lines(
        [
            piece("SQL", 0.9, left=120, top=41),
            piece("Syarat", 0.99, left=10, top=0),
            piece("Menguasai", 0.95, left=10, top=40),
            piece("Docker", 0.4, left=10, top=80),
        ]
    )
    assert text.text == "Syarat\nMenguasai SQL\nDocker"


def test_confidence_of_a_range_is_its_weakest_piece() -> None:
    text = arrange_lines(
        [piece("Menguasai", 0.95, left=0, top=0), piece("Docker", 0.4, left=100, top=0)]
    )
    docker = text.text.index("Docker")
    assert text.confidence_between(docker, docker + 6) == 0.4
    assert text.confidence_between(0, 9) == 0.95
    assert text.confidence_between(0, len(text.text)) == 0.4
    assert text.confidence_between(100, 120) == 1.0


def test_reader_gets_the_prepared_image(make_png: Callable[..., bytes]) -> None:
    seen: list[tuple[int, ...]] = []

    def reader(image: np.ndarray) -> list[OcrPiece]:
        seen.append(image.shape)
        return [piece("Python", 0.9, 0, 0), piece("  ", 0.1, 50, 0)]

    text = read_image(make_png(40, 20), reader, factor=3)
    assert seen == [(60, 120)]
    assert text.text == "Python"


def test_a_damaged_image_is_reported(make_png: Callable[..., bytes]) -> None:
    whole = make_png(40, 20)
    for data in (whole[: len(whole) // 2], b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff nothing"):
        with pytest.raises(UnreadableDocument):
            prepare_image(data, factor=1)
