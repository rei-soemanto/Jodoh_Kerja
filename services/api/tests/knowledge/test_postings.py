import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest

DATA_DIR = Path(__file__).resolve().parents[4] / "data"
POSTING_DIR = DATA_DIR / "postings"
HOLDOUT_DIR = POSTING_DIR / "holdout"
FLYER_INDEX = DATA_DIR / "flyers" / "flyers.csv"
SKILLS_FILE = DATA_DIR / "skills" / "skills.json"
TOKEN = re.compile(r"[A-Za-z0-9]+(?:[.'][A-Za-z0-9]+)*[+#]*|[^\sA-Za-z0-9]")
POSTING_ID = re.compile(r"^(en|id)-(0[1-9]|1[0-5]|h0[1-6])$")
FIELDS = {"id", "lang", "source", "text", "tokens", "labels", "mustHave", "preferred", "unknown"}
LABELS = {"O", "B-SKILL", "I-SKILL"}
EMAIL = re.compile(r"\S+@\S+\.\w+")
PHONE = re.compile(r"(\+62|\b0)8\d[\d\s-]{7,}")
LINK = re.compile(r"https?://|www\.")
INVISIBLE = re.compile("[﻿​‌‍⁠­ ]")


def read_postings(folder: Path) -> list[dict[str, Any]]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))]


@pytest.fixture(scope="module")
def development() -> list[dict[str, Any]]:
    return read_postings(POSTING_DIR)


@pytest.fixture(scope="module")
def holdout() -> list[dict[str, Any]]:
    return read_postings(HOLDOUT_DIR)


@pytest.fixture(scope="module")
def postings(
    development: list[dict[str, Any]], holdout: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    return [*development, *holdout]


@pytest.fixture(scope="module")
def skill_ids() -> set[str]:
    return {skill["id"] for skill in json.loads(SKILLS_FILE.read_text(encoding="utf-8"))["skills"]}


def test_there_are_fifteen_postings_in_each_language(development: list[dict[str, Any]]) -> None:
    ids = sorted(posting["id"] for posting in development)
    expected = sorted(f"{lang}-{n:02d}" for lang in ("en", "id") for n in range(1, 16))
    assert ids == expected


def test_there_are_six_holdout_postings_in_each_language(holdout: list[dict[str, Any]]) -> None:
    ids = sorted(posting["id"] for posting in holdout)
    assert ids == sorted(f"{lang}-h{n:02d}" for lang in ("en", "id") for n in range(1, 7))


def test_every_posting_has_the_contract_fields(postings: list[dict[str, Any]]) -> None:
    for posting in postings:
        assert set(posting) == FIELDS, posting.get("id")
        assert POSTING_ID.fullmatch(posting["id"])
        assert posting["lang"] == posting["id"][:2]
        folder = HOLDOUT_DIR if posting["id"][3] == "h" else POSTING_DIR
        assert (folder / f"{posting['id']}.json").is_file()


def test_every_posting_keeps_a_distinct_public_source(postings: list[dict[str, Any]]) -> None:
    sources = [posting["source"] for posting in postings]
    assert all(source.startswith("https://www.kalibrr.id/c/") for source in sources)
    assert len(sources) == len(set(sources))


def test_the_tokens_come_from_the_text(postings: list[dict[str, Any]]) -> None:
    for posting in postings:
        assert posting["tokens"] == TOKEN.findall(posting["text"]), posting["id"]


def test_the_labels_are_valid_bio(postings: list[dict[str, Any]]) -> None:
    for posting in postings:
        labels = posting["labels"]
        assert len(labels) == len(posting["tokens"]), posting["id"]
        assert set(labels) <= LABELS, posting["id"]
        for before, label in zip(["O", *labels], labels, strict=False):
            assert not (label == "I-SKILL" and before == "O"), posting["id"]


def test_the_skill_lists_use_graph_ids(postings: list[dict[str, Any]], skill_ids: set[str]) -> None:
    for posting in postings:
        must_have, preferred = posting["mustHave"], posting["preferred"]
        assert must_have == sorted(set(must_have)), posting["id"]
        assert preferred == sorted(set(preferred)), posting["id"]
        assert set(must_have) <= skill_ids, (posting["id"], set(must_have) - skill_ids)
        assert set(preferred) <= skill_ids, (posting["id"], set(preferred) - skill_ids)
        assert not set(must_have) & set(preferred), posting["id"]


def test_every_listed_skill_has_a_labelled_span(postings: list[dict[str, Any]]) -> None:
    for posting in postings:
        spans = posting["labels"].count("B-SKILL")
        listed = len(posting["mustHave"]) + len(posting["preferred"]) + len(posting["unknown"])
        assert spans >= listed, posting["id"]
        assert (spans == 0) == (listed == 0), posting["id"]


def test_every_unknown_phrase_is_in_the_text(postings: list[dict[str, Any]]) -> None:
    for posting in postings:
        assert len(posting["unknown"]) == len(set(posting["unknown"])), posting["id"]
        for phrase in posting["unknown"]:
            assert phrase in posting["text"], (posting["id"], phrase)


def test_the_text_holds_no_contact_details(postings: list[dict[str, Any]]) -> None:
    for posting in postings:
        text = posting["text"]
        assert not EMAIL.search(text), posting["id"]
        assert not PHONE.search(text), posting["id"]
        assert not LINK.search(text), posting["id"]
        assert not INVISIBLE.search(text), posting["id"]


def test_the_flyer_index_matches_the_indonesian_postings(
    development: list[dict[str, Any]],
) -> None:
    with FLYER_INDEX.open(encoding="utf-8", newline="") as handle:
        rows = {row["posting"]: row for row in csv.DictReader(handle)}
    indonesian = {posting["id"]: posting for posting in development if posting["lang"] == "id"}
    assert set(rows) == set(indonesian)
    for posting_id, posting in indonesian.items():
        digest = hashlib.sha256(posting["text"].encode("utf-8")).hexdigest()
        assert rows[posting_id]["textSha256"] == digest, posting_id
        assert rows[posting_id]["image"] == f"{posting_id}.png"
