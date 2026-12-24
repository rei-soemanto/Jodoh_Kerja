import json
import sys
from pathlib import Path

from api_path import RESULTS_DIR
from reachability.check import FOLDERS, check, load, summary, target_met

SETTINGS_FILE = Path(__file__).with_name("settings.json")


def main(chosen: list[str]) -> None:
    settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    for name in chosen or list(FOLDERS):
        rows = check(load(FOLDERS[name]))
        rows.to_csv(RESULTS_DIR / f"reachability-{name}.csv", index=False, lineterminator="\n")
        result = summary(rows)
        print(name)
        for key, value in result.items():
            print(f"  {key}: {value}")
        print("  target met" if target_met(result, settings) else "  target not met")


if __name__ == "__main__":
    main(sys.argv[1:])
