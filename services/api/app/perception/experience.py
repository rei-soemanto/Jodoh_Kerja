import re
from datetime import date

from app.perception.notices import report_warning
from app.perception.results import Extraction
from app.schemas import Experience, ReportWarning

MONTHS = {
    "januari": 1,
    "january": 1,
    "jan": 1,
    "februari": 2,
    "february": 2,
    "feb": 2,
    "maret": 3,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "mei": 5,
    "may": 5,
    "juni": 6,
    "june": 6,
    "jun": 6,
    "juli": 7,
    "july": 7,
    "jul": 7,
    "agustus": 8,
    "august": 8,
    "agu": 8,
    "agt": 8,
    "aug": 8,
    "september": 9,
    "sept": 9,
    "sep": 9,
    "oktober": 10,
    "october": 10,
    "okt": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "desember": 12,
    "december": 12,
    "des": 12,
    "dec": 12,
}
NUMBER_WORDS = {
    "satu": 1,
    "dua": 2,
    "tiga": 3,
    "empat": 4,
    "lima": 5,
    "enam": 6,
    "tujuh": 7,
    "delapan": 8,
    "sembilan": 9,
    "sepuluh": 10,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

MONTH_NAME = "|".join(sorted(MONTHS, key=len, reverse=True))
YEAR = r"(?:19|20)\d{2}"
POINT = rf"(?:\b(?:{MONTH_NAME})\.?\s+{YEAR}|\b\d{{1,2}}/{YEAR}|\b{YEAR})"
NOW = r"(?:sekarang|saat ini|kini|present|now|current|today)"
SEPARATOR = r"(?:-|–|—|s\.?/?d\.?|sampai|hingga|to|until)"
DATE_RANGE = re.compile(rf"(?P<start>{POINT})\s*{SEPARATOR}\s*(?P<end>{POINT}|{NOW})", re.I)
POINT_PARTS = re.compile(
    rf"(?:(?P<name>{MONTH_NAME})\.?\s+|(?P<number>\d{{1,2}})/)?(?P<year>{YEAR})", re.I
)

NUMBER = r"\d+(?:[.,]\d+)?|" + "|".join(NUMBER_WORDS)
DURATION = re.compile(
    rf"\b(?P<low>{NUMBER})\s*(?:(?:-|–|sampai|hingga|to)\s*(?:{NUMBER}))?\s*\+?\s*"
    r"(?P<unit>tahun|thn|years?|yrs?|bulan|months?)\b",
    re.I,
)
EXPERIENCE_WORD = re.compile(r"pengalaman|berpengalaman|experience|experienced", re.I)
AGE_WORD = re.compile(r"\b(?:usia|umur|age|aged)\b", re.I)
BULLET = re.compile(r"^\s*(?:[-•*·▪●–]|\d+[.)])\s*")
EXPERIENCE_HEADING = re.compile(
    r"(?:pengalaman(?: kerja| profesional| magang)?|riwayat (?:pekerjaan|kerja)|magang"
    r"|(?:work |professional |internship )?experience|employment(?: history)?|internships?)",
    re.I,
)
PROJECT_HEADING = re.compile(
    r"(?:proyek|projects?|portofolio|portfolio|pengalaman proyek|project experience"
    r"|(?:personal |academic )?projects)",
    re.I,
)
SECTION_HEADING = re.compile(
    r"(?:pendidikan|education|keahlian|skills?|proyek|projects?|profil|profile|ringkasan|summary"
    r"|sertifikat|sertifikasi|certifications?|organisasi|organi[sz]ations?|bahasa|languages?"
    r"|prestasi|awards?|kontak|contact|referensi|references?|hobi|hobbies|minat|interests"
    r"|publikasi|publications?|pelatihan|training|kursus|courses?|kegiatan|activities"
    r"|pengalaman (?:organisasi|relawan)|(?:organi[sz]ational|volunteer) experience)",
    re.I,
)
CLAUSE = re.compile(r"[;()]|,(?=\s)")


def as_number(word: str) -> float:
    lowered = word.casefold()
    if lowered in NUMBER_WORDS:
        return float(NUMBER_WORDS[lowered])
    return float(lowered.replace(",", "."))


def month_index(point: str, today: date, is_end: bool) -> int:
    if re.fullmatch(NOW, point.strip(), re.I):
        return today.year * 12 + today.month - 1
    parts = POINT_PARTS.search(point)
    if parts is None:
        raise ValueError(point)
    year = int(parts["year"])
    if parts["name"]:
        month = MONTHS[parts["name"].casefold()]
    elif parts["number"]:
        month = min(max(int(parts["number"]), 1), 12)
    else:
        month = 12 if is_end else 1
    return year * 12 + month - 1


def heading_text(line: str) -> str | None:
    stripped = line.strip()
    if not stripped or BULLET.match(stripped) or any(char.isdigit() for char in stripped):
        return None
    words = stripped.rstrip(":").split()
    if len(words) > 4:
        return None
    candidate = " ".join(words)
    if any(
        pattern.fullmatch(candidate)
        for pattern in (EXPERIENCE_HEADING, PROJECT_HEADING, SECTION_HEADING)
    ):
        return candidate
    return None


def is_practice(heading: str) -> bool:
    return bool(EXPERIENCE_HEADING.fullmatch(heading) or PROJECT_HEADING.fullmatch(heading))


def practice_heading(text: str) -> str | None:
    current: str | None = None
    for line in text.splitlines():
        heading = heading_text(line)
        if heading is not None:
            current = heading if is_practice(heading) else None
            continue
        if current is not None and line.strip():
            return current
    return None


def experience_sections(text: str) -> list[str]:
    sections: list[list[str]] = []
    inside = False
    for line in text.splitlines():
        heading = heading_text(line)
        if heading is not None:
            inside = bool(EXPERIENCE_HEADING.fullmatch(heading))
            if inside:
                sections.append([])
            continue
        if inside:
            sections[-1].append(line)
    return ["\n".join(lines) for lines in sections]


def covered_months(intervals: list[tuple[int, int]]) -> int:
    total = 0
    current: tuple[int, int] | None = None
    for start, end in sorted(intervals):
        if current is None or start > current[1] + 1:
            if current is not None:
                total += current[1] - current[0] + 1
            current = (start, end)
        else:
            current = (current[0], max(current[1], end))
    if current is not None:
        total += current[1] - current[0] + 1
    return total


def stated_years(text: str) -> float | None:
    for line in text.splitlines():
        if not EXPERIENCE_WORD.search(line):
            continue
        for clause in CLAUSE.split(line):
            match = DURATION.search(clause)
            if match is None or AGE_WORD.search(clause):
                continue
            value = as_number(match["low"])
            if match["unit"].casefold().startswith(("bulan", "month")):
                value /= 12
            return round(value, 2)
    return None


def cv_years(text: str, today: date | None = None) -> float | None:
    today = today or date.today()
    intervals: list[tuple[int, int]] = []
    for section in experience_sections(text):
        for match in DATE_RANGE.finditer(section):
            start = month_index(match["start"], today, is_end=False)
            end = month_index(match["end"], today, is_end=True)
            if end >= start:
                intervals.append((start, end))
    if intervals:
        return round(covered_months(intervals) / 12, 2)
    return stated_years(text)


def posting_years(text: str) -> float | None:
    return stated_years(text)


def match_experience(cv: Extraction, posting: Extraction) -> Experience:
    required = posting.experience_years or 0
    found = cv.experience_years
    if required == 0:
        return Experience(match=True, source="extracted", required_years=0, found_years=found)
    if found is None:
        return Experience(match=None, source="unknown", required_years=required, found_years=None)
    return Experience(
        match=found >= required, source="extracted", required_years=required, found_years=found
    )


def experience_warnings(experience: Experience) -> list[ReportWarning]:
    if experience.source == "unknown":
        return [report_warning("experience_unclear")]
    return []
