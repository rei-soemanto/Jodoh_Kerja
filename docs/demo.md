# Demo script

A running order and talking points for the final demo. It uses only the invented CVs and postings in `shared/fixtures/`, never a real CV. The minutes add up to about 12; cut part 6 or shorten part 5 if the slot is shorter.

## Before the demo

1. Start the backend once on a good connection the day before, so the models are in the Hugging Face cache: `cd services/api && uv run uvicorn app.main:app`. On the day, start it again at least two minutes early. Loading the models takes about a minute, and `http://localhost:8000/health` answers when it is ready.
2. Start the web app: `cd apps/web && pnpm build && pnpm start` (or `pnpm dev`). Open `http://localhost:3000`.
3. Keep the three fixture CVs and postings open in a text editor, ready to paste:

| Case | CV | Posting |
|---|---|---|
| A, not qualified | `shared/fixtures/cvs/junior-data-analyst.txt` | `shared/fixtures/postings/junior-data-analyst.txt` |
| B, not certain yet | `shared/fixtures/cvs/junior-backend-docker.txt` | `shared/fixtures/postings/junior-backend-docker.txt` |
| C, derived skills | `shared/fixtures/cvs/backend-developer.txt` | `shared/fixtures/postings/backend-developer.txt` |

4. Run case A once before the audience arrives. The first match after start-up is the slowest; later ones take a few seconds.
5. If the backend fails during the demo, the landing page has a sample result that needs no backend, and `docs/design/app/` has screenshots of every page.

## 1. The problem (1 minute)

- Indonesian job seekers send CVs without knowing which requirement they miss. A plain match score does not tell them what to fix.
- Jodoh Kerja reads a CV and a job post, decides with logic rules whether every requirement is met, estimates the chance of passing the first screening, and suggests the cheapest skills to learn next. Every answer shows the reason behind it.
- It is for job seekers only. It never ranks or filters candidates for a company. CVs stay in memory and are deleted when the session ends.

## 2. Case A: the rule traces (3 minutes)

Paste case A on the upload page (CV as text, job post as text) and press Match. While the progress page runs, say what each step is: reading the CV, reading the posting, matching, the chance, the suggestions.

On the report:

- The verdict is "Not qualified yet": Python is matched, and SQL, pandas and Tableau are missing.
- Open the trace under Python: R2 Coverage, because Python is written in the CV.
- Open the trace under SQL: R4 Missing. The system tried to prove SQL is covered by R2 (the skill itself or an equivalent one), failed, and concluded it is missing by negation as failure. This is backward chaining from the requirement down to the facts.
- Nothing else from the post shows up. It has requirement headings, so only the Syarat section is read: the duties under "Tugas" add nothing, and "Terbuka untuk lulusan baru" is made of everyday words that are never skills. A requirement that is not in the knowledge graph, such as "Kubernetes", would be shown as unknown, never as missing (R7).

The eight rules, if asked: R1 Implication (Django implies Python), R2 Coverage, R3 Qualification, R4 Missing, R5 Learnable (prerequisites first), R6 Uncertain, R7 Unknown, R8 Soft skill from experience (a job, internship or project in the CV shows teamwork, willingness to learn and the other soft skills). They are first-order logic over facts like `has(user, s)` and `mustHave(job, s)`; forward chaining applies R1 until nothing new appears, and backward chaining proves each requirement.

## 3. Case A: the learning suggestions and A* (3 minutes)

- The suggestions are SQL (11 hours), pandas (6 hours) and Tableau (7 hours): 24 hours in total. Each step shows its hours, the requirement it covers and the rule that allows it (R5: every prerequisite is already covered).
- The search problem: a state is the set of skills the user has, an action learns one skill whose prerequisites are covered, the cost is the study hours, and the goal is a state that covers every missing must-have skill.
- The heuristic is a shared cost. For each uncovered target, take the cheapest skill that would cover it, but split that skill's hours across all the targets it covers. A skill that covers two targets counts half its hours for each.
- Why split: one skill can cover several requirements through `implies` and `equivalent`. Adding up the full hours of every missing skill would count that skill twice and overestimate the cost, which can make A* return a worse path. With the split, h never exceeds the true cost (admissible) and drops by at most the hours of the skill just learned (consistent).
- In case A no skill covers two targets, so h equals the plain sum, 24 hours, which is the true cost. A* walks straight to the goal and expands only 3 states.

## 4. Case B: uncertainty and the chance (2 minutes)

Press "Try another job". The upload page keeps the CV, so replace both the CV text and the job post with case B.

- The verdict is "Not certain yet". Python and SQL are matched: they are listed under KEAHLIAN, the skills heading, so the system reads them at 0.9. Docker is uncertain: it appears only in a work-experience sentence, so it is read at 0.6, below the threshold of 0.7. Its trace ends in R6 Uncertain.
- The chance meter shows about 34%, with the numbers it came from.
- The Bayesian network has two parents, MustHaveAll and ExpMatch, and one child, PassScreening. P(MustHaveAll) is the product of how sure the system is about each must-have skill: 0.9 × 0.9 × 0.6 = 0.486. Experience matches (1 year asked, 1 year found), so P(ExpMatch) = 1, and P(Pass) = 0.486 × 0.60 + 0.514 × 0.10 = 0.343.
- If Docker were written under KEAHLIAN too, it would be read at 0.9 and P(Pass) would be about 0.46. The uncertain skill alone costs about 0.12. That is the point to make: uncertain skills lower the chance instead of being counted as matched or thrown away, and the user can see what to fix.
- Docker is in the suggestions (10 hours) and marked so the user can skip it if they already know Docker and only need to write it clearly in the CV.
- Press "Edit experience" and answer "Not yet". The chance drops to about 19% at once (0.486 × 0.35 + 0.514 × 0.03 = 0.186): the same network, run again with ExpMatch = 0. The skills do not change.
- Point to the note under the meter: the estimate is a practice guide, not a prediction of the company's decision. The table values are our own estimates, not learned from screening data.

## 5. Case C and an image posting (1 minute, optional)

- Case C: the CV says Django and PostgreSQL, the job asks for Python and SQL. Python is matched through R1 (Django implies Python) and SQL through R2 (PostgreSQL is equivalent for the SQL requirement). Open both traces.
- The verdict is "Qualified". Docker is missing, but it is under "Nice to have", so it does not block the verdict. The post's duty "Build and maintain APIs", its title and its company line add nothing: when a post has requirement headings, only those sections are read.
- Soft skills, if asked: add "- Mampu bekerja sama dalam tim" under Requirements. Teamwork is matched by R8, because the CV has a PENGALAMAN section. Remove that section from the CV and Teamwork turns missing, with a tip to add a job, internship or project.
- To show OCR, upload a posting image instead of text. A word read below the OCR threshold, and not in the CV, becomes uncertain instead of missing.

## 6. Evaluation results (2 minutes)

Show `docs/eval/results.md` and the charts in `docs/eval/`.

- Rules (Evaluation 2): all 44 rule and pair tests pass, including the 20 hand-made CV and posting pairs with known verdicts.
- Search (Evaluation 3): on 50 random problems A* finds the same study hours as uniform-cost search every time and expands fewer states every time: 8,366 states in total against 48,501. networkx and a brute-force search agree with the hours. This is the evidence that the heuristic is admissible in practice, not only on paper.
- Probability (Evaluation 4): on 10 cases our network gives exactly the same numbers as a hand calculation and as pgmpy.
- OCR (Evaluation 5): reading the 15 Indonesian postings from images lowers F1 from 0.883 to 0.838, a drop of 0.045, within the 0.10 allowed.
- Extraction (Evaluation 1), said plainly: Indonesian F1 is 0.883 against 0.881 for the keyword baseline, so the target is met; English is 0.876 against 0.891, two wrong skills short. The labelled skills are mostly written with their usual names, which suits a keyword match. Our method wins where the text is messy, such as a misspelt "Tableu", and loses where a phrase like "user interfaces" sounds like a skill the label does not count. The first run, before the skill-name search, was far lower in Indonesian (0.779), which is how we found the gap.
- NERSkill.Id, 2,000 outside Indonesian sentences: below the baseline (overlapping spans 0.510 against 0.546). Jodoh Kerja finds almost twice as many of the real skills (recall 0.77 against 0.41) but also tags many words that are not skills; the keyword match is precise but only knows our 44 skills. In the app those extra words show as unknown, never as missing.

## End

Press "End session". The CV, the post and the report are deleted from the browser and from the backend.

## Questions to expect

| Question | Short answer |
|---|---|
| Is any of the AI a library? | No. Rules, forward and backward chaining, the Bayesian network, A*, UCS and BFS are our own code. pgmpy and networkx run only in `eval/` to check our answers. Pretrained models only read text: extraction, OCR and embeddings |
| Why not an LLM? | The project rules out LLMs and paid APIs. Every verdict must come from rules that can be shown step by step, and the whole app runs on a laptop for free |
| Where do the study hours come from? | Each skill in `data/skills/skills.json` has the hours of a public course, with its link |
| Where do the probabilities come from? | `shared/bayes.json`. They are our own estimates; the proposal leaves them to the team. Evaluation 4 checks that the code computes the network correctly, not that the numbers predict hiring |
| What happens to my CV? | It stays in memory, is never written to a database or a log, and is deleted when you end the session or after 30 minutes |
| What if a skill is not in the graph? | It is shown as unknown, never as missing (R7) |
