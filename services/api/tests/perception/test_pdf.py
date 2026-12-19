from collections.abc import Callable

from app.perception.pdf import read_pdf


def test_text_pdf_is_read(make_pdf: Callable[[list[str]], bytes]) -> None:
    result = read_pdf(make_pdf(["KEAHLIAN", "Python, SQL (dasar)"]))
    assert "KEAHLIAN" in result.text
    assert "Python, SQL (dasar)" in result.text
    assert result.warnings == []


def test_pdf_without_text_is_treated_as_scanned(make_pdf: Callable[[list[str]], bytes]) -> None:
    result = read_pdf(make_pdf([]))
    assert result.text == ""
    assert [warning.code for warning in result.warnings] == ["scanned_pdf"]


def test_broken_file_is_treated_as_scanned() -> None:
    result = read_pdf(b"this is not a pdf")
    assert result.text == ""
    assert [warning.code for warning in result.warnings] == ["scanned_pdf"]


def test_a_truncated_pdf_is_treated_as_scanned(make_pdf: Callable[[list[str]], bytes]) -> None:
    whole = make_pdf(["Python"])
    for size in (8, len(whole) // 3, len(whole) // 2):
        assert read_pdf(whole[:size]).text == ""
