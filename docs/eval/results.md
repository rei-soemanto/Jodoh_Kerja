# Evaluation results

The five evaluations from the proposal, and a sixth check on whether a good CV can pass, run on the final code. Each section gives the target, the result and whether the target is met. The scripts are described in [eval/README.md](../../eval/README.md); every number here comes from the CSV files in this folder.

| Evaluation | Target | Result | Met |
|---|---|---|---|
| 1. Skill extraction, English postings | F1 above the keyword baseline | 0.895 against 0.911 | No |
| 1. Skill extraction, Indonesian postings | F1 above the keyword baseline | 0.911 against 0.910 | Yes |
| 1. Skill extraction, NERSkill.Id, exact spans | F1 above the keyword baseline | 0.366 against 0.451 | No |
| 1. Skill extraction, NERSkill.Id, overlapping spans | F1 above the keyword baseline | 0.521 against 0.585 | No |
| 2. Rules | 100% of the rule tests and the 20 hand-made pairs pass | 60 of 60 rule and pair tests; 77 of 77 knowledge tests in all | Yes |
| 3. Search | A* has the same cost as UCS and expands fewer nodes, on 50 problems | Same cost on 50 of 50; fewer nodes on 50 of 50 | Yes |
| 4. Probability | Difference below 0.001 from a hand calculation and from pgmpy, on 10 cases | Largest difference 0 | Yes |
| 5. OCR | F1 drops by at most 0.10 when the 15 Indonesian postings are read from images | Drop of 0.050 (0.0505) | Yes |
| 6. Reachability, 30 development postings | At most 2 ordinary phrases per posting taken for requirements | 0.77 | Yes |
| 6. Reachability, 30 development postings | At least 70% of the labelled skills outside the graph shown as requirements | 58% | No |
| 6. Reachability, 30 development postings | "Qualified" for a CV with every skill, on each posting without such phrases | 17 of 17 | Yes |

Section 7 gives the results on 12 other postings that were not used to tune anything.

## 1. Skill extraction

`uv run python -m extraction`. Files: `extraction.csv`, `extraction-postings.csv`, `extraction.png`.

The 30 labelled postings (15 English, 15 Indonesian) are compared as sets of skill IDs after normalisation. Required and preferred skills count together, and unknown phrases are left out on both sides. The baseline is an exact keyword match of every skill name, alias and Indonesian synonym.

| Postings | Method | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| English | Keyword baseline | 77 | 14 | 1 | 0.846 | 0.987 | 0.911 |
| English | Jodoh Kerja | 77 | 17 | 1 | 0.819 | 0.987 | 0.895 |
| Indonesian | Keyword baseline | 71 | 12 | 2 | 0.855 | 0.973 | 0.910 |
| Indonesian | Jodoh Kerja | 72 | 13 | 1 | 0.847 | 0.986 | 0.911 |

![F1 of the keyword baseline and Jodoh Kerja](extraction.png)

On the labelled postings, the target is met for Indonesian and missed for English by three wrong skills.

- The labelled skills in these postings are almost always written with their usual name, so the keyword baseline already finds nearly all of them. On this data our method can only match it on recall, and anything extra counts as wrong.
- In English the extra wrong skills are UI/UX design in en-05 ("Build user interfaces") and en-07 ("UI mockup"), SQL in en-01 and web development in en-06. The labels do not count these phrases as a requirement. In en-03 our method is right where the baseline takes the CSS in "Tailwind CSS" for a skill of its own.
- In Indonesian our method finds Tableau in id-13, where the posting misspells it as "Tableu", and wrongly adds cybersecurity in id-01. Both methods miss Kubernetes in id-10, which the posting writes as "Kubernates".
- These numbers are higher than in the previous full run (English 0.876, Indonesian 0.883) mostly because the skill graph grew from 44 to 74 skills and the labels with it. The baseline gained the same amount, so our method did not get better than the baseline by this.

### NERSkill.Id

NERSkill.Id (Tentua et al., 2024) is an outside dataset of Indonesian job-posting text with every hard skill and technology marked. A random sample of 2,000 of its sentences (seed 2026) is compared span by span: exact means the same start and end, overlapping means the found span and the labelled span share text. Spans that touch only a soft skill count for neither method.

| Spans | Method | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Exact | Keyword baseline | 5,565 | 3,165 | 10,399 | 0.638 | 0.349 | 0.451 |
| Exact | Jodoh Kerja | 9,383 | 25,892 | 6,581 | 0.266 | 0.588 | 0.366 |
| Overlapping | Keyword baseline | 7,185 | 1,413 | 8,779 | 0.836 | 0.450 | 0.585 |
| Overlapping | Jodoh Kerja | 12,790 | 20,304 | 3,174 | 0.386 | 0.801 | 0.521 |

The target is not met on NERSkill.Id. The two methods fail in opposite ways:

- Jodoh Kerja finds almost twice as many of the labelled skills (recall 0.801 against 0.450 with overlapping spans), because the models and the embeddings reach skills that are not in our 74-skill dictionary and phrases that are not written as a skill name.
- It also returns many phrases that are not skills: 10 to 13 per sentence, depending on how spans are matched (the sentences are long, about 100 words on average). The posting models were trained on English postings, and on Indonesian text they also tag duty phrases and ordinary words. This evaluation counts everything the models return. In the app most of these phrases do not look like a name, so they go to "Other text we read" and do not count (section 6).
- The keyword baseline is precise but only knows our dictionary, so it misses most skills outside it.

Jodoh Kerja's spans are the phrases the models return, split and trimmed in the same way the app's normalisation does (a phrase made only of words like "dan" is dropped, "Menguasai Python" becomes "Python", "Python/Go" becomes two pieces), then found in the sentence as whole words. The first NERSkill.Id run used the raw phrases and found them anywhere in the text, so a single "dan" tagged by a model counted at every "dan" in a sentence; that gave 0.265 (exact) and 0.392 (overlapping), which measures text the app never uses. The numbers above use the corrected method; unknown pieces still count against Jodoh Kerja.

### Changes made during the run

The runs showed three gaps, fixed before the numbers above were taken:

- The models miss many skills in Indonesian text, so extraction now also searches the text for every known skill name. In the first run Indonesian F1 was 0.779 against the baseline's 0.897.
- Short names such as "Go" were not part of that search, so "Python/Bash/Go" lost Go (id-06). Names of one or two letters are now searched as written in the skill graph.
- Reading only the requirement sections of a posting first cost Indonesian recall: id-06 lost 7 of its 8 skills, because the bullet "- Sertifikasi preferred: AWS" was taken for a heading and only the lines after it were read (F1 0.816). A section now starts only at a heading line of its own. Of the 30 labelled postings only en-03 and id-11 have requirement headings, so the filter changes little here; it is meant for posts pasted by users that open with a company introduction.

## 2. Rules

`cd services/api && uv run pytest tests/knowledge`. 77 passed.

| Test file | What it checks | Tests |
|---|---|---|
| `test_rules.py` | R1 to R7 and R9, forward chaining, backward chaining and the traces | 32 |
| `test_soft_skills.py` | R8: a soft skill is covered by work or project experience and missing without it, its English and Indonesian phrases, and web development implied by the frameworks | 7 |
| `test_verdict_pairs.py` | The 20 hand-made CV and posting pairs with known verdicts and skill statuses, and that there are 20 | 21 |
| `test_postings.py` | The labelled postings are valid: 15 development and 6 holdout postings in each language, valid labels, skill IDs from the graph | 11 |
| `test_graph.py` | The skill graph is valid: every link exists, no prerequisite cycle, positive hours | 6 |

The 20 pairs include the three proposal examples, every rule up to R7, a requirement outside the graph, a low-confidence skill, an unclear image word with and without the CV covering it, and an empty CV. The whole backend suite has 526 tests, all passing.

## 3. Search

`uv run python -m search_benchmark`. Files: `search-benchmark.csv`, `search-benchmark.png`.

50 random problems on the real skill graph (seed 2026), each with 0 to 6 skills the user already has and 3 to 6 skills the job asks for. All three algorithms use the same actions, the same goal test and the same way of counting expanded nodes.

| Algorithm | Same hours as UCS | Median nodes | Total nodes |
|---|---|---|---|
| A* with the shared-cost heuristic | 50 of 50 | 86 | 14,166 |
| Uniform-cost search | 50 of 50 | 349.5 | 87,283 |
| Breadth-first search | 45 of 50 | 288 | 40,964 |

![Nodes expanded by A*, UCS and BFS](search-benchmark.png)

- A* expands fewer nodes than UCS on every one of the 50 problems, and about a sixth of the nodes in total.
- Two checks stand outside our search code: networkx Dijkstra on the full state graph gives the same hours on the 44 problems with at most 16 skills still open, and a brute-force search over every set of skills agrees on the 30 problems with at most 12. The larger problems have too many states for either to finish.
- BFS misses the cheapest hours on 5 problems. It finds the fewest steps, not the fewest hours.

## 4. Probability

`uv run python -m probability_check`. Files: `probability-check.csv`, `probability-check.png`.

| Case | Ours | By hand | pgmpy |
|---|---|---|---|
| 1. Two skills matched, experience matches | 0.802645 | 0.802645 | 0.802645 |
| 2. One skill missing, experience matches | 0.2449 | 0.2449 | 0.2449 |
| 3. One skill missing, experience does not match | 0.1467 | 0.1467 | 0.1467 |
| 4. One uncertain skill, experience matches | 0.7150494 | 0.7150494 | 0.7150494 |
| 5. One uncertain skill, experience does not match | 0.4600342 | 0.4600342 | 0.4600342 |
| 6. One uncertain skill, experience unclear | 0.5875418 | 0.5875418 | 0.5875418 |
| 7. Image posting, one clear and one missing skill, experience matches | 0.34696 | 0.34696 | 0.34696 |
| 8. Image posting with one unclear requirement, experience unclear | 0.316 | 0.316 | 0.316 |
| 9. Only a preferred skill, experience matches | 0.85 | 0.85 | 0.85 |
| 10. One matched and one unknown skill, experience does not match | 0.3245 | 0.3245 | 0.3245 |

![P(PassScreening) from our code, by hand and from pgmpy](probability-check.png)

The difference is 0 in every case, against both the hand calculation and pgmpy. The CSV file writes out each hand calculation. Cases 4 to 6 show the effect of one uncertain skill: with Docker read at 0.62, all three skills are met with probability 0.577 and exactly two with 0.396, so the chance is 0.715 when experience matches. This checks that the network is computed correctly. The table values in `shared/bayes.json` are the team's estimates, so the result is not a prediction of hiring.

## 5. OCR

`uv run python -m extraction`, the same run as Evaluation 1. Files: `ocr.csv`, `ocr.png`.

The 15 Indonesian postings are read from their text and from flyer images made from the same text, then compared with the labels as in Evaluation 1.

| Posting read as | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| Text | 72 | 13 | 1 | 0.847 | 0.986 | 0.911 |
| Image | 65 | 13 | 8 | 0.833 | 0.890 | 0.861 |

![F1 of each posting read as text and as an image](ocr.png)

F1 drops by 0.0505, within the 0.10 allowed. OCR mostly loses skills, not adds them: the images lose seven skills that the text gives, three in id-06, two in id-03 and one each in id-09 and id-13. A requirement read with low OCR confidence is shown as uncertain in the app, never as missing, so a misread word does not turn into a wrong "missing".

## 6. Reachability

`uv run python -m reachability development`. File: `reachability-development.csv`.

The other evaluations did not ask a simple question: can a very good CV get "Qualified"? With the previous version it could not. A CV with every skill in the graph, a project and ten years of experience was "Not certain yet" on 29 of the 30 postings. The posting models had marked 1,219 phrases outside the graph as required, and only 113 of them were labelled skills. The chance was between 20% and 55%, and 40% to 43% on nine postings, because it depended only on how many skills the post listed.

| Measure, 30 development postings | Now |
|---|---|
| Ordinary phrases taken for requirements, per posting | 0.77 |
| "Qualified" for a CV with every skill in the graph | 7 |
| "Qualified" when the CV also lists the labelled tools outside the graph | 18 |
| The same, on postings without ordinary phrases among the requirements | 17 of 17 |
| Labelled skills outside the graph shown as requirements | 84 of 144 (58%) |
| The same, or listed under "Other text we read" | 121 of 144 (84%) |
| Chance for a CV with every skill in the graph | 34% to 83% |

- The 70% target for labelled skills is missed. Three things cause it. Some skills are written as plain words ("software development lifecycle", "observability", "least privilege"), and the filter cannot tell them from other plain words. Some tools have the name of an ordinary word ("Playwright", "Insomnia") and were removed from the list of tool names for that reason. And in en-03 the tools are named only under the duties, which are not read as requirements. 37 of the 60 skills that are not shown still appear under "Other text we read".  Of the 197 labelled phrases that were outside the graph before, 53 are now skills in the graph and are not part of the 58%.
- The chance never rises when a required skill is taken away. It can stay the same for one step, because the network has four levels and not one per skill.
- The seven postings a graph-only CV passes are those that ask for nothing outside the graph that the system recognises. A tool outside the graph blocks "Qualified" on purpose until the CV names it, because the system cannot know whether the user has it.

## 7. Holdout postings

`uv run python -m reachability holdout` and `uv run python -m extraction holdout`. Files: `reachability-holdout.csv`, `extraction-holdout.csv`, `extraction-holdout-postings.csv`.

Nothing in the app is trained by us, so it cannot be overfitted in the strict sense. But its word lists and rules were chosen on the 30 development postings, so results on those postings can look too good. Twelve other postings were collected and labelled before this version was written, and run once after the code was finished. The tables show that run. One bug it showed was fixed afterwards, as described below the tables; nothing else was changed because of it.

| Measure, 12 holdout postings | Previous version | Now |
|---|---|---|
| "Qualified" for a CV with every skill in the graph | 0 | 1 |
| "Qualified" when the CV also lists the labelled tools outside the graph | Not possible | 5 |
| The same, on postings without ordinary phrases among the requirements | Not possible | 5 of 6 |
| Ordinary phrases taken for requirements, per posting | 20.1 | 0.67 |
| Labelled skills outside the graph shown as requirements | Not measured | 35 of 71 (49%) |
| The same, or listed under "Other text we read" | Not measured | 63 of 71 (89%) |
| Chance for a CV with every skill in the graph | 19% to 47%, and 42.8% on four postings | 43% to 83%, 12 different values |

| Postings | Method | Right | Wrong | Missed | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| English | Keyword baseline | 50 | 4 | 1 | 0.926 | 0.980 | 0.952 |
| English | Jodoh Kerja | 49 | 4 | 2 | 0.925 | 0.961 | 0.942 |
| Indonesian | Keyword baseline | 40 | 4 | 0 | 0.909 | 1.000 | 0.952 |
| Indonesian | Jodoh Kerja | 36 | 2 | 4 | 0.947 | 0.900 | 0.923 |

- The noise filter and the chance hold up on postings they were not tuned on.
- Skill extraction is below the keyword baseline in both languages. In Indonesian all four missed skills are in id-06 of the holdout (id-h06): a requirement wraps onto a short second line, the app took that line for a heading, and the skills after it were not read.
- That bug is now fixed. id-h06 then gives all five labelled skills and one wrong one, which would make the Indonesian F1 0.964 against 0.952. This is not a holdout result, because the fix came from looking at this posting. The fix changes no other posting text and none of the 15 images, so every other number in this document stays the same.
- Showing the labelled skills outside the graph is weaker here (49%) than on the development postings (58%). en-h03 is the one posting without ordinary phrases that still does not qualify, and the three "ordinary phrases" in id-h05 are real networking terms (WLAN, OSPF, BGP) that are not among its labelled skills outside the graph.
- The limits of this test are in [data/postings/README.md](../../data/postings/README.md#holdout-postings): 12 postings, one job site, and one person who labelled and tuned.
