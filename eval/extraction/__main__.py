import json
import sys
from pathlib import Path

import pandas as pd

from api_path import RESULTS_DIR
from extraction.drawing import draw_extraction, draw_ocr
from extraction.nerskill import (
    NERSKILL_FILE,
    NERSKILL_PAGE,
    load_sentences,
    sample,
    sentence_scores,
)
from extraction.postings import (
    HOLDOUT_DIR,
    Posting,
    load_postings,
    missing_flyers,
    ocr_drop,
    posting_scores,
    read_flyers,
    read_postings,
)

SETTINGS_FILE = Path(__file__).with_name("settings.json")


def write(table: pd.DataFrame, name: str) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(RESULTS_DIR / name, index=False, lineterminator="\n")


def evaluation_one(postings: list[Posting], settings: dict[str, float]) -> None:
    rows = read_postings(postings)
    write(rows, "extraction-postings.csv")
    scores = posting_scores(rows)
    if NERSKILL_FILE.is_file():
        chosen = sample(load_sentences(), int(settings["nerskillSentences"]), int(settings["seed"]))
        print(f"NERSkill.Id: {len(chosen)} sentences")
        scores = pd.concat([scores, sentence_scores(chosen)], ignore_index=True)
    else:
        print(f"NERSkill.Id skipped: download it from {NERSKILL_PAGE} to {NERSKILL_FILE}")
    write(scores, "extraction.csv")
    draw_extraction(scores, RESULTS_DIR / "extraction.png")
    print(scores.to_string(index=False))
    for data, compared in dict.fromkeys(zip(scores["data"], scores["compared"], strict=True)):
        pair = scores[(scores["data"] == data) & (scores["compared"] == compared)]
        f1 = pair.set_index("method")["f1"]
        met = f1["jodoh-kerja"] > f1["baseline"]
        print(f"{data}, {compared}: {'target met' if met else 'target not met'}")


def evaluation_five(postings: list[Posting], settings: dict[str, float]) -> None:
    indonesian = [posting for posting in postings if posting.language == "id"]
    missing = missing_flyers(indonesian)
    if missing:
        print(f"Evaluation 5 skipped: no image for {' '.join(missing)}, see data/flyers/README.md")
        return
    rows = read_flyers(indonesian)
    write(rows, "ocr.csv")
    draw_ocr(rows, RESULTS_DIR / "ocr.png")
    drop = ocr_drop(rows)
    met = drop <= settings["ocrMaximumDrop"]
    print(f"F1 drop from OCR: {drop:.4f}, {'target met' if met else 'target not met'}")


def evaluate_holdout() -> None:
    rows = read_postings(load_postings(HOLDOUT_DIR))
    write(rows, "extraction-holdout-postings.csv")
    scores = posting_scores(rows)
    write(scores, "extraction-holdout.csv")
    print(scores.to_string(index=False))


def main(arguments: list[str]) -> None:
    if arguments == ["holdout"]:
        evaluate_holdout()
        return
    settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    postings = load_postings()
    evaluation_one(postings, settings)
    evaluation_five(postings, settings)


if __name__ == "__main__":
    main(sys.argv[1:])
