import re

from app.perception.experience import heading_text

SKILLS_HEADING = re.compile(
    r"(?:keahlian|kemampuan|keterampilan|kompetensi|(?:technical |hard |soft |key )?skills?"
    r"|(?:keahlian|kemampuan) teknis|tech stack)",
    re.I,
)


def skills_section_ranges(text: str) -> list[tuple[int, int]]:
    ranges: list[tuple[int, int]] = []
    start: int | None = None
    position = 0
    for line in text.splitlines(keepends=True):
        heading = heading_text(line) or (
            line.strip().rstrip(":") if SKILLS_HEADING.fullmatch(line.strip().rstrip(":")) else None
        )
        if heading is not None:
            if start is not None:
                ranges.append((start, position))
            start = position + len(line) if SKILLS_HEADING.fullmatch(heading) else None
        position += len(line)
    if start is not None:
        ranges.append((start, position))
    return ranges


def inside(ranges: list[tuple[int, int]], position: int) -> bool:
    return any(start <= position < end for start, end in ranges)
