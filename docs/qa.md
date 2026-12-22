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
| Backend tests | `uv run pytest` | 434 passed |
| Evaluation lint and tests | `cd eval && uv run ruff check && uv run ruff format --check && uv run pytest` | Pass, 20 passed |
| CI on the pull request | `web` and `api` jobs | Must be green before merging |

## The three examples, end to end

Run with the real models: the backend with `uv run uvicorn app.main:app`, the web app with `pnpm build && pnpm start`, and a browser script that uploads each fixture CV as a PDF and each posting as text and as an image.

| Case | Posting as text | Posting as image | As the proposal expects |
|---|---|---|---|
| Junior Data Analyst | Not qualified: Python matched; SQL, pandas and Tableau missing; 24-hour path; chance 10% | The same verdict, path and chance; four ordinary words shown as unknown | Yes |
| Backend Developer | Not certain yet: Python through Django, SQL through PostgreSQL, Git matched; REST API uncertain; Docker shown as nice to have | The same | Python and SQL are derived as the proposal shows. REST API is uncertain because the CV names it only in a sentence |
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

## Known limits

- The models still mark some ordinary words as skills ("Terbuka", "Jakarta", "Build"). Each one is shown as unknown and never counts against the user, because no phrase is dropped without being shown.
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
