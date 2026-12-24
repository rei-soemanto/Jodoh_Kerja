# Jodoh Kerja

An explainable CV-to-job matcher for Indonesian job seekers. Add a CV (PDF or text) and a job posting (text or an image flyer). Jodoh Kerja says whether you meet the requirements and why, estimates your chance of passing the first screening, and plans the shortest path of skills to learn. Every result comes with the rules that produced it.

Built for the Artificial Intelligence course at Universitas Ciputra Surabaya. Supports SDG 8 (decent work) and SDG 4 (quality education).

## How it works

| Step | Technique |
|---|---|
| Read the CV and the posting | pdfplumber, EasyOCR for images, Hugging Face token classification models |
| Map phrases to skills | Synonym dictionary and sentence-embedding similarity over a skill knowledge graph |
| Decide and explain | First-order logic rules with forward and backward chaining |
| Estimate the chance of passing screening | A Bayesian network with exact inference |
| Plan what to learn | A* search over sets of skills, compared with UCS and BFS |

The reasoning (rules, Bayesian network, search) is the team's own code. Pretrained models are used only to read text.

## Repository layout

| Path | What | Tooling |
|---|---|---|
| `apps/web` | Next.js frontend | pnpm, Vitest, Playwright |
| `services/api` | FastAPI backend: perception, normalisation, knowledge, uncertainty, search | uv, Python 3.12, pytest |
| `data` | Skill knowledge graph and labelled postings | — |
| `shared` | API contract (JSON Schema), settings, test fixtures | — |
| `eval` | Evaluation scripts | uv, Python 3.12 |
| `docs` | Architecture, design system and screen prototype, evaluation results, report material | — |

## Prerequisites

- Node 22.12+ and pnpm
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 itself)
- About 3 GB of free RAM and 2 GB of disk for the models, downloaded on the first backend run

## Setup and run

```bash
cd services/api
uv sync
uv run uvicorn app.main:app --reload     # http://localhost:8000/health

cd apps/web
pnpm install
pnpm dev                                 # http://localhost:3000
```

## Checks

The web and backend checks run on every pull request. Run them locally before you open one:

```bash
cd apps/web
pnpm lint && pnpm typecheck && pnpm test && pnpm build
pnpm exec playwright install chromium     # once, for the browser tests
pnpm test:e2e                             # the whole flow in a browser, with sample answers

cd services/api
uv run ruff check && uv run ruff format --check && uv run pytest

cd eval
uv run ruff check && uv run ruff format --check && uv run pytest
```

## Never commit

Model weights, the Hugging Face cache, real CVs, flyer images, uploaded files and `.env` files.

## Features

| Feature | Status |
|---|---|
| Repository and CI | Done |
| Reading CVs and postings (PDF, OCR, skill extraction) | Done |
| Skill knowledge graph | Done |
| Labelled postings for evaluation | Done |
| Skill normalisation | Done |
| Design system and screen designs | Done |
| Rule engine with explanations | Done |
| Chance of passing screening | Done |
| Learning suggestions with A* | Done |
| Upload and report pages | Done |
| Evaluation | Done |
| Final checks before the code freeze | Done |
| Demo script | Done |
| Soft skills and requirement sections | Done |
| Matching skills by name, and a chance in four levels | Done |

## Progress so far

- The repository, the starting web page, the backend health check and the automatic checks on every pull request are in place.
- The match report format is fixed, with invented example CVs, postings and reports. See [docs/architecture.md](docs/architecture.md).
- The report has no clarifying question: an uncertain skill is shown with its confidence and the rules behind it.
- The report gives learning suggestions: the skills to learn next, in the order A* finds, each with its study hours.
- The backend reads skills and years of experience from a CV (PDF or text) and from a posting (text or image), with a confidence for every skill and a mark for skills the posting only prefers.
- The skill knowledge graph has 74 IT skills chosen from Indonesian IT job advertisements and a public list of tools in demand, each with Indonesian and English names, the study hours of a public course with its link, and the links between skills. See [data/skills/README.md](data/skills/README.md).
- 30 real IT job postings, 15 in English and 15 in Indonesian, are labelled with the skills they ask for, and a script turns the Indonesian ones into image flyers, for measuring how well skills are read. See [data/postings/README.md](data/postings/README.md).
- Skill phrases in English and Indonesian are mapped to skills in the graph through the skill names, an Indonesian synonym dictionary, typo correction and sentence-embedding similarity; anything else is kept as unknown when it looks like the name of a tool, and listed as other text when it does not. See [data/synonyms/README.md](data/synonyms/README.md).
- The design system is set: colours, type, spacing and every component in every state, with a clickable prototype of the landing, upload, progress, report, how-it-works and privacy screens at desktop and phone sizes. See [docs/design/README.md](docs/design/README.md).
- The rule engine decides whether a CV meets every requirement of a posting with first-order logic rules, forward and backward chaining, and explains each skill as matched, missing, uncertain or unknown with the chain of rules behind it.
- A small Bayesian network estimates the chance of passing the first CV screening from how many of the required skills are met, how sure the system is about each, and whether the experience matches, showing the numbers it came from.
- A* search suggests which skills to learn next, in the order with the fewest study hours, with the prerequisites, the requirement each skill covers and the rules behind it; a skill the system is unsure about is marked so the user can skip it.
- The backend answers a match request with the full report, lets the user correct whether their experience matches, and keeps each match only in memory until the user ends it or it expires.
- A benchmark runs A*, uniform-cost search and breadth-first search on 50 random learning problems: A* always finds the same study hours as uniform-cost search and expands fewer states. See [eval/README.md](eval/README.md).
- The evaluation scripts are ready: skill extraction against a keyword baseline, the effect of reading a posting from an image, and the chance of passing checked by hand and with pgmpy. See [eval/README.md](eval/README.md).
- The web app has its pages: a landing page with a sample result, upload (PDF, image or pasted text), progress, the report with the reason behind every skill, how it works and privacy, for laptops and phones.
- The pages and the backend work together: the progress page follows the step the backend is on, a damaged file gets a clear message, and ended sessions are removed on their own. See [docs/architecture.md](docs/architecture.md).
- Skill reading also searches the text for every known skill name, which finds the skills the models miss in Indonesian CVs and postings.
- The five evaluations ran on the final code: the rules pass every test and all 20 known verdicts, A* matches uniform-cost search on study hours and expands fewer states on all 50 problems, the chance of passing matches a hand calculation and pgmpy exactly, and reading a posting from an image costs 0.05 F1. Skill extraction beats the keyword baseline on the Indonesian postings, falls three wrong skills short on the English ones, and on the outside NERSkill.Id dataset finds almost twice as many skills but with many more wrong ones, so its F1 is lower. See [docs/eval/results.md](docs/eval/results.md).
- A final check ran every automatic check and the three example matches end to end with the real models, as text and as images, and fixed what it found: short skill names such as Go, and "Nice to have" sections in image postings. See [docs/qa.md](docs/qa.md).
- A demo script walks through the three examples: the rule traces, the learning suggestions and the A* heuristic, how an uncertain skill lowers the chance of passing, and the evaluation results. See [docs/demo.md](docs/demo.md).
- Soft skills such as teamwork, communication and willingness to learn count as shown when the CV lists work, an internship or a project, by a new rule R8; without one they are missing, with a tip on how to show them. Web development is now a skill in the graph, and a job post with requirement headings is read only in those sections, so the company introduction, the duties and the benefits no longer add requirements. See [data/skills/README.md](data/skills/README.md).
- Job posts the system was not tuned on now get useful results. Ordinary words in a post no longer count as required skills, a tool outside the skill graph is matched when the CV names it, and the chance of passing moves with the number of skills met instead of staying near the same value. Twelve new job posts, kept apart and run once at the end, measure how well this holds. See [docs/eval/results.md](docs/eval/results.md).

## Contributors

| Name | What they built |
|---|---|
| Rei Putra Soemanto | Set up the repository, the starting web page, the backend health check and the automatic checks that run on every pull request; defined the match report format and wrote the example CVs, postings and reports; built the reading of CVs and postings: PDF text, OCR for posting images, skill extraction with three pretrained models, years of experience and the cache; built the skill knowledge graph of 74 IT skills with course-based study hours; collected and labelled 42 real job postings in English and Indonesian, with a script that turns the Indonesian ones into image flyers; built skill normalisation with an Indonesian synonym dictionary, typo correction and a sentence-embedding match with a calibrated threshold; designed the look of Jodoh Kerja, with its colours, type and components, and a clickable prototype of every screen; built the rule engine that decides whether a CV meets a posting and explains every skill with its chain of rules; built the Bayesian network that estimates the chance of passing the first screening from how many of the required skills are met; built the A* search that suggests what to learn next with the fewest study hours; built the match endpoints, which turn an uploaded CV and posting into a full report, take the user's experience correction and keep each session only in memory until it ends; built uniform-cost and breadth-first search and the benchmark that compares them with A*; wrote the evaluation scripts for skill extraction, image reading and the chance of passing; built the web pages, where a job seeker adds a CV and a job post, sees the verdict with the reason for every skill, the learning suggestions and the chance of passing, corrects their experience and ends the session; connected the pages to the backend, with live progress and clear messages for files that cannot be read; added a skill-name search next to the models, so skills in Indonesian text are not missed; ran the five evaluations and wrote up the results against the targets; checked the whole app end to end before the code freeze and fixed what the checks found; wrote the demo script; made soft skills such as teamwork and willingness to learn count as shown when the CV lists work, an internship or a project, added web development to the skill graph, and made the reading of a job post keep only its requirement sections; made ordinary words in a job post stop counting as requirements, and tools outside the skill graph match when the CV names them; tested the app on 12 job posts kept apart from the tuning |
