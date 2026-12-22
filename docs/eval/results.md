# Evaluation results

The five evaluations from the proposal, run on the final code. Each section gives the target, the result and whether the target is met. The scripts are described in [eval/README.md](../../eval/README.md); every number here comes from the CSV files in this folder.

| Evaluation | Target | Result | Met |
|---|---|---|---|
| 1. Skill extraction, English postings | F1 above the keyword baseline | 0.876 against 0.891 | No |
| 1. Skill extraction, Indonesian postings | F1 above the keyword baseline | 0.883 against 0.881 | Yes |
| 1. Skill extraction, NERSkill.Id, exact spans | F1 above the keyword baseline | 0.349 against 0.403 | No |
| 1. Skill extraction, NERSkill.Id, overlapping spans | F1 above the keyword baseline | 0.510 against 0.546 | No |
| 2. Rules | 100% of the rule tests and the 20 hand-made pairs pass | 51 of 51 rule and pair tests; 67 of 67 knowledge tests in all | Yes |
| 3. Search | A* has the same cost as UCS and expands fewer nodes, on 50 problems | Same cost on 50 of 50; fewer nodes on 50 of 50 | Yes |
| 4. Probability | Difference below 0.001 from a hand calculation and from pgmpy, on 10 cases | Largest difference 0 | Yes |
| 5. OCR | F1 drops by at most 0.10 when the 15 Indonesian postings are read from images | Drop of 0.045 | Yes |

## 1. Skill extraction

`uv run python -m extraction`. Files: `extraction.csv`, `extraction-postings.csv`, `extraction.png`.

The 30 labelled postings (15 English, 15 Indonesian) are compared as sets of skill IDs after normalisation. Required and preferred skills count together, and unknown phrases are left out on both sides. The baseline is an exact keyword match of every skill name, alias and Indonesian synonym.

| Postings | Method | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| English | Keyword baseline | 53 | 13 | 0 | 0.803 | 1.000 | 0.891 |
| English | Jodoh Kerja | 53 | 15 | 0 | 0.779 | 1.000 | 0.876 |
| Indonesian | Keyword baseline | 48 | 12 | 1 | 0.800 | 0.980 | 0.881 |
| Indonesian | Jodoh Kerja | 49 | 13 | 0 | 0.790 | 1.000 | 0.883 |

![F1 of the keyword baseline and Jodoh Kerja](extraction.png)

On the labelled postings, the target is met for Indonesian and missed for English by two wrong skills.

- The labelled skills in these postings are almost always written with their usual name, so the keyword baseline already finds every English one (recall 1.000). On this data our method can only match it on recall, and anything extra counts as wrong.
- In English one extra wrong skill is UI/UX design, from phrases such as "Build user interfaces" (en-05) and "UI mockup" (en-07) that the labels do not count as a requirement. The other is IT support in en-15, from "Collaborate with Infrastructure, Security, Service Desk": "Service Desk" is a team there, not a skill. The baseline makes the same mistake. Our method used to miss it because the model tagged only part of the name; now a whole skill name wins over model pieces inside it, which fixes soft skills such as "bekerja sama" and costs this one match.
- Web development was added to the skill graph after the postings were labelled, so the labels never list it. Both methods now find it where a posting names it (en-02, en-06, id-02, id-03), and each of these counts as wrong. This costs both methods about 0.01 F1 and is why both are lower than in the first full run (English 0.891 and 0.898, Indonesian 0.899 and 0.897).
- In Indonesian our method finds Tableau in id-13, where the posting misspells it as "Tableu": the typo correction catches it and the keyword match cannot. It also reads "QA" in id-04 as software testing, like the baseline does, which the labels do not count.

### NERSkill.Id

NERSkill.Id (Tentua et al., 2024) is an outside dataset of Indonesian job-posting text with every hard skill and technology marked. A random sample of 2,000 of its sentences (seed 2026) is compared span by span: exact means the same start and end, overlapping means the found span and the labelled span share text. Spans that touch only a soft skill count for neither method.

| Spans | Method | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Exact | Keyword baseline | 4,814 | 3,112 | 11,150 | 0.607 | 0.302 | 0.403 |
| Exact | Jodoh Kerja | 8,783 | 25,577 | 7,181 | 0.256 | 0.550 | 0.349 |
| Overlapping | Keyword baseline | 6,491 | 1,313 | 9,473 | 0.832 | 0.407 | 0.546 |
| Overlapping | Jodoh Kerja | 12,314 | 20,020 | 3,650 | 0.381 | 0.771 | 0.510 |

The target is not met on NERSkill.Id. The two methods fail in opposite ways:

- Jodoh Kerja finds almost twice as many of the labelled skills (recall 0.771 against 0.407 with overlapping spans), because the models and the embeddings reach skills that are not in our 44-skill dictionary and phrases that are not written as a skill name.
- It also returns many phrases that are not skills: 10 to 13 per sentence, depending on how spans are matched (the sentences are long, about 100 words on average). The posting models were trained on English postings, and on Indonesian text they also tag duty phrases and ordinary words. In the app these become unknown requirements: shown to the user, never counted as missing, but they make the verdict "Not certain yet" when they are marked as required.
- The keyword baseline is precise but only knows our dictionary, so it misses most skills outside it.

Jodoh Kerja's spans are the phrases the models return, split and trimmed in the same way the app's normalisation does (a phrase made only of words like "dan" is dropped, "Menguasai Python" becomes "Python", "Python/Go" becomes two pieces), then found in the sentence as whole words. The first NERSkill.Id run used the raw phrases and found them anywhere in the text, so a single "dan" tagged by a model counted at every "dan" in a sentence; that gave 0.265 (exact) and 0.392 (overlapping), which measures text the app never uses. The numbers above use the corrected method; unknown pieces still count against Jodoh Kerja.

### Changes made during the run

The runs showed three gaps, fixed before the numbers above were taken:

- The models miss many skills in Indonesian text, so extraction now also searches the text for every known skill name. In the first run Indonesian F1 was 0.779 against the baseline's 0.897.
- Short names such as "Go" were not part of that search, so "Python/Bash/Go" lost Go (id-06). Names of one or two letters are now searched as written in the skill graph.
- Reading only the requirement sections of a posting first cost Indonesian recall: id-06 lost 7 of its 8 skills, because the bullet "- Sertifikasi preferred: AWS" was taken for a heading and only the lines after it were read (F1 0.816). A section now starts only at a heading line of its own. Of the 30 labelled postings only en-03 and id-11 have requirement headings, so the filter changes little here; it is meant for posts pasted by users that open with a company introduction.

## 2. Rules

`cd services/api && uv run pytest tests/knowledge`. 67 passed.

| Test file | What it checks | Tests |
|---|---|---|
| `test_rules.py` | R1 to R7, forward chaining, backward chaining and the traces | 23 |
| `test_soft_skills.py` | R8: a soft skill is covered by work or project experience and missing without it, its English and Indonesian phrases, and web development implied by the frameworks | 7 |
| `test_verdict_pairs.py` | The 20 hand-made CV and posting pairs with known verdicts and skill statuses, and that there are 20 | 21 |
| `test_postings.py` | The labelled postings are valid: 15 in each language, valid labels, skill IDs from the graph | 10 |
| `test_graph.py` | The skill graph is valid: every link exists, no prerequisite cycle, positive hours | 6 |

The 20 pairs include the three proposal examples, every rule, a requirement outside the graph, a low-confidence skill, an unclear image word with and without the CV covering it, and an empty CV. The whole backend suite has 454 tests, all passing.

## 3. Search

`uv run python -m search_benchmark`. Files: `search-benchmark.csv`, `search-benchmark.png`.

50 random problems on the real skill graph (seed 2026), each with 0 to 6 skills the user already has and 3 to 6 skills the job asks for. All three algorithms use the same actions, the same goal test and the same way of counting expanded nodes.

| Algorithm | Same hours as UCS | Median nodes | Total nodes |
|---|---|---|---|
| A* with the shared-cost heuristic | 50 of 50 | 39 | 8,366 |
| Uniform-cost search | 50 of 50 | 233.5 | 48,501 |
| Breadth-first search | 50 of 50 | 166 | 30,427 |

![Nodes expanded by A*, UCS and BFS](search-benchmark.png)

- A* expands fewer nodes than UCS on every one of the 50 problems, and about a sixth of the nodes in total.
- Two checks stand outside our search code: networkx Dijkstra on the full state graph gives the same hours on all 50 problems, and a brute-force search over every set of skills agrees on the 37 problems small enough to try.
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
| Text | 49 | 13 | 0 | 0.790 | 1.000 | 0.883 |
| Image | 44 | 12 | 5 | 0.786 | 0.898 | 0.838 |

![F1 of each posting read as text and as an image](ocr.png)

F1 drops by 0.045, within the 0.10 allowed. OCR mostly loses skills, not adds them: five skills are missed from the images, one each in id-03, id-06, id-09, id-10 and id-13. A requirement read with low OCR confidence is shown as uncertain in the app, never as missing, so a misread word does not turn into a wrong "missing".
