from api_path import RESULTS_DIR
from app.knowledge.graph import load_graph
from search_benchmark.benchmark import draw, measure, summary, target_met
from search_benchmark.problems import load_settings, random_problems


def main() -> None:
    settings = load_settings()
    problems = random_problems(load_graph(), settings)
    results = measure(
        problems, settings.brute_force_maximum_skills, settings.networkx_maximum_skills
    )
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(RESULTS_DIR / "search-benchmark.csv", index=False, lineterminator="\n")
    draw(results, RESULTS_DIR / "search-benchmark.png")
    totals = summary(results)
    for name, value in totals.items():
        print(f"{name}: {value:g}")
    print("target met" if target_met(totals) else "target not met")


if __name__ == "__main__":
    main()
