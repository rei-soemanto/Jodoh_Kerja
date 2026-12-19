from collections.abc import Callable
from dataclasses import dataclass
from io import BytesIO

import numpy as np
from PIL import Image, ImageOps

from app.perception.results import OcrPiece, UnreadableDocument

OcrReader = Callable[[np.ndarray], list[OcrPiece]]


@dataclass(frozen=True)
class PlacedPiece:
    start: int
    end: int
    confidence: float


@dataclass(frozen=True)
class OcrText:
    text: str
    pieces: list[PlacedPiece]

    def confidence_between(self, start: int, end: int) -> float:
        overlapping = [
            piece.confidence for piece in self.pieces if piece.start < end and start < piece.end
        ]
        return min(overlapping, default=1.0)


def prepare_image(data: bytes, factor: float) -> Image.Image:
    try:
        with Image.open(BytesIO(data)) as original:
            gray = ImageOps.exif_transpose(original).convert("L")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise UnreadableDocument from error
    width, height = gray.size
    size = (max(1, round(width * factor)), max(1, round(height * factor)))
    return gray.resize(size, Image.Resampling.LANCZOS)


def same_line(line: list[OcrPiece], piece: OcrPiece) -> bool:
    first = line[0]
    middle = (piece.top + piece.bottom) / 2
    return first.top <= middle <= first.bottom


def arrange_lines(pieces: list[OcrPiece]) -> OcrText:
    lines: list[list[OcrPiece]] = []
    for piece in sorted(pieces, key=lambda item: (item.top, item.left)):
        if lines and same_line(lines[-1], piece):
            lines[-1].append(piece)
        else:
            lines.append([piece])
    text_parts: list[str] = []
    placed: list[PlacedPiece] = []
    position = 0
    for number, line in enumerate(lines):
        if number:
            text_parts.append("\n")
            position += 1
        for index, piece in enumerate(sorted(line, key=lambda item: item.left)):
            if index:
                text_parts.append(" ")
                position += 1
            text_parts.append(piece.text)
            placed.append(PlacedPiece(position, position + len(piece.text), piece.confidence))
            position += len(piece.text)
    return OcrText(text="".join(text_parts), pieces=placed)


def read_image(data: bytes, reader: OcrReader, factor: float) -> OcrText:
    image = prepare_image(data, factor)
    pieces = [piece for piece in reader(np.asarray(image)) if piece.text.strip()]
    return arrange_lines(pieces)
