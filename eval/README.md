# Evaluation scripts

A separate uv project. It installs the backend's libraries from `services/api` and imports the backend code, so every script measures the code that runs in the app. matplotlib, networkx, pandas and the other checking libraries are used only here, never in the app.

| Script | Measures | Writes to `docs/eval/` |
|---|---|---|
| `uv run python -m search_benchmark` | Evaluation 3: cost and nodes expanded of A*, UCS and BFS on 50 random learning problems | `search-benchmark.csv`, `search-benchmark.png` |

Evaluation 2, the rule tests and the 20 known verdicts, runs with the backend tests in `services/api/tests/knowledge/`.

```bash
cd eval
uv sync
uv run python -m search_benchmark
uv run ruff check && uv run ruff format --check && uv run pytest
```

## Search benchmark

`search_benchmark/settings.json` holds the seed, the number of problems and their size. Each problem gives a user some random skills (with everything they imply) and a job that asks for skills the user does not cover. Every algorithm runs on the same problem, with the same actions and the same goal test, and a node counts as expanded when its successors are generated.

Two checks stand apart from our search code: networkx runs Dijkstra on the full graph of reachable states for every problem, and on small problems a brute-force check tries every set of skills.
