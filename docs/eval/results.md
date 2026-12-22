# Evaluation results

The five evaluations from the proposal, run on the final code. Each section gives the target, the result and whether the target is met. The scripts are described in [eval/README.md](../../eval/README.md); every number here comes from the CSV files in this folder.

| Evaluation | Target | Result | Met |
|---|---|---|---|
| 1. Skill extraction, English postings | F1 above the keyword baseline | 0.891 against 0.898 | No |
| 1. Skill extraction, Indonesian postings | F1 above the keyword baseline | 0.899 against 0.897 | Yes |
| 1. Skill extraction, NERSkill.Id | F1 above the keyword baseline | Not run: the dataset file is not in place | Not measured |
| 2. Rules | 100% of the rule tests and the 20 hand-made pairs pass | 44 of 44 rule and pair tests; 60 of 60 knowledge tests in all | Yes |
| 3. Search | A* has the same cost as UCS and expands fewer nodes, on 50 problems | Same cost on 50 of 50; fewer nodes on 50 of 50 | Yes |
| 4. Probability | Difference below 0.001 from a hand calculation and from pgmpy, on 10 cases | Largest difference 0 | Yes |
| 5. OCR | F1 drops by at most 0.10 when the 15 Indonesian postings are read from images | Drop of 0.072 | Yes |

## 1. Skill extraction

`uv run python -m extraction`. Files: `extraction.csv`, `extraction-postings.csv`, `extraction.png`.

The 30 labelled postings (15 English, 15 Indonesian) are compared as sets of skill IDs after normalisation. Required and preferred skills count together, and unknown phrases are left out on both sides. The baseline is an exact keyword match of every skill name, alias and Indonesian synonym.

| Postings | Method | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| English | Keyword baseline | 53 | 12 | 0 | 0.815 | 1.000 | 0.898 |
| English | Jodoh Kerja | 53 | 13 | 0 | 0.803 | 1.000 | 0.891 |
| Indonesian | Keyword baseline | 48 | 10 | 1 | 0.828 | 0.980 | 0.897 |
| Indonesian | Jodoh Kerja | 49 | 11 | 0 | 0.817 | 1.000 | 0.899 |

![F1 of the keyword baseline and Jodoh Kerja](extraction.png)

The target is met for Indonesian and missed for English by one wrong skill.

- The labelled skills in these postings are almost always written with their usual name, so the keyword baseline already finds every English one (recall 1.000). On this data our method can only match it on recall, and anything extra counts as wrong.
- In English the extra wrong skill is UI/UX design, from phrases such as "Build user interfaces" (en-05) and "UI mockup" (en-07) that the labels do not count as a requirement. In en-15 our method avoids a wrong IT support match that the baseline makes.
- In Indonesian our method finds Tableau in id-13, where the posting misspells it as "Tableu": the typo correction catches it and the keyword match cannot. It also reads "QA" in id-04 as software testing, like the baseline does, which the labels do not count.

**NERSkill.Id** (Tentua et al., 2024), the outside dataset with labelled skill spans in Indonesian sentences, was not measured: its site needs a browser, and the file was not yet saved as `eval/.cache/NERSkill.Id.txt`. With the file in place, the same command adds its rows to the table and the chart.

### Changes made during the run

The first run showed two gaps, fixed before the numbers above were taken:

- The models miss many skills in Indonesian text, so extraction now also searches the text for every known skill name. In the first run Indonesian F1 was 0.779 against the baseline's 0.897.
- Short names such as "Go" were not part of that search, so "Python/Bash/Go" lost Go (id-06). Names of one or two letters are now searched as written in the skill graph.

## 2. Rules

`cd services/api && uv run pytest tests/knowledge`. 60 passed.

| Test file | What it checks | Tests |
|---|---|---|
| `test_rules.py` | R1 to R7, forward chaining, backward chaining and the traces | 23 |
| `test_verdict_pairs.py` | The 20 hand-made CV and posting pairs with known verdicts and skill statuses, and that there are 20 | 21 |
| `test_postings.py` | The labelled postings are valid: 15 in each language, valid labels, skill IDs from the graph | 10 |
| `test_graph.py` | The skill graph is valid: every link exists, no prerequisite cycle, positive hours | 6 |

The 20 pairs include the three proposal examples, every rule, a requirement outside the graph, a low-confidence skill, an unclear image word with and without the CV covering it, and an empty CV. The whole backend suite has 434 tests, all passing.

## 3. Search

`uv run python -m search_benchmark`. Files: `search-benchmark.csv`, `search-benchmark.png`.

50 random problems on the real skill graph (seed 2026), each with 0 to 6 skills the user already has and 3 to 6 skills the job asks for. All three algorithms use the same actions, the same goal test and the same way of counting expanded nodes.

| Algorithm | Same hours as UCS | Median nodes | Total nodes |
|---|---|---|---|
| A* with the shared-cost heuristic | 50 of 50 | 34 | 7,707 |
| Uniform-cost search | 50 of 50 | 178 | 39,406 |
| Breadth-first search | 50 of 50 | 101.5 | 21,495 |

![Nodes expanded by A*, UCS and BFS](search-benchmark.png)

- A* expands fewer nodes than UCS on every one of the 50 problems, and about a fifth of the nodes in total.
- Two checks stand outside our search code: networkx Dijkstra on the full state graph gives the same hours on all 50 problems, and a brute-force search over every set of skills agrees on the 40 problems small enough to try.
- BFS also found the cheapest hours on these 50 problems, but it is not guaranteed to: it finds the fewest steps, not the fewest hours.

## 4. Probability

`uv run python -m probability_check`. Files: `probability-check.csv`, `probability-check.png`.

| Case | Ours | By hand | pgmpy |
|---|---|---|---|
| 1. Two skills matched, experience matches | 0.56075 | 0.56075 | 0.56075 |
| 2. One skill missing, experience matches | 0.1 | 0.1 | 0.1 |
| 3. One skill missing, experience does not match | 0.03 | 0.03 | 0.03 |
| 4. One uncertain skill, experience matches | 0.38861 | 0.38861 | 0.38861 |
| 5. One uncertain skill, experience does not match | 0.2147104 | 0.2147104 | 0.2147104 |
| 6. One uncertain skill, experience unclear | 0.3016602 | 0.3016602 | 0.3016602 |
| 7. Image posting, one clear and one missing skill | 0.191 | 0.191 | 0.191 |
| 8. Image posting with one unclear requirement, experience unclear | 0.229 | 0.229 | 0.229 |
| 9. Only a preferred skill, experience matches | 0.6 | 0.6 | 0.6 |
| 10. One matched and one unknown skill, experience does not match | 0.318 | 0.318 | 0.318 |

![P(PassScreening) from our code, by hand and from pgmpy](probability-check.png)

The difference is 0 in every case, against both the hand calculation and pgmpy. The CSV file writes out each hand calculation. Cases 4 to 6 show the effect of one uncertain skill: Docker read at 0.62 brings P(MustHaveAll) down to 0.577, so the chance is 0.389 even though experience matches. This checks that the network is computed correctly. The table values in `shared/bayes.json` are the team's estimates, so the result is not a prediction of hiring.

## 5. OCR

`uv run python -m extraction`, the same run as Evaluation 1. Files: `ocr.csv`, `ocr.png`.

The 15 Indonesian postings are read from their text and from flyer images made from the same text, then compared with the labels as in Evaluation 1.

| Posting read as | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| Text | 49 | 11 | 0 | 0.817 | 1.000 | 0.899 |
| Image | 43 | 12 | 6 | 0.782 | 0.878 | 0.827 |

![F1 of each posting read as text and as an image](ocr.png)

F1 drops by 0.072, within the 0.10 allowed. OCR mostly loses skills, not adds them: six skills are missed from the images, one each in id-01, id-03, id-06, id-09, id-10 and id-13. A requirement read with low OCR confidence is shown as uncertain in the app, never as missing, so a misread word does not turn into a wrong "missing".
