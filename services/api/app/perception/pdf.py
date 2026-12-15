from dataclasses import dataclass
from io import BytesIO

import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException

from app.perception.notices import report_warning
from app.schemas import ReportWarning


@dataclass(frozen=True)
class PdfText:
    text: str
    warnings: list[ReportWarning]


def read_pdf(data: bytes) -> PdfText:
    try:
        with pdfplumber.open(BytesIO(data)) as document:
            pages = [page.extract_text() or "" for page in document.pages]
    except PdfminerException:
        pages = []
    text = "\n".join(page for page in pages if page.strip())
    if not text.strip():
        return PdfText(text="", warnings=[report_warning("scanned_pdf")])
    return PdfText(text=text, warnings=[])
