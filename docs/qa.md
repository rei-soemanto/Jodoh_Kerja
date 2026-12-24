# Final QA checklist

The checks run before the code freeze, and what they found. Run them again after any change to `main`.

## Automatic checks

| Check | Command | Result |
|---|---|---|
| Web lint | `cd apps/web && pnpm lint` | Pass |
| Web types | `pnpm typecheck` | Pass |
| Web unit tests | `pnpm test` | 51 passed |
| Web build | `pnpm build` | Pass, 7 routes |
| Web end-to-end tests | `pnpm test:e2e` | 14 passed, on desktop and phone sizes |
| Backend lint and format | `cd services/api && uv run ruff check && uv run ruff format --check` | Pass |
| Backend tests | `uv run pytest` | 526 passed |
| Evaluation lint and tests | `cd eval && uv run ruff check && uv run ruff format --check && uv run pytest` | Pass, 29 passed |
| CI on the pull request | `web` and `api` jobs | Must be green before merging |

## The three examples, end to end

Run with the real models: the backend with `uv run uvicorn app.main:app`, the web app with `pnpm build && pnpm start`, and a browser script that uploads each fixture CV as a PDF and each posting as text and as an image.

| Case | Posting as text | Posting as image | As the proposal expects |
|---|---|---|---|
| Junior Data Analyst | Not qualified: Python matched; SQL, pandas and Tableau missing; 24-hour path; chance 8% | The same verdict, path and chance; "membuat dashboard" is listed under "Other text we read" | Yes |
| Backend Developer | Qualified: Python through Django, SQL through PostgreSQL, Git matched; Docker shown as nice to have and missing; chance 83% | The same, with a note that part of the image was hard to read | Yes. The duty "Build and maintain APIs" is not read, because only the requirement sections are |
| Junior Backend with Docker | Not certain yet: Docker uncertain, 10-hour Docker suggestion marked so the user can skip it; chance 72% | The same | Yes |

Four more invented pairs in other roles were matched as text and as images, and the text results of three were opened in a browser on laptop and phone sizes:

| Pair | Posting as text | Posting as image |
|---|---|---|
| DevOps engineer, English | Not certain yet, 69%: PagerDuty is only in a job sentence of the CV. Grafana is matched by name | The same, 70% |
| IT support, Indonesian | Not certain yet, 42%: MikroTik is unknown and the experience is shorter than asked | The same, 43% |
| UI/UX designer, English | Qualified, 77%: Adobe XD is matched by name | The same, 79%, with a note that part of the image was hard to read |
| BI analyst, Indonesian | Not qualified, 31%: Power BI and Python are missing | Not certain yet, 51%: the line with Power BI and Python was hard to read, so both are uncertain instead of missing |

| Error case | Result |
|---|---|
| A damaged image | The upload page says the file could not be opened and how to fix it. The browser logs the 415 response; nothing else |
| A PDF with no text | The report opens with "This PDF has no text in it" and asks the user to paste the CV |
| End session | The browser clears the CV, the post and the report, and the backend deletes the session (covered by the end-to-end tests) |

No errors in the browser console during the runs. The server log holds only the libraries' warnings at start-up and one line per request.

## Found and fixed during QA

| Problem | Fix |
|---|---|
| Short skill names such as "Go" were never found by the skill-name search, so a posting asking for "Python/Bash/Go" lost Go | Names of one or two letters are searched as written in the skill graph, not joined to another word by a hyphen |
| OCR drops bullets, so "Nice to have" in an image posting no longer started a section and a preferred skill became required | A line that is only a section name ("Nice to have", "Nilai plus", "Requirements", "Syarat") starts a section |
| Section headings in image postings ("Tugas", "Syarat") came out as unknown skills | Heading words are in the ignored words of `data/synonyms/indonesian.json` |
| A CV with Web Development under its skills came out with Web Development unknown | Web development is a skill in the graph, implied by React, Vue, Next.js, Node.js, Laravel, Django and Spring Boot |
| "Collaborative" and "Learning" in a posting were unknown | Soft skills are in `data/skills/soft-skills.json`, and R8 covers them when the CV lists work, an internship or a project |
| The company introduction, the duties and the benefits of a posting added requirements (Kubernetes, "Build", "Jakarta") | When a posting has requirement headings, only those sections are read |
| The bullet "- Sertifikasi preferred: AWS" was taken for a heading, so only the lines after it were read (id-06) | A section starts only at a heading line of its own, never at a bullet |
| MySQL under KEAHLIAN came out uncertain: the CV model tagged it at 0.55, which replaced the 0.9 of the skill-name search | When the model and the skill-name search mark the same name, the higher confidence is kept |
| A CV with every skill was still "Not certain yet" on 29 of the 30 postings, because ordinary words such as "kebutuhan" became required skills | A phrase outside the graph is a requirement only when it looks like the name of a tool or skill. The rest is listed under "Other text we read" and does not count |
| The chance stayed near 42% whatever the CV, and unknown skills did not change it | The chance uses four levels (all, most, some or few skills met) and counts an unknown skill at 0.5 |
| A tool outside the graph was unknown even when the CV listed it | Rule R9 matches it by name, and the graph grew from 44 to 74 skills |
| In an image posting with "Who you are" and "Nice to have", only the optional skills were read, because OCR drops the bullets | "Who you are", "What we're looking for" and "Kriteria" are headings without a bullet, and a posting whose only known section is optional is read whole |
| A requirement that wrapped onto a short second line ended the requirements section, so the skills after it were lost (id-h06) | A line is not a heading when it starts with a small letter and only a bullet follows it, or when the line before it is unfinished ("dan", "di", a comma) |
| The posting model tagged "sama" inside "bekerja sama", so teamwork came out as the unknown "sama" | A whole skill name replaces model pieces inside it. "framework", "hal", "baru", "lulusan" and "terbuka" are ignored words |

## Known limits

- A few ordinary phrases still pass as tool names, less than one per posting on average. Each is shown as unknown and lowers the chance a little.
- Some real skills written as plain words ("software development lifecycle", "observability") or named like one ("Playwright", "Insomnia") are not recognised as names. Most are listed under "Other text we read"; none of them counts.
- A requirement that wraps onto a short second line starting with a capital can still end the requirements section early, unless the line before it ends in a comma or a joining word.
- "Java Script" written as two words is read as Java.
- A CV that is a scanned PDF gives a report with every skill missing, with the warning at the top. The user has to paste the text.
- Skill extraction is below the keyword baseline on the English postings and on NERSkill.Id, where the models tag many words that are not skills. See [eval/results.md](eval/results.md).

## Repository contents

| Check | Result |
|---|---|
| No local-only files tracked (`AGENTS.md`, `CLAUDE.md`, `DESIGN.md`, `PRODUCT.md`, `owners.txt`, `schedule.txt`, `plan/`, `graphify-out/`, `.mcp.json`, `.claude/`) | Pass. `apps/web/AGENTS.md` is the Next.js file and is meant to be tracked |
| No model weights or caches (`.safetensors`, `.bin`, `.pt`, `.onnx`, the Hugging Face and EasyOCR caches) | Pass |
| No real CV, no flyer image, no `.env` | Pass. The only CVs are the three invented fixtures; `data/flyers/` holds only the script, its README and the list of images |
| No secret in tracked files | Pass. `.env.example` has an empty `HF_TOKEN` |
| No CV text, name or email in logs | Pass. The backend has no logging of its own; uvicorn logs the method and path of each request |
| Largest tracked file | A 300 KB screenshot in `docs/design/app/` |

## Code freeze

After the last pull request is merged, `main` takes only fixes for blockers. The freeze is a GitHub setting on the `main` branch rule ("Lock branch", or a required review that only the maintainer gives), set by the maintainer.
