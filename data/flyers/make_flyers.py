import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FLYER_DIR = Path(__file__).resolve().parent
POSTING_DIR = FLYER_DIR.parent / "postings"
INDEX_FILE = FLYER_DIR / "flyers.csv"
WIDTH = 1080
MARGIN = 64
HEADER_COLOUR = (24, 54, 92)
HEADER_TEXT = (255, 255, 255)
PAPER = (250, 248, 243)
INK = (28, 28, 28)
TITLE_SIZE = 44
COMPANY_SIZE = 30
BODY_SIZE = 26
LINE_GAP = 1.45


@dataclass(frozen=True)
class Flyer:
    posting: str
    image: str
    width: int
    height: int
    text_sha256: str


def wrap(text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    if not text:
        return [""]
    lines: list[str] = []
    current = ""
    for word in text.split(" "):
        candidate = f"{current} {word}" if current else word
        if font.getlength(candidate) <= width:
            current = candidate
            continue
        if current:
            lines.append(current)
        while font.getlength(word) > width:
            cut = len(word)
            while cut > 1 and font.getlength(word[:cut]) > width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        current = word
    lines.append(current)
    return lines


def missing_glyphs(text: str, font: ImageFont.FreeTypeFont) -> list[str]:
    placeholder = bytes(font.getmask(chr(0xE000)))
    return sorted(
        {char for char in text if not char.isspace() and bytes(font.getmask(char)) == placeholder}
    )


def line_height(font: ImageFont.FreeTypeFont) -> int:
    return round(font.size * LINE_GAP)


def render(text: str) -> Image.Image:
    title_font = ImageFont.load_default(TITLE_SIZE)
    company_font = ImageFont.load_default(COMPANY_SIZE)
    body_font = ImageFont.load_default(BODY_SIZE)
    for font in (title_font, company_font, body_font):
        missing = missing_glyphs(text, font)
        if missing:
            raise ValueError(f"the flyer font has no glyph for {missing}")
    title, company, *body = text.strip("\n").split("\n")
    while body and not body[0].strip():
        body.pop(0)
    usable = WIDTH - 2 * MARGIN
    title_lines = wrap(title, title_font, usable)
    company_lines = wrap(company, company_font, usable)
    body_lines = [part for line in body for part in wrap(line.strip(), body_font, usable)]
    header_height = (
        MARGIN
        + len(title_lines) * line_height(title_font)
        + len(company_lines) * line_height(company_font)
        + MARGIN // 2
    )
    height = header_height + MARGIN // 2 + len(body_lines) * line_height(body_font) + MARGIN
    image = Image.new("RGB", (WIDTH, height), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, header_height), fill=HEADER_COLOUR)
    y = MARGIN
    for line in title_lines:
        draw.text((MARGIN, y), line, font=title_font, fill=HEADER_TEXT)
        y += line_height(title_font)
    for line in company_lines:
        draw.text((MARGIN, y), line, font=company_font, fill=HEADER_TEXT)
        y += line_height(company_font)
    y = header_height + MARGIN // 2
    for line in body_lines:
        draw.text((MARGIN, y), line, font=body_font, fill=INK)
        y += line_height(body_font)
    return image


def make_flyers() -> list[Flyer]:
    flyers: list[Flyer] = []
    for path in sorted(POSTING_DIR.glob("id-*.json")):
        posting = json.loads(path.read_text(encoding="utf-8"))
        image = render(posting["text"])
        name = f"{posting['id']}.png"
        image.save(FLYER_DIR / name)
        digest = hashlib.sha256(posting["text"].encode("utf-8")).hexdigest()
        flyers.append(Flyer(posting["id"], name, image.width, image.height, digest))
    with INDEX_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["posting", "image", "width", "height", "textSha256"])
        for flyer in flyers:
            writer.writerow(
                [flyer.posting, flyer.image, flyer.width, flyer.height, flyer.text_sha256]
            )
    return flyers


if __name__ == "__main__":
    for flyer in make_flyers():
        print(f"{flyer.image} {flyer.width}x{flyer.height}")
