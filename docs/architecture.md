# Architecture

How the parts of Jodoh Kerja fit together, and the contracts between them. The report format is defined in [match-report.schema.json](../shared/schemas/match-report.schema.json); this page explains it.

## Pipeline

`POST /match` runs the modules in this order:

1. **Perception** reads the CV and the posting and returns phrases with confidence.
2. **Normalisation** maps each phrase to a skill ID or to `unknown`.
3. **Knowledge** builds the facts, applies the rules and explains each requirement.
4. **Uncertainty** computes the chance of passing the first screening and picks one question.
5. **Search** plans the learning path to the missing must-have skills.

Answering the question or correcting the experience changes the facts and repeats steps 3 to 5. Perception does not run again.

## Endpoints

| Endpoint | Input | Returns |
|---|---|---|
| `POST /match` | Multipart: `cv` (file) or `cvText`, and `postingText` or `postingImage` | Match report |
| `POST /match/{id}/answer` | `skillId`, `known` (true or false) | Updated match report |
| `POST /match/{id}/experience` | `match` (true or false) | Updated match report |
| `DELETE /match/{id}` | None | Nothing; the session and its files are deleted |
| `GET /health` | None | `{ "status": "ok" }` |

Only `GET /health` exists so far.

## Match report

Every field is always present. A field with no value is `null`, and an empty list is `[]`. JSON uses camelCase and Python uses snake_case.

### Verdict

The verdict looks only at must-have skills. The first row that applies wins.

| Verdict | When |
|---|---|
| `not_qualified` | At least one must-have skill is `missing` |
| `undetermined` | None is missing, but at least one is `uncertain` or `unknown` |
| `qualified` | Every must-have skill is `matched` |

`rulesUsed` lists the rules behind the verdict. R5 is used only by the learning path, so it does not appear there.

### Skills

`skills` has one entry per requirement in the posting. CV skills that the posting does not ask for are left out.

| Field | Meaning |
|---|---|
| `id` | Skill ID from the skill graph, or `unknown`. Several entries can be `unknown`, so use `name` to tell them apart |
| `status` | `matched`, `missing`, `uncertain` or `unknown` |
| `source` | `cv` (written in the CV), `derived` (covered through R1 or an equivalent skill), `user` (the user's answer), `posting` (seen only in the posting) |
| `mustHave` | `false` for a preferred skill, which never affects the verdict or the chance |
| `confidence` | P(covered): how sure we are that the user has the skill. 0 when missing, `null` when unknown. A derived skill takes the confidence of the skill it came from |
| `requirementConfidence` | P(mustHave): how sure we are that the posting asks for it. 1 for a text posting, the OCR confidence for an image |
| `explanation` | One plain Indonesian sentence shown above the trace |
| `trace` | The proof, one step per entry, each with its rule. Empty only for `unknown` |

A skill is `uncertain` when `confidence` is above 0 but below `uncertainThreshold`, or when `requirementConfidence` is below it.

### Experience

`match` is `true` when `foundYears` is at least `requiredYears`. Only years are compared, not the type of experience.

| Situation | `match` | `source` |
|---|---|---|
| The posting asks for no experience (`requiredYears` is 0) | `true` | `extracted` |
| Both numbers were found | Result of the comparison | `extracted` |
| The posting asks for experience but the CV is unclear | `null` | `unknown`, with an `experience_unclear` warning |
| The user corrected it | The user's answer | `user` |

### Probability

| Field | Meaning |
|---|---|
| `mustHaveAll` | Product over the must-have skills of 1 − `requirementConfidence` × (1 − `confidence`). Unknown skills are left out |
| `expMatch` | 1 when experience matches, 0 when it does not, and the prior in `shared/bayes.json` when it is unclear |
| `pass` | Sum over both parents, using the table in `shared/bayes.json` |

Values are not rounded for display; the frontend does that.

### Question

The uncertain must-have skill with the highest expected information gain on passing the screening, in bits (log base 2). `null` when nothing is uncertain.

### Learning path

The path covers must-have skills that are `missing`. An uncertain skill joins the path only after the user says they do not know it. An uncertain skill does not count as covered when it is a prerequisite.

`nodesExpanded` counts the states whose successors were generated, so the goal state is not counted. `algorithm` is `greedy` and `optimal` is `false` when the search reached `searchNodeLimit`. With nothing to learn, `steps` is empty and both numbers are 0.

### Warnings

| Code | When |
|---|---|
| `scanned_pdf` | The PDF has no readable text |
| `few_skills_found` | A PDF CV gave fewer skills than `minimumCvSkills`, so the user should paste the text |
| `low_ocr_confidence` | Part of the image was hard to read |
| `unknown_requirement` | A requirement is not in the skill graph |
| `experience_unclear` | The experience could not be read from the CV |
| `path_not_optimal` | The search reached its node limit |

## Functions between modules

Modules call each other only through these functions. `SkillResult`, `Experience`, `Probability`, `Question`, `LearningPath` and `ReportWarning` are in `services/api/app/schemas.py`. The other types belong to the module that returns them.

| Module | Function | Returns |
|---|---|---|
| `perception` | `extract_cv(source)` | `Extraction` |
| `perception` | `extract_posting(source)` | `Extraction` |
| `perception` | `match_experience(cv, posting)` | `Experience` |
| `normalise` | `normalise(phrases)` | `list[SkillMention]` |
| `knowledge` | `build_facts(cv_mentions, posting_mentions, graph)` | `FactBase` |
| `knowledge` | `forward_chain(facts)` | `FactBase` |
| `knowledge` | `explain(facts)` | `list[SkillResult]` |
| `knowledge` | `decide(skill_results)` | Verdict and rules used |
| `knowledge` | `learnable(facts, skill_id)` | `bool` |
| `uncertainty` | `pass_probability(skill_results, experience)` | `Probability` |
| `uncertainty` | `best_question(skill_results, experience)` | `Question` or `None` |
| `uncertainty` | `apply_answer(facts, skill_id, known)` | `FactBase` |
| `search` | `plan_path(facts, targets, graph, algorithm="astar")` | `LearningPath` |

| Type | Fields |
|---|---|
| `Extraction` | `phrases`, `experience_years` (found in a CV, required by a posting, or `None`), `warnings` |
| `Phrase` | `text`, `label`, `confidence`, `source`, `ocr_confidence` (1 for text), `must_have` |
| `SkillMention` | `skill_id`, `text`, `confidence`, `ocr_confidence`, `must_have`, `matched_by` (`synonym`, `embedding` or `None`) |

The posting model only marks skill phrases. Perception sets `must_have` to `false` when the phrase is in a section or sentence with words such as "nilai plus", "diutamakan", "preferred" or "nice to have".

`equivalent(t, s)` is read in one direction: having `t` covers a requirement for `s`. The skill graph lists both directions when both are true.

## Search heuristic

Learning one skill can cover several requirements through `implies` and `equivalent`, so adding up the hours of every missing skill can overestimate the remaining cost. A* uses a shared cost instead:

h(n) = Σ over each missing must-have m of the minimum, over each skill a that covers m, of hours(a) ÷ k(a)

Here k(a) is the number of missing must-haves that `a` covers. Each skill's hours are split across the requirements it covers, so h never exceeds the true cost. When no skill covers more than one requirement and there is no cheaper equivalent, h is the plain sum, which is 47 hours in the Junior Data Analyst example.

## Settings

| File | Values |
|---|---|
| `shared/config.json` | `uncertainThreshold`, `minimumCvSkills`, `searchNodeLimit`, `sessionLifetimeMinutes`, `ocrResizeFactor` |
| `shared/bayes.json` | The probability table for passing the screening, and the prior for `expMatch` |

The probabilities and the prior of 0.5 are our own estimates, not learned from screening data.

## Fixtures

All people and companies in `shared/fixtures/` are invented. A CV, a posting and a report with the same file name belong together. The confidences are fixed examples, not model output.

| Case | Shows |
|---|---|
| `junior-data-analyst` | Not qualified; SQL, Pandas and Tableau missing; a 47-hour path |
| `backend-developer` | Qualified; Python derived from Django, SQL covered by PostgreSQL, a preferred skill missing |
| `junior-backend-docker` | Undetermined; Docker at 0.62; a 0.389 chance and a question about Docker |
| `junior-backend-docker-answered` | The same case after "yes": qualified, with a 0.566 chance |

## Changing the report

Change `services/api/app/schemas.py` and `shared/schemas/match-report.schema.json` together, then update the fixtures. `services/api/tests/routes/test_schema.py` fails when they differ.
