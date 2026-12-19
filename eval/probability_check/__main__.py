from api_path import RESULTS_DIR
from probability_check.check import compare, draw, load_cases, target_met


def main() -> None:
    data = load_cases()
    results = compare(data["cases"])
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(RESULTS_DIR / "probability-check.csv", index=False, lineterminator="\n")
    draw(results, RESULTS_DIR / "probability-check.png")
    columns = ["case", "ours", "hand", "pgmpy", "difference_hand", "difference_pgmpy"]
    print(results[columns].to_string(index=False))
    print("target met" if target_met(results, data["tolerance"]) else "target not met")


if __name__ == "__main__":
    main()
