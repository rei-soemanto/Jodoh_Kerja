# Evaluation scripts

A separate uv project. It installs the backend's libraries from `services/api` and imports the backend code, so every script measures the code that runs in the app. matplotlib, networkx, pandas and the other checking libraries are used only here, never in the app.

| Script | Measures | Writes to `docs/eval/` |
|---|---|---|
| `uv run python -m extraction` | Evaluation 1: skill extraction against a keyword baseline on the 30 labelled postings and NERSkill.Id. Evaluation 5: the 15 Indonesian postings as text and as images | `extraction.csv`, `extraction-postings.csv`, `extraction.png`, `ocr.csv`, `ocr.png` |
| `uv run python -m extraction holdout` | The posting part of Evaluation 1 on the 12 holdout postings | `extraction-holdout.csv`, `extraction-holdout-postings.csv` |
| `uv run python -m reachability` | Whether a perfect CV can reach "Qualified", how much ordinary text is taken for a requirement, and how the chance spreads. Add `development` or `holdout` for one set of postings | `reachability-development.csv`, `reachability-holdout.csv` |
| `uv run python -m search_benchmark` | Evaluation 3: cost and nodes expanded of A*, UCS and BFS on 50 random learning problems | `search-benchmark.csv`, `search-benchmark.png` |
| `uv run python -m probability_check` | Evaluation 4: P(PassScreening) from our code, by hand and from pgmpy on 10 cases | `probability-check.csv`, `probability-check.png` |

Evaluation 2, the rule tests and the 20 known verdicts, runs with the backend tests in `services/api/tests/knowledge/`.

```bash
cd eval
uv sync
uv run python -m extraction
uv run python -m reachability development
uv run python -m search_benchmark
uv run python -m probability_check
uv run ruff check && uv run ruff format --check && uv run pytest
```

Every script prints whether its target is met. The targets come from the proposal, except those of `reachability`, which are in its `settings.json`.

The holdout postings are for one final run on finished code. Do not tune on them (see [../data/postings/README.md](../data/postings/README.md#holdout-postings)).

## Extraction

`extraction` runs the real models on the CPU and takes several minutes. It needs two things that are not in the repository:

- The flyer images for Evaluation 5. Make them with the script in [../data/flyers/README.md](../data/flyers/README.md).
- [NERSkill.Id](https://data.mendeley.com/datasets/5s8r9ndfvc/3), version 3 (Tentua et al., 2024, CC BY 4.0). Its site checks for a browser, so download `NERSkill.Id.txt` by hand and save it as `eval/.cache/NERSkill.Id.txt`, which git ignores. The script checks its SHA-256.

A part whose file is missing is skipped with a message; the rest still runs.

| Data | What is compared | How a skill counts as right |
|---|---|---|
| Labelled postings | The set of skill IDs found in a posting, after normalisation, with `mustHave` and `preferred` together | The ID is in the gold set. Unknown phrases are left out on both sides |
| NERSkill.Id, exact spans | Hard skill and technology spans in the sentence. For Jodoh Kerja, each phrase the models return is split and trimmed as normalisation does in the app, then found as whole words | The same start and end |
| NERSkill.Id, overlapping spans | The same spans | The found span and the gold span share text |

The baseline is an exact keyword match of every name, alias and Indonesian synonym in the skill dictionary, whole words only, ignoring case except for names of one or two letters. Jodoh Kerja does not look for soft skills, so a span that touches only a soft skill in NERSkill.Id counts neither for nor against either method. Precision, recall and F1 are computed over all postings or sentences together. `extraction/settings.json` holds how many NERSkill.Id sentences are used (a random sample with a fixed seed, 0 for all) and the F1 drop allowed in Evaluation 5.

## Reachability

`reachability` reads every posting with the real models and matches it with two invented CVs. The first has every skill in the graph, a project and ten years of experience. The second also lists every labelled skill that is outside the graph. It takes about two minutes for the 30 development postings.

| Column | Meaning |
|---|---|
| `noise` | Unknown requirements that match no labelled phrase, so ordinary text was taken for a skill |
| `labelled_shown` | Labelled phrases outside the graph that the report shows as a requirement |
| `labelled_shown_or_listed` | The same, or in "Other text we read" |
| `graph_cv_verdict`, `graph_cv_chance` | The result for the first CV |
| `naming_cv_verdict`, `naming_cv_chance` | The result for the second CV |
| `falls` | The chance never rises as required skills are taken away one at a time, and ends lower than it began |

The targets are at most 2 noise phrases per posting, at least 70% of the labelled phrases shown, "Qualified" for the second CV on every posting without noise, and a chance that never rises.

## Probability check

`probability_check/cases.json` holds the ten cases with the hand calculation written out. They use the table in `shared/bayes.json`, so a change there means doing the hand calculations again. In pgmpy each must-have skill is its own node, so the library also checks how the skills combine into the four levels of SkillsMet.

## Search benchmark

`search_benchmark/settings.json` holds the seed, the number of problems and their size. Each problem gives a user some random skills (with everything they imply) and a job that asks for skills the user does not cover. Every algorithm runs on the same problem, with the same actions and the same goal test, and a node counts as expanded when its successors are generated.

Two checks stand apart from our search code: networkx runs Dijkstra on the full graph of reachable states, and a brute-force check tries every set of skills. Both build every state, which doubles with each skill still open, so `networkxMaximumSkills` and `bruteForceMaximumSkills` keep them to the problems they can finish.
