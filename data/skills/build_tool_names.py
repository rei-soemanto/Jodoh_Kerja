import csv
import gzip
import json
import re
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

ONET = "https://www.onetcenter.org/dl_files/database/db_30_1_text/"
ONET_FILES = {
    "technology.txt": "Technology%20Skills.txt",
    "tasks.txt": "Task%20Statements.txt",
    "occupations.txt": "Occupation%20Data.txt",
}
TAGS = (
    "https://api.stackexchange.com/2.3/tags?page={}&pagesize=100&order=desc&sort=popular&site={}{}"
)
RELATED_SITES = {
    "serverfault": 15,
    "security": 10,
    "networkengineering": 6,
    "devops": 5,
    "softwareengineering": 10,
    "sqa": 6,
    "datascience": 6,
    "pm": 3,
    "ux": 6,
    "dba": 8,
}
STACK_OVERFLOW_ROUNDS = 4
PAGES_PER_ROUND = 25
MIN_RELATED_COUNT = 10
MIN_LENGTH = 3
LONGEST_NAME = 5
IT_OCCUPATIONS = "15-"
VENDORS = (
    "Microsoft",
    "Atlassian",
    "Apache",
    "Oracle",
    "Google",
    "IBM",
    "Adobe",
    "Amazon",
    "Cisco",
    "Red Hat",
    "Fortinet",
)
EVERYDAY_NAMES = {
    "backend",
    "business analyst",
    "business process",
    "dev",
    "doc",
    "filtering",
    "fluent",
    "frontend",
    "mobile app",
    "mobile application",
    "mobile applications",
    "mobile development",
    "onboarding",
    "prod",
    "web",
}
OUTPUT = Path(__file__).with_name("tool-names.json")
SOURCE = (
    "O*NET 30.1 Database, Technology Skills, U.S. Department of Labor, Employment and Training"
    " Administration, CC BY 4.0, https://www.onetcenter.org/database.html, modified; tag names from"
    " Stack Overflow and related Stack Exchange sites, CC BY-SA,"
    " https://api.stackexchange.com/docs/tags, modified"
)


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read()
    return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body


def tag_page(site: str, page: int, limit: int | None = None) -> dict:
    data = json.loads(fetch(TAGS.format(page, site, f"&max={limit}" if limit else "")))
    time.sleep(data.get("backoff", 0) + 0.2)
    return data


def download_tags() -> dict[str, dict[str, int]]:
    found: dict[str, dict[str, int]] = {"stackoverflow": {}}
    limit = None
    for _ in range(STACK_OVERFLOW_ROUNDS):
        for page in range(1, PAGES_PER_ROUND + 1):
            items = tag_page("stackoverflow", page, limit)["items"]
            found["stackoverflow"].update({item["name"]: item["count"] for item in items})
        limit = min(found["stackoverflow"].values())
    for site, pages in RELATED_SITES.items():
        found[site] = {}
        for page in range(1, pages + 1):
            data = tag_page(site, page)
            found[site].update({item["name"]: item["count"] for item in data["items"]})
            if not data["has_more"]:
                break
    return found


def download(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, remote in ONET_FILES.items():
        if not (folder / name).is_file():
            (folder / name).write_bytes(fetch(ONET + remote))
    if not (folder / "tags.json").is_file():
        (folder / "tags.json").write_text(json.dumps(download_tags()), encoding="utf-8")


def table(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", errors="replace", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def name_key(text: str) -> str:
    lowered = text.casefold().strip()
    dot = "." if lowered.startswith(".") else ""
    return dot + re.sub(r"[^a-z0-9+#.]+", " ", lowered.removeprefix(".")).strip(" .")


def onet_names(rows: list[dict[str, str]]) -> set[str]:
    names: set[str] = set()
    for row in rows:
        if not row["O*NET-SOC Code"].startswith(IT_OCCUPATIONS):
            continue
        name = re.sub(r"\s*\(.*?\)|\s+(software|platform)$", "", row["Example"]).strip()
        names.add(name)
        names |= {name[len(vendor) + 1 :] for vendor in VENDORS if name.startswith(f"{vendor} ")}
    return {name_key(name) for name in names}


def tag_names(tags: dict[str, dict[str, int]]) -> set[str]:
    return {
        name_key(tag)
        for site, counted in tags.items()
        for tag, count in counted.items()
        if site == "stackoverflow" or count >= MIN_RELATED_COUNT
    }


class Prose:
    def __init__(self, text: str) -> None:
        self.words = Counter(re.findall(r"(?<![\w.])[a-z]+(?![\w+#])", text))
        parts = re.findall(r"[a-z]+|[^a-z\s]", text)
        self.phrases = {
            " ".join(parts[start : start + size])
            for size in range(2, LONGEST_NAME)
            for start in range(len(parts) - size + 1)
        }

    def uses(self, name: str) -> bool:
        forms = (name, f"{name}s", name.rstrip("s"))
        known = self.phrases if " " in name else self.words
        return any(form in known for form in forms)


def build(folder: Path) -> list[str]:
    prose = Prose(
        " ".join(
            [row["Task"] for row in table(folder / "tasks.txt")]
            + [row["Description"] for row in table(folder / "occupations.txt")]
        )
    )
    tags = json.loads((folder / "tags.json").read_text(encoding="utf-8"))
    left_out = {name_key(vendor) for vendor in VENDORS} | EVERYDAY_NAMES
    names = onet_names(table(folder / "technology.txt")) | tag_names(tags)
    return sorted(
        name
        for name in names
        if len(name) >= MIN_LENGTH
        and len(name.split()) <= LONGEST_NAME
        and not re.fullmatch(r"[\d. ]+", name)
        and name not in left_out
        and not prose.uses(name)
    )


def main() -> None:
    folder = Path(sys.argv[1])
    download(folder)
    names = build(folder)
    OUTPUT.write_text(
        json.dumps({"source": SOURCE, "names": names}, indent=0, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"{len(names)} names written to {OUTPUT}")


if __name__ == "__main__":
    main()
