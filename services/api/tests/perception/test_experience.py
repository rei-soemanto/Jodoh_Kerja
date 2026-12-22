from collections.abc import Callable
from datetime import date

import pytest

from app.perception.experience import (
    cv_years,
    experience_warnings,
    match_experience,
    posting_years,
    practice_heading,
)
from app.perception.results import Extraction


@pytest.mark.parametrize(
    ("name", "years"),
    [("backend-developer", 2.0), ("junior-backend-docker", 1.0), ("junior-data-analyst", None)],
)
def test_cv_years_from_the_experience_section(
    read_fixture: Callable[[str, str], str], name: str, years: float | None
) -> None:
    assert cv_years(read_fixture("cvs", name)) == years


@pytest.mark.parametrize(
    ("name", "years"),
    [("backend-developer", 1.0), ("junior-backend-docker", 1.0), ("junior-data-analyst", None)],
)
def test_posting_years(
    read_fixture: Callable[[str, str], str], name: str, years: float | None
) -> None:
    assert posting_years(read_fixture("postings", name)) == years


def test_open_ended_job_counts_until_today() -> None:
    text = "PENGALAMAN KERJA\nData Analyst, PT Contoh, Juli 2025 - sekarang\n"
    assert cv_years(text, today=date(2026, 6, 15)) == 1.0


def test_overlapping_jobs_are_counted_once() -> None:
    text = (
        "Experience\n"
        "Developer, Example Ltd, Jan 2022 - Dec 2023\n"
        "Freelance, 06/2023 - 06/2024\n"
        "Education\n"
        "University of Example, 2015 - 2019\n"
    )
    assert cv_years(text) == 2.5


def test_education_and_organisation_dates_are_ignored() -> None:
    text = (
        "PENDIDIKAN\nS1 Informatika, 2019 - 2023\n"
        "PENGALAMAN ORGANISASI\nKetua himpunan, 2020 - 2022\n"
    )
    assert cv_years(text) is None


def test_company_name_in_capitals_does_not_end_the_section() -> None:
    text = "PENGALAMAN\nPT CONTOH JAYA\nStaf IT, Maret 2024 - Februari 2025\n"
    assert cv_years(text) == 1.0


def test_stated_years_are_used_without_dates() -> None:
    assert cv_years("PROFIL\nBerpengalaman 3 tahun sebagai admin jaringan.\n") == 3.0


@pytest.mark.parametrize(
    ("text", "years"),
    [
        ("Pengalaman minimal 2 tahun", 2.0),
        ("1-2 years of experience in web development", 1.0),
        ("Experience: 3+ years", 3.0),
        ("Minimal dua tahun pengalaman di bidang yang sama", 2.0),
        ("Pengalaman minimal 6 bulan", 0.5),
        ("Pengalaman minimal 1,5 tahun", 1.5),
        ("Usia maksimal 30 tahun, pengalaman minimal 1 tahun", 1.0),
        ("Usia maksimal 30 tahun", None),
        ("Terbuka untuk lulusan baru", None),
    ],
)
def test_posting_year_phrases(text: str, years: float | None) -> None:
    assert posting_years(text) == years


def extraction(years: float | None) -> Extraction:
    return Extraction(phrases=[], experience_years=years, warnings=[])


def test_no_years_asked_is_a_match() -> None:
    experience = match_experience(extraction(None), extraction(None))
    assert experience.match is True
    assert experience.source == "extracted"
    assert experience.required_years == 0
    assert experience.found_years is None
    assert experience_warnings(experience) == []


def test_years_are_compared() -> None:
    assert match_experience(extraction(2), extraction(1)).match is True
    assert match_experience(extraction(0.5), extraction(1)).match is False


def test_unclear_cv_needs_the_user() -> None:
    experience = match_experience(extraction(None), extraction(1))
    assert experience.match is None
    assert experience.source == "unknown"
    assert experience.required_years == 1
    assert [warning.code for warning in experience_warnings(experience)] == ["experience_unclear"]


@pytest.mark.parametrize(
    ("text", "heading"),
    [
        ("PENDIDIKAN\nS1 Informatika\n\nPROYEK\n- Aplikasi kasir dengan Laravel\n", "PROYEK"),
        ("Work Experience\nJunior Developer, 2024 - 2025\n", "Work Experience"),
        ("MAGANG\nIT Support, CV Contoh, 2025\n", "MAGANG"),
        ("PENDIDIKAN\nS1 Informatika\n\nKEAHLIAN\nPython\n", None),
        ("PROYEK\n\nKEAHLIAN\nPython\n", None),
        ("PENGALAMAN ORGANISASI\nKetua himpunan, 2023\n", None),
    ],
)
def test_practice_is_a_job_internship_or_project_entry(text: str, heading: str | None) -> None:
    assert practice_heading(text) == heading
