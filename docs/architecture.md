# Architecture

How the parts of Jodoh Kerja fit together, and the contracts between them. The report format is defined in [match-report.schema.json](../shared/schemas/match-report.schema.json); this page explains it.

## Pipeline

`POST /match` runs the modules in this order:

1. **Perception** reads the CV and the posting and returns phrases with confidence.
2. **Normalisation** maps each phrase to a skill ID or to `unknown`.
3. **Knowledge** builds the facts, applies the rules and explains each requirement.
4. **Uncertainty** computes the chance of passing the first screening.
5. **Search** builds the learning suggestions: the skills to learn next, in order, to cover the missing and uncertain must-have skills.

The matching runs in a worker thread, so the server still answers other requests while a match is running. Steps 1 and 2 use the models, and one match at a time may use them; another match waits for its turn.

Correcting the experience repeats step 4 only, because the verdict and the learning suggestions depend on skills alone. Perception does not run again.

## Endpoints

| Endpoint | Input | Returns |
|---|---|---|
| `POST /match` | Multipart: `cv` (file) or `cvText`, and `postingText` or `postingImage`; optional `progressKey` | Match report |
| `GET /match/progress/{key}` | None | `{ "step": … }`, the step a running match has reached |
| `POST /match/{id}/experience` | `match` (true or false) | Updated match report |
| `DELETE /match/{id}` | None | Nothing; the session and its files are deleted |
| `GET /health` | None | `{ "status": "ok" }` |

`POST /match` needs exactly one CV (a PDF file or text) and exactly one posting (text, or a PNG or JPEG image); otherwise it answers 422. A file larger than `maxUploadMegabytes` gets 413, and a file whose first bytes are not a PDF, PNG or JPEG, or an image that cannot be opened, gets 415. A damaged or locked PDF is treated as a PDF without text, so the report comes back with a `scanned_pdf` warning. The two `/match/{id}` endpoints answer 404 once the session has ended. The correction sets `experience.source` to `user`, recomputes only `probability` and removes the `experience_unclear` warning; the skills, verdict and suggestions stay the same.

`progressKey` is 32 random hexadecimal characters chosen by the browser. While the match runs, `GET /match/progress/{key}` returns `reading_cv`, `reading_posting`, `matching`, `chance` or `suggestions`. It returns `null` for a key that is not running, and the key is dropped as soon as the match ends. No part of the CV or the posting is in it.

The browser may call the API from the origins in the `WEB_ORIGINS` environment variable, comma-separated (default `http://localhost:3000`).

### Sessions

A session holds the report and the cache keys of its two documents, in memory only. It ends when the user calls `DELETE /match/{id}` or `sessionLifetimeMinutes` after it started. When it ends, its documents are removed from the perception cache unless another live session uses the same document. A background task removes ended sessions and old cache entries every `sessionSweepSeconds`, so they go even when no new request arrives. The app keeps uploaded files in memory. The web framework puts a file above 1 MB in a temporary file while the request runs, and that file is deleted with the request. The session ID is 16 random bytes in URL-safe base64. Restarting the backend ends every session.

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

`otherPhrases` lists the text the models marked in the posting that does not look like the name of a tool or skill ("Bachelor's degree", "kebutuhan"). It is shown in a collapsed list, so nothing disappears silently (PR-07), but it changes neither the verdict nor the chance.

| Field | Meaning |
|---|---|
| `id` | Skill ID from the skill graph, or `unknown`. Several entries can be `unknown`, so use `name` to tell them apart |
| `status` | `matched`, `missing`, `uncertain` or `unknown` |
| `source` | `cv` (written in the CV, also when matched by name only), `derived` (covered through R1, an equivalent skill, or R8 for a soft skill), `posting` (seen only in the posting) |
| `mustHave` | `false` for a preferred skill, which never affects the verdict or the chance |
| `confidence` | P(covered): how sure we are that the user has the skill. 0 when missing, `null` when unknown. A skill matched by name takes the confidence of the name in the CV. A derived skill takes the confidence of the skill it came from; a soft skill shown by R8 takes `softSkillConfidence` |
| `requirementConfidence` | P(mustHave): how sure we are that the posting asks for it. 1 for a text posting, the OCR confidence for an image |
| `explanation` | One plain English sentence shown above the trace |
| `trace` | The proof, one step per entry, each with its rule. Never empty: an `unknown` skill has one R7 step |

A skill is `uncertain` when the CV does not cover it and either the CV shows it only below `uncertainThreshold` (`confidence` above 0 but below the threshold) or the posting's word for it was read below the threshold (`requirementConfidence` below it, `confidence` 0). A requirement the CV covers is `matched` even when its OCR confidence is low.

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
| `skillsMet` | The probability of each level: `all`, `most` (at least two thirds of the must-have skills met), `some` (at least one third) and `few`. The four add up to 1. How they are computed is under [Uncertainty](#uncertainty) |
| `expMatch` | 1 when experience matches, 0 when it does not, and the prior in `shared/bayes.json` when it is unclear |
| `pass` | Sum over the four levels and both values of `expMatch`, using the table in `shared/bayes.json` |

Values are not rounded for display; the frontend does that.

### Learning suggestions

`learningSuggestions` holds the path A* found. Each step is one suggestion: a skill to learn next. The path covers every must-have skill that is `missing` or `uncertain`; `unknown`, preferred and soft skills are left out, since a soft skill is shown by experience, not studied in hours. An uncertain skill does not count as covered when it is a prerequisite.

| Step field | Meaning |
|---|---|
| `skillId`, `name`, `hours` | The skill to learn and its study hours from the skill graph |
| `covers` | The required skills this step covers for the first time, in the posting's order. Empty for a prerequisite the job does not ask for |
| `uncertain` | `true` when every skill it covers is `uncertain`, so the user can skip it if they already have the skill and only need to write it clearly in the CV |
| `trace` | R5 for why the skill can be learned now, then R1 and R2 for each skill it covers |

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
| `knowledge` | `build_facts(cv_mentions, posting_mentions, graph, practice, names)` | `FactBase` |
| `knowledge` | `forward_chain(facts)` | `FactBase` |
| `knowledge` | `explain(facts)` | `list[SkillResult]` |
| `knowledge` | `decide(skill_results)` | Verdict and rules used |
| `knowledge` | `learnable(facts, skill_id)` | `bool` |
| `uncertainty` | `pass_probability(skill_results, experience)` | `Probability` |
| `search` | `plan_path(facts, targets, graph, algorithm="astar")` | `LearningSuggestions` |

| Type | Fields |
|---|---|
| `Extraction` | `phrases`, `experience_years` (found in a CV, required by a posting, or `None`), `warnings`, `practice` (see below), `names` (every tool name and every item under a skills heading in a CV, for R9) |
| `Phrase` | `text`, `label` (`skill`, `knowledge`, `tool` or, in a CV's `names`, `listed`), `confidence`, `source` (`cv` or `posting`), `ocr_confidence` (1 for text), `must_have` |
| `SkillMention` | `skill_id` (or `unknown`), `named` (`false` when an unknown phrase does not look like a tool or skill name), `text`, `confidence`, `ocr_confidence`, `must_have`, `matched_by` (`synonym`, `spelling`, `embedding` or `None`), `similarity` (the cosine similarity for an `embedding` match, otherwise `None`) |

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
| Preferred skills | `must_have` is `false` when the phrase's sentence or section has "nilai plus", "diutamakan", "preferred" or "nice to have". A section starts at a heading (a line ending in ":", a line of up to four words followed by a bullet, or a line that is only a section name such as "Nice to have", "Nilai plus", "Requirements" or "Syarat", because OCR often drops the bullets) and runs to the next heading |
| Skill names | The models miss many skills in Indonesian text, so the text is also searched for every skill name, alias and Indonesian synonym, as whole words, ignoring case. Names of one or two letters (Go, JS, ML, QA, TS, UX) count only when written exactly so and not joined to another word by a hyphen, so "go-live" is not Go. A name inside a longer phrase the models already found is left to that phrase. When the models found only part of a name, or exactly the name, the name replaces those pieces and keeps the higher confidence, so "sama" tagged inside "bekerja sama" becomes the soft skill, and MySQL tagged at 0.55 under a skills heading still gets `nameMatchConfidence`. In a CV, a name under a skills heading (Keahlian, Kemampuan, Keterampilan, Kompetensi, Skills, Technical Skills) gets `nameMatchConfidence`, so it counts as written in the CV; a name anywhere else gets `nameMentionConfidence`, below `uncertainThreshold`, so a skill mentioned only in passing is `uncertain`. In a posting a name gets `nameMatchConfidence`, with the OCR confidence and the must-have mark of its place |
| Tool names | The CV and the posting are also searched for the names in `data/skills/tool-names.json` that are not skills in the graph. In a CV these go into `names`, with `nameMatchConfidence` under a skills heading and `nameMentionConfidence` elsewhere, together with every item of up to five words under a skills heading. In a posting they become phrases like any other |
| Requirement sections | When a posting has a requirement heading (Syarat, Persyaratan, Kualifikasi, Kriteria, Requirements, Qualifications, What we're looking for, Who you are, Nice to have, Nilai plus, or a skills, experience or education heading), only phrases in those sections are read: the title line, the company introduction, the duties, the benefits and the location are left out. The heading must be a line of its own, as in "Preferred skills" above: a bullet such as "- Sertifikasi preferred: AWS" or "- Hands-on experience in testing:" is a requirement, not a heading. A section runs to the next heading. "Who you are", "What we're looking for" and "Kriteria" count as headings without a bullet after them, because OCR drops bullets. A posting with no requirement heading, or with only an optional one ("Nice to have"), is read whole. A requirement that wraps onto a second line does not end its section: a line is not a heading when the line before it ends in a comma, a slash or a joining word ("dan", "di", "or", "with"), or when only the bullet after it suggests a heading and it starts with a small letter. A wrapped line with a capital and no such ending before it can still be taken for a heading. Of the 30 labelled postings only en-03 and id-11 have such headings; the filter is meant for posts pasted by users, which often open with a company introduction |
| Repeats | A phrase found twice is kept once, with the higher confidence. It is a must-have when any of its places is. After normalisation, phrases that name the same skill become one requirement |
| Practice | `practice` is the first heading of a CV section about work, an internship or a project (Pengalaman, Pengalaman Kerja, Magang, Internship, Proyek, Projects, Portofolio and similar) that has at least one line under it, or `None`. Organisation and volunteer sections do not count. It becomes the fact `hasExperience(user)` |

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
| Unknown | Anything else keeps its text with `skill_id` `unknown`. `named` is `true` when the text is in `data/skills/tool-names.json`, or when the knowledge model marked it and it is written like a name (capitals inside a word, digits or "+" and "#" right after letters, a leading dot, or a short acronym, as in "FortiGate", "EC2" or "CCNA"). A named phrase is shown as an unknown requirement (PR-06) or matched by R9; the rest goes to `otherPhrases` | `None` |

Every mention keeps the `confidence`, `ocr_confidence` and `must_have` of its phrase; normalisation never drops a skill for a low confidence (PR-07). Mentions of the same skill become one, with the highest confidence and OCR confidence, `must_have` if any of them is, and the text of the most confident one. A dictionary or spelling match wins over an embedding match. Unknown mentions are merged only when their text is the same.

The skill names are embedded once, when `shared_index()` first runs at start-up (about 12 s with the model load). After that, a posting's phrases take about 0.1 to 0.2 s, because only the pieces that reach the embedding step are embedded, in one batch. `load_embedder()` in `app/perception/models.py` is the only place the embedding model is loaded, so the tests pass a fake embedder.

### Choosing the threshold

The threshold is set with `uv run python -m app.normalise.calibrate`, from `services/api`, on the hand-written phrases in `data/synonyms/calibration.json` (52 that should map to a skill and 30 that should stay unknown). None of them comes from `data/postings/`, which is kept for Evaluation 1. The command tries thresholds from 0.70 to 0.99 and keeps those that match no phrase to a wrong skill, because a wrong skill can say a requirement is met when it is not, while unknown is shown honestly. Of those, it takes the ones with the most correct answers, and their middle value.

Result with the real model: thresholds from 0.82 to 0.90 make no wrong match, so the threshold is 0.86. The whole list then scores 64 of 82: the spelling step corrects 14 typos, and only 2 of the 18 paraphrases that reach the embedding step pass the threshold. Calling everything unknown would score 30. One phrase gets a wrong skill before the embedding step: "Java Script" written as two words is read as Java. Single words are never embedded, because single unknown names landed on a wrong skill ("Express.js" → Vue, "Apps" → Android) and the only correct single-word case was a version number, which the lookup now handles. The model's similarities are spread widely: "Ruby on Rails" reaches 0.81 against Node.js, although Ruby is in the graph.

The posting models also return many duty phrases ("works closely with developers", "reviews"). They match no skill and are not names, so they go to `otherPhrases`. On the 30 development postings this left 0.77 ordinary phrases per posting among the requirements; a perfect CV used to be "Not certain yet" on 29 of the 30 because of them. The rule for `named` was chosen on those 30 postings. Counting every capitalised phrase as a name was tried too, and gave 2.8 to 6.8 ordinary phrases per posting.

## Knowledge

The rule engine is our own code in `services/api/app/knowledge/`: `graph.py` loads `data/skills/skills.json` and the soft skills in `data/skills/soft-skills.json`, `facts.py` builds the facts and runs forward chaining, and `chaining.py` runs backward chaining and writes the traces.

| Fact | Comes from |
|---|---|
| `has(user, s)` | A CV skill with confidence at or above `uncertainThreshold`, or derived by R1 |
| `possible(user, s)` | A CV skill below the threshold, or derived from one by R1. A skill that is `has` is never also `possible` |
| `mustHave(job, s)`, `preferred(job, s)` | A posting phrase, from its `must_have` |
| `unsureReq(job, s)` | A posting phrase whose OCR confidence is below the threshold |
| `known(s)` | `s` is in the skill graph or the soft-skill list |
| `named(user, n)` | A name `n` outside the graph is written in the CV with confidence at or above `uncertainThreshold`, as a whole word and ignoring case. "SuccessFactors" matches "SAP SuccessFactors" |
| `mentioned(user, n)` | The same with a confidence below the threshold, usually a tool named only in a work-experience sentence |
| `softSkill(s)` | `s` is in `data/skills/soft-skills.json`: teamwork, willingness to learn, communication, problem solving, adaptability, time management, leadership, attention to detail and critical thinking, with English and Indonesian names |
| `hasExperience(user)` | The CV has a work, internship or project section with at least one entry (`practice` above) |
| `implies`, `equivalent`, `prereq` | The links in the skill graph |

| Rule | First-order logic |
|---|---|
| R1 Implication | ∀x ∀s ∀t (has(x, s) ∧ implies(s, t) → has(x, t)) |
| R2 Coverage | ∀x ∀s (covered(x, s) ⇔ has(x, s) ∨ ∃t (has(x, t) ∧ equivalent(t, s))) |
| R3 Qualification | ∀x ∀j (qualifies(x, j) ⇔ ∀s (mustHave(j, s) → covered(x, s))) |
| R4 Missing | ∀x ∀j ∀s (mustHave(j, s) ∧ known(s) ∧ ¬covered(x, s) ∧ ¬uncertain(x, j, s) → missing(x, j, s)) |
| R5 Learnable | ∀x ∀s (learnable(x, s) ⇔ ∀p (prereq(p, s) → covered(x, p))) |
| R6 Uncertain | ∀x ∀j ∀s (mustHave(j, s) ∧ known(s) ∧ ¬covered(x, s) ∧ (possible(x, s) ∨ unsureReq(j, s)) → uncertain(x, j, s)) |
| R7 Unknown | ∀j ∀s (mustHave(j, s) ∧ ¬known(s) → unknown(j, s)) |
| R8 Soft skill from experience | ∀x ∀s (softSkill(s) ∧ hasExperience(x) → covered(x, s)) |
| R9 Match by name | ∀x ∀j ∀n (mustHave(j, n) ∧ ¬known(n) ∧ named(x, n) → covered(x, n)) and ∀x ∀n (¬known(n) ∧ mentioned(x, n) → possible(x, n)) |

- `forward_chain(facts)` applies R1 to `has` facts until nothing new appears, then to `possible` facts in the same way. A derived fact takes the confidence of the fact it came from and remembers it, so the trace can show the chain. A skill written in the CV keeps its own confidence even when another skill implies it.
- `explain(facts)` works backwards from each requirement: it tries to prove `covered` by R2 (the skill itself or an equivalent skill, taking the one with the highest confidence). If that fails, it tries R6 through `possible` (with R1 and R2 applied to it) or `unsureReq`. For a soft skill it then tries R8: with `hasExperience(user)` the skill is covered, with `softSkillConfidence` and the section heading in the explanation. If that fails too, R4 marks the skill missing by negation as failure; a missing soft skill's trace starts with the R8 step that failed and its explanation says to add a job, internship or project. A requirement not in the graph or the soft-skill list is tried with R9: a name listed in the CV covers it, a name only mentioned makes it uncertain (R9, then R6), and with neither it goes to R7. It is never missing. Preferred skills get the same steps with `preferred` in place of `mustHave`, but never count for the verdict.
- `qualifies(facts)` proves R3; `decide(skill_results)` gives the verdict from the table above, and `rulesUsed` is R3 plus every rule in the must-have traces.
- `learnable(facts, skill_id)` is R5, used by the search.

The 20 hand-made CV and posting pairs with known verdicts for Evaluation 2 are in `services/api/tests/knowledge/test_verdict_pairs.py`.

## Uncertainty

`pass_probability(skill_results, experience)` in `services/api/app/uncertainty/bayes.py` is our own code. The network has two parents, SkillsMet and ExpMatch, and one child, PassScreening.

- Each must-have skill is met with probability 1 − `requirementConfidence` × (1 − `confidence`), treating skills as extracted independently. An unknown skill uses the prior `unknownSkill` for `confidence`, because the report cannot say whether the user has it.
- SkillsMet has four levels. `number_met` gives the exact probability of meeting 0, 1, … n skills by adding one skill at a time, and `skills_met` adds up the counts that belong to each level. The shares that divide the levels are in `shared/bayes.json`. With no must-have skill the level is `all`.
- P(ExpMatch) is 1 or 0 from `experience.match`, or the prior in `shared/bayes.json` when `match` is `null`.
- P(PassScreening) is exact enumeration over the eight combinations of the parents with the table in `shared/bayes.json`. Loading a table that lacks a combination is an error.

With four required skills and matching experience, the table gives about 83% when all are matched, 71% when one is uncertain (read at 0.6), 68% when one is unknown, 53% when one is missing, 24% when two are and 8% when three or four are. The first version had one yes-or-no parent, MustHaveAll. With matching experience it always gave 10% when any skill was missing, and with all n skills matched it depended only on 0.9 to the power n, so the chance said more about the length of the job post than about the CV.

Correcting the experience calls the same function again with the new `experience`; the skills do not change.

## Search heuristic

Learning one skill can cover several requirements through `implies` and `equivalent`, so adding up the hours of every missing skill can overestimate the remaining cost. A* uses a shared cost instead:

h(n) = Σ over each target m still uncovered in n of the minimum, over each skill a that would cover m, of hours(a) ÷ k(a)

Here k(a) is the number of uncovered targets that `a` covers, and a skill that lists m as a prerequisite does not count as covering m, because m must already be covered before it can be learned (Oracle Database covers SQL but needs SQL first). Each skill's hours are split across the targets it covers, so h never exceeds the true cost, and learning `a` lowers h by at most hours(a), so h is also consistent. When no skill covers more than one target and there is no cheaper equivalent, h is the plain sum, which is 24 hours in the Junior Data Analyst example.

The code is in `services/api/app/search/`. `problem.py` defines the problem: a state is the set of skills the user has, an action learns one skill that R5 allows, and the result adds the skill and everything it implies. Only relevant skills are tried: those that cover a target or a prerequisite of a relevant skill, found to a fixed point; an optimal plan never needs any other skill. `astar.py` runs A* with a priority queue and a closed set. Ties on f go to the deeper state first, then to the target that comes first in the posting. When `nodesExpanded` reaches `searchNodeLimit`, the search starts again as greedy best-first search on h alone, with `algorithm` `greedy`, `optimal` `false` and a `path_not_optimal` warning. `suggest(facts)` takes the targets from `explain(facts)` and calls `plan_path`. `search(problem, algorithm)` also runs the two baselines of Evaluation 3 on the same problem: UCS orders the queue by the cost so far, and BFS (`breadth.py`) takes states first in, first out, so it finds the fewest steps and not always the fewest hours. All of them test the goal when a state leaves the queue and count nodes in the same way. The app always uses A*. The tests compare A* and UCS with a brute-force search over every set of skills on a small graph, and check that h is consistent on random problems from the real skill graph.

## Settings

| File | Values |
|---|---|
| `shared/config.json` | `uncertainThreshold`, `nameMatchConfidence`, `nameMentionConfidence`, `softSkillConfidence`, `minimumCvSkills`, `searchNodeLimit`, `sessionLifetimeMinutes`, `sessionSweepSeconds`, `ocrResizeFactor`, `perceptionCacheEntries`, `maxUploadMegabytes` |
| `shared/bayes.json` | The probability table for passing the screening, the levels of SkillsMet, and the priors for `expMatch` and `unknownSkill` |
| `shared/normalise.json` | `similarityThreshold` for embedding matches, and `minimumEmbeddingWords` |

The probabilities and the two priors of 0.5 are our own estimates, not learned from screening data.

## Fixtures

All people and companies in `shared/fixtures/` are invented. A CV, a posting and a report with the same file name belong together. The confidences are fixed examples, not model output.

| Case | Shows |
|---|---|
| `junior-data-analyst` | Not qualified; SQL, Pandas and Tableau missing; a 24-hour path |
| `backend-developer` | Qualified; Python derived from Django, SQL covered by PostgreSQL, a preferred skill missing |
| `junior-backend-docker` | Undetermined; Docker at 0.62, shown as uncertain; a 0.715 chance; a 10-hour Docker suggestion marked uncertain |

The fixture reports start from fixed confidences. With the real models and the skill-name search, the same CVs and postings give:

| Case, posting as text | Fixture verdict | With the real models |
|---|---|---|
| `junior-data-analyst` | Not qualified, 1 of 4 matched | Not qualified: the same four skills and the same 24-hour path, and nothing else. Only the Syarat section is read, and "Terbuka untuk lulusan baru" is made of ignored words |
| `backend-developer` | Qualified | Qualified: Python, SQL and Git matched, Docker preferred and missing. Only the Requirements and Nice to have sections are read, so the duty "Build and maintain APIs" and the title and company lines add nothing |
| `junior-backend-docker` | Not certain yet, Docker uncertain | Not certain yet, Docker uncertain, with the same 10-hour Docker suggestion |

The models mark some ordinary words as skills. Those that do not look like a name are listed under "Other text we read" and do not count; none is dropped without being shown (PR-07).

## Web app

The pages are in `apps/web/app/` and the components in `apps/web/components/`.

| Part | What it does |
|---|---|
| `components/match/match-provider.tsx` | Holds the CV, the job post, the report and the session ID for all pages, in memory only. Reloading the page clears them |
| `lib/api/client.ts` | The calls to the backend, and the message shown for each kind of failure |
| `lib/api/schema.ts` | Types generated from the backend's `/openapi.json` with `pnpm api:types` while the backend runs. Never edited by hand |
| `lib/report/summary.ts` | The words and numbers of the report: groups, verdict text, units and rounding |

- A new match deletes the session of the previous one. A report that arrives after Cancel is deleted at once and never shown.
- "Try another job" keeps the CV. "End session" clears everything in the browser and calls `DELETE /match/{id}`.
- A posting with no required skill is shown as "No required skills found", without a chance, although the rules call it `qualified` because no requirement is left open.

## Changing the report

Change `services/api/app/schemas.py` and `shared/schemas/match-report.schema.json` together, then update the fixtures. `services/api/tests/routes/test_schema.py` fails when they differ.
