# Architecture

How the parts of Jodoh Kerja fit together, and the contracts between them. The report format is defined in [match-report.schema.json](../shared/schemas/match-report.schema.json); this page explains it.

## Pipeline

`POST /match` runs the modules in this order:

1. **Perception** reads the CV and the posting and returns phrases with confidence.
2. **Normalisation** maps each phrase to a skill ID or to `unknown`.
3. **Knowledge** builds the facts, applies the rules and explains each requirement.
4. **Uncertainty** computes the chance of passing the first screening.
5. **Search** builds the learning suggestions: the skills to learn next, in order, to cover the missing must-have skills.

Correcting the experience repeats step 4 only, because the verdict and the learning suggestions depend on skills alone. Perception does not run again.

## Endpoints

| Endpoint | Input | Returns |
|---|---|---|
| `POST /match` | Multipart: `cv` (file) or `cvText`, and `postingText` or `postingImage` | Match report |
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

`rulesUsed` lists the rules behind the verdict. R5 is used only by the learning suggestions, so it does not appear there.

### Skills

`skills` has one entry per requirement in the posting. CV skills that the posting does not ask for are left out.

| Field | Meaning |
|---|---|
| `id` | Skill ID from the skill graph, or `unknown`. Several entries can be `unknown`, so use `name` to tell them apart |
| `status` | `matched`, `missing`, `uncertain` or `unknown` |
| `source` | `cv` (written in the CV), `derived` (covered through R1 or an equivalent skill), `posting` (seen only in the posting) |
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
| The user corrected it | The user's correction | `user` |

### Probability

| Field | Meaning |
|---|---|
| `mustHaveAll` | Product over the must-have skills of 1 − `requirementConfidence` × (1 − `confidence`). Unknown skills are left out |
| `expMatch` | 1 when experience matches, 0 when it does not, and the prior in `shared/bayes.json` when it is unclear |
| `pass` | Sum over both parents, using the table in `shared/bayes.json` |

Values are not rounded for display; the frontend does that.

### Learning suggestions

`learningSuggestions` holds the path A* found. Each step is one suggestion: a skill to learn next, with its hours. The path covers must-have skills that are `missing`. An uncertain skill does not count as covered when it is a prerequisite.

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

Modules call each other only through these functions. `SkillResult`, `Experience`, `Probability`, `LearningSuggestions` and `ReportWarning` are in `services/api/app/schemas.py`. The other types belong to the module that returns them.

| Module | Function | Returns |
|---|---|---|
| `perception` | `extract_cv(source)` | `Extraction` |
| `perception` | `extract_posting(source)` | `Extraction` |
| `perception` | `match_experience(cv, posting)` | `Experience` |
| `perception` | `experience_warnings(experience)` | `list[ReportWarning]` |
| `normalise` | `normalise(phrases)` | `list[SkillMention]` |
| `knowledge` | `build_facts(cv_mentions, posting_mentions, graph)` | `FactBase` |
| `knowledge` | `forward_chain(facts)` | `FactBase` |
| `knowledge` | `explain(facts)` | `list[SkillResult]` |
| `knowledge` | `decide(skill_results)` | Verdict and rules used |
| `knowledge` | `learnable(facts, skill_id)` | `bool` |
| `uncertainty` | `pass_probability(skill_results, experience)` | `Probability` |
| `search` | `plan_path(facts, targets, graph, algorithm="astar")` | `LearningSuggestions` |

| Type | Fields |
|---|---|
| `Extraction` | `phrases`, `experience_years` (found in a CV, required by a posting, or `None`), `warnings` |
| `Phrase` | `text`, `label` (`skill` or `knowledge`), `confidence`, `source` (`cv` or `posting`), `ocr_confidence` (1 for text), `must_have` |
| `SkillMention` | `skill_id` (or `unknown`), `text`, `confidence`, `ocr_confidence`, `must_have`, `matched_by` (`synonym`, `spelling`, `embedding` or `None`), `similarity` (the cosine similarity for an `embedding` match, otherwise `None`) |

`equivalent(t, s)` is read in one direction: having `t` covers a requirement for `s`. The skill graph lists both directions when both are true.

## Perception

`extract_cv(source)` takes the bytes of a PDF or pasted text. `extract_posting(source)` takes the bytes of an image or pasted text. The code is in `services/api/app/perception/`.

| Step | How |
|---|---|
| PDF | pdfplumber reads the text. A PDF with no readable text gives `scanned_pdf`. A PDF CV with fewer than `minimumCvSkills` skills gives `few_skills_found` |
| Image | Enlarged by `ocrResizeFactor`, made grayscale, then read by EasyOCR in Indonesian and English. The pieces are put in reading order, line by line |
| CV skills | `Yousef-Awad/cv-parser-roberta-v2`. Only `SKILL` spans are kept, so job titles and schools never leave perception |
| Posting skills | `jjzha/jobbert_skill_extraction` and `jjzha/jobbert_knowledge_extraction`. Overlapping spans from the two become one phrase with the higher confidence and that model's label (`skill` or `knowledge`) |
| Phrases | The text goes to the models in pieces of at most 100 words, split at line ends. Sub-word tokens join their word, and our own code merges the BIO tags into phrases. A phrase's `confidence` is the mean score of its words |
| OCR confidence | The lowest confidence among the OCR pieces under the phrase; 1 for text. A phrase below `uncertainThreshold` gives `low_ocr_confidence` |
| Preferred skills | `must_have` is `false` when the phrase's sentence or section has "nilai plus", "diutamakan", "preferred" or "nice to have". A section starts at a heading (a line ending in ":", or a line of up to four words followed by a bullet) and runs to the next heading |
| Repeats | A phrase found twice is kept once, with the higher confidence. It is a must-have when any of its places is |

### Experience

Years come from our own rules, not from a model.

- **CV:** date ranges such as "Januari 2024 - Desember 2025", "06/2023 - sekarang" or "2022 - 2023" under an experience heading (Pengalaman, Pengalaman Kerja, Riwayat Pekerjaan, Experience, Work Experience, Employment). A range with years only runs from January to December. Overlapping jobs count once. Dates under education, organisation, training and other headings are ignored. With no dates, a line such as "berpengalaman 3 tahun" is used; otherwise the years are `None`.
- **Posting:** the first number of years or months in a line that mentions pengalaman or experience, skipping a clause about age ("usia maksimal 30 tahun"). "1-2 tahun" counts as 1 and "6 bulan" as 0.5. No such line means no years are asked.
- `match_experience(cv, posting)` follows the experience table above. `experience_warnings(experience)` gives `experience_unclear` when `source` is `unknown`.

### Models and cache

`load_models()` loads the three models and EasyOCR on the CPU once and keeps them; the backend calls it at start-up. It is the only function that imports `transformers` or `easyocr`, so the tests pass fake models instead. Results are cached per document, keyed by the SHA-256 of the file or text, for `sessionLifetimeMinutes` and for at most `perceptionCacheEntries` documents. `forget(key)` removes a document when its session ends. The cache holds the extracted phrases and years, never the CV text.

Measured on a development laptop with the CPU only: loading the models takes about 15 s once they are downloaded (about 2.5 minutes on the first run, download included). A text CV or a text posting takes 0.1 to 0.2 s, and an image posting 3.5 to 6.5 s, most of it OCR. The three models were trained on English data, so on the Indonesian fixtures they miss some skills and mark some ordinary words (for example "dengan"); Evaluation 1 measures this.

## Normalisation

`normalise(phrases)` turns perception phrases into `SkillMention`s. The code is in `services/api/app/normalise/`. Each phrase goes through these steps, and the first step that finds a skill wins:

| Step | How | `matched_by` |
|---|---|---|
| Tidy | Collapse spaces, strip bullets and edge punctuation. A phrase made only of common words or numbers ("dengan", "pengalaman 3 tahun") is not a skill and is left out | |
| Whole phrase | Look the phrase up, ignoring case and hyphens, among the skill IDs, names and aliases in `data/skills/skills.json` and the Indonesian dictionary in `data/synonyms/indonesian.json`. A version number at the end is ignored ("Laravel 10", "Vue3") | `synonym` |
| Names inside | Find every known name of at least three letters that stands alone inside the phrase, longest first: "CI/CD pipeline" gives `ci-cd`, "Python dan SQL" gives `python` and `sql` | `synonym` |
| Pieces | Split the rest at "/", ",", "(", "dan", "atau", "and", "or" and similar, and drop common words at the edges of each piece. Each piece is looked up whole, which is the only way a one- or two-letter name such as "Go" is matched | `synonym` |
| Spelling | A piece one typo away from exactly one skill's name: two neighbouring letters swapped, one letter extra or one missing ("Pyhton", "Postgress", "Exel"). A changed letter does not count, so "NestJS" never becomes Next.js | `spelling` |
| Embedding | A piece of at least `minimumEmbeddingWords` words is compared with every skill name and alias by the cosine similarity of `LazarusNLP/all-indo-e5-small-v3` sentence embeddings (mean pooling). It takes the closest skill when the similarity is at least `similarityThreshold` ("Amazon Cloud" → `aws`) | `embedding` |
| Unknown | Anything else keeps its text with `skill_id` `unknown`, so the report can show it as unknown (PR-06) | `None` |

Every mention keeps the `confidence`, `ocr_confidence` and `must_have` of its phrase; normalisation never drops a skill for a low confidence (PR-07). Mentions of the same skill become one, with the highest confidence and OCR confidence, `must_have` if any of them is, and the text of the most confident one. A dictionary or spelling match wins over an embedding match. Unknown mentions are merged only when their text is the same.

The skill names are embedded once, when `shared_index()` first runs at start-up (about 12 s with the model load). After that, a posting's phrases take about 0.1 to 0.2 s, because only the pieces that reach the embedding step are embedded, in one batch. `load_embedder()` in `app/perception/models.py` is the only place the embedding model is loaded, so the tests pass a fake embedder.

### Choosing the threshold

The threshold is set with `uv run python -m app.normalise.calibrate`, from `services/api`, on the hand-written phrases in `data/synonyms/calibration.json` (36 that should map to a skill and 46 that should stay unknown). None of them comes from `data/postings/`, which is kept for Evaluation 1. The command tries thresholds from 0.70 to 0.99 and keeps those that match no phrase to a wrong skill, because a wrong skill can say a requirement is met when it is not, while unknown is shown honestly. Of those, it takes the ones with the most correct answers, and their middle value.

Result with the real model: thresholds from 0.82 to 0.90 make no wrong match, so the threshold is 0.86. The whole list then scores 64 of 82: all 15 typos are corrected by the spelling step, and only 3 of the 18 multi-word paraphrases reach the threshold. Calling everything unknown would score 46. Single words are never embedded, because single unknown names landed on a wrong skill ("Express.js" → Vue, "Apps" → Android) and the only correct single-word case was a version number, which the lookup now handles. The model's similarities are spread widely: an unrelated tool such as "Ruby on Rails" reaches 0.81 against Node.js.

Checked against the gold skill phrases of the 30 labelled postings (a check only, nothing was tuned on it): 283 of 304 distinct phrases get the gold skill or `unknown`. Seven get a wrong skill, all from a known name inside a longer one ("Tailwind CSS" → `css`, "Microsoft SQL Server" → `sql`).

The posting models also return many duty phrases ("works closely with developers", "reviews"). They match no skill, so they come out as `unknown`.

## Search heuristic

Learning one skill can cover several requirements through `implies` and `equivalent`, so adding up the hours of every missing skill can overestimate the remaining cost. A* uses a shared cost instead:

h(n) = Σ over each missing must-have m of the minimum, over each skill a that covers m, of hours(a) ÷ k(a)

Here k(a) is the number of missing must-haves that `a` covers. Each skill's hours are split across the requirements it covers, so h never exceeds the true cost. When no skill covers more than one requirement and there is no cheaper equivalent, h is the plain sum, which is 24 hours in the Junior Data Analyst example.

## Settings

| File | Values |
|---|---|
| `shared/config.json` | `uncertainThreshold`, `minimumCvSkills`, `searchNodeLimit`, `sessionLifetimeMinutes`, `ocrResizeFactor`, `perceptionCacheEntries` |
| `shared/bayes.json` | The probability table for passing the screening, and the prior for `expMatch` |
| `shared/normalise.json` | `similarityThreshold` for embedding matches, and `minimumEmbeddingWords` |

The probabilities and the prior of 0.5 are our own estimates, not learned from screening data.

## Fixtures

All people and companies in `shared/fixtures/` are invented. A CV, a posting and a report with the same file name belong together. The confidences are fixed examples, not model output.

| Case | Shows |
|---|---|
| `junior-data-analyst` | Not qualified; SQL, Pandas and Tableau missing; a 24-hour path |
| `backend-developer` | Qualified; Python derived from Django, SQL covered by PostgreSQL, a preferred skill missing |
| `junior-backend-docker` | Undetermined; Docker at 0.62, shown as uncertain; a 0.389 chance |

## Changing the report

Change `services/api/app/schemas.py` and `shared/schemas/match-report.schema.json` together, then update the fixtures. `services/api/tests/routes/test_schema.py` fails when they differ.
