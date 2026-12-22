# Final QA checklist

The checks run before the code freeze, and what they found. Run them again after any change to `main`.

## Automatic checks

| Check | Command | Result |
|---|---|---|
| Web lint | `cd apps/web && pnpm lint` | Pass |
| Web types | `pnpm typecheck` | Pass |
| Web unit tests | `pnpm test` | 47 passed |
| Web build | `pnpm build` | Pass, 7 routes |
| Web end-to-end tests | `pnpm test:e2e` | 14 passed, on desktop and phone sizes |
| Backend lint and format | `cd services/api && uv run ruff check && uv run ruff format --check` | Pass |
| Backend tests | `uv run pytest` | 454 passed |
| Evaluation lint and tests | `cd eval && uv run ruff check && uv run ruff format --check && uv run pytest` | Pass, 22 passed |
| CI on the pull request | `web` and `api` jobs | Must be green before merging |

## The three examples, end to end

Run with the real models: the backend with `uv run uvicorn app.main:app`, the web app with `pnpm build && pnpm start`, and a browser script that uploads each fixture CV as a PDF and each posting as text and as an image.

| Case | Posting as text | Posting as image | As the proposal expects |
|---|---|---|---|
| Junior Data Analyst | Not qualified: Python matched; SQL, pandas and Tableau missing; 24-hour path; chance 10% | The same verdict, path and chance; "membuat dashboard" from a requirement line shown as unknown | Yes |
| Backend Developer | Qualified: Python through Django, SQL through PostgreSQL, Git matched; Docker shown as nice to have and missing | The same, with a note that part of the image was hard to read | Yes. The duty "Build and maintain APIs" is not read, because only the requirement sections are |
| Junior Backend with Docker | Not certain yet: Docker uncertain, 10-hour Docker suggestion marked so the user can skip it | The same, with a note that part of the image was hard to read | Yes |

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
| The posting model tagged "sama" inside "bekerja sama", so teamwork came out as the unknown "sama" | A whole skill name replaces model pieces inside it. "framework", "hal", "baru", "lulusan" and "terbuka" are ignored words |

## Known limits

- The models still mark some phrases as skills ("membuat dashboard" in an image posting). Each one is shown as unknown and never counts against the user, because no phrase is dropped without being shown.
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
