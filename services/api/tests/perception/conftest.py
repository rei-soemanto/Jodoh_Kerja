import re
from collections.abc import Callable
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.perception.cache import PerceptionCache
from app.perception.models import Models
from app.perception.results import OcrPiece, TokenPrediction

FIXTURES = Path(__file__).resolve().parents[4] / "shared" / "fixtures"
TOKEN = re.compile(r"\w+|[^\w\s]")


class FakeTagger:
    def __init__(self, vocabulary: dict[str, tuple[str, float]]) -> None:
        self.vocabulary = vocabulary
        self.calls = 0

    def __call__(self, segments: list[str]) -> list[list[TokenPrediction]]:
        self.calls += 1
        return [self.tag(segment) for segment in segments]

    def tag(self, segment: str) -> list[TokenPrediction]:
        labels: dict[int, tuple[str, float]] = {}
        for phrase, (kind, score) in self.vocabulary.items():
            pattern = re.compile(rf"(?<!\w){re.escape(phrase)}(?!\w)", re.I)
            for match in pattern.finditer(segment):
                inside = list(TOKEN.finditer(match.group()))
                for index, token in enumerate(inside):
                    tag = "B" if index == 0 else "I"
                    label = f"{tag}-{kind}" if kind else tag
                    labels.setdefault(match.start() + token.start(), (label, score))
        return [
            TokenPrediction(
                label=labels.get(token.start(), ("O", 0.99))[0],
                score=labels.get(token.start(), ("O", 0.99))[1],
                start=token.start(),
                end=token.end(),
            )
            for token in TOKEN.finditer(segment)
        ]


class FakeOcr:
    def __init__(self, pieces: list[OcrPiece]) -> None:
        self.pieces = pieces
        self.shapes: list[tuple[int, ...]] = []

    def __call__(self, image: np.ndarray) -> list[OcrPiece]:
        self.shapes.append(image.shape)
        return self.pieces


CV_VOCABULARY = {
    "python": ("SKILL", 0.95),
    "microsoft excel": ("SKILL", 0.9),
    "excel": ("SKILL", 0.88),
    "sql": ("SKILL", 0.93),
    "docker": ("SKILL", 0.62),
    "django": ("SKILL", 0.94),
    "postgresql": ("SKILL", 0.92),
    "git": ("SKILL", 0.91),
    "junior developer": ("JOB_TITLE", 0.9),
    "sistem informasi": ("EDUCATION", 0.9),
}
SKILL_VOCABULARY = {
    "build and maintain apis": ("", 0.8),
    "membuat dashboard": ("", 0.75),
}
KNOWLEDGE_VOCABULARY = {
    "python": ("", 0.97),
    "sql": ("", 0.96),
    "pandas": ("", 0.95),
    "tableau": ("", 0.94),
    "docker": ("", 0.9),
    "git": ("", 0.92),
    "apis": ("", 0.7),
}


@pytest.fixture
def make_models() -> Callable[..., Models]:
    def build(ocr_pieces: list[OcrPiece] | None = None) -> Models:
        return Models(
            cv=FakeTagger(CV_VOCABULARY),
            skill=FakeTagger(SKILL_VOCABULARY),
            knowledge=FakeTagger(KNOWLEDGE_VOCABULARY),
            ocr=FakeOcr(ocr_pieces or []),
        )

    return build


@pytest.fixture
def cache() -> PerceptionCache:
    return PerceptionCache(lifetime_seconds=60, max_entries=8)


@pytest.fixture
def read_fixture() -> Callable[[str, str], str]:
    def read(folder: str, name: str) -> str:
        return (FIXTURES / folder / f"{name}.txt").read_text(encoding="utf-8")

    return read


def png_bytes(width: int = 40, height: int = 20) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (width, height), (255, 255, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


def pdf_bytes(lines: list[str]) -> bytes:
    commands = ["BT", "/F1 11 Tf", "14 TL", "72 760 Td"]
    for line in lines:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        commands.append(f"({escaped}) Tj T*")
    commands.append("ET")
    stream = "\n".join(commands).encode("latin-1") if lines else b""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(output)
    output += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        output += f"{offset:010d} 00000 n \n".encode()
    output += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n".encode()
    output += f"startxref\n{xref}\n%%EOF\n".encode()
    return bytes(output)


@pytest.fixture
def make_pdf() -> Callable[[list[str]], bytes]:
    return pdf_bytes


@pytest.fixture
def make_png() -> Callable[..., bytes]:
    return png_bytes
