# Design: Tenun

The design system for Jodoh Kerja, and a clickable prototype of every screen. The frontend is built from these tokens and components.

## What is here

| Path | What it is |
|---|---|
| `prototype/index.html` | Home, the landing page |
| `prototype/upload.html` | Upload: the CV and the job post on one screen |
| `prototype/processing.html` | Processing: the five steps while the match runs |
| `prototype/report.html` | Report: the verdict, the skills and their rule traces, the learning suggestions, the probability and the experience |
| `prototype/how-it-works.html` | How it works: the five steps, and which ones are our own code |
| `prototype/privacy.html` | Privacy: what is processed, where, for how long, and what never happens |
| `prototype/components.html` | Every component in every state |
| `prototype/tokens.css` | The tokens: colour, type, spacing, radius, motion |
| `prototype/base.css`, `prototype/site.css` | Base rules and the component styles |
| `screens/` | Full-page screenshots of each prototype screen at 1440 px and 390 px wide |
| `app/` | Full-page screenshots of the finished app at the same widths, with the invented sample |

Open `prototype/index.html` in a browser; every page links to the next one in the flow. The prototype uses the invented sample from `shared/fixtures/` (the Junior Data Analyst posting and its report, with the posting text shown in English), so every number on the screens comes from a fixture, `shared/config.json`, `shared/bayes.json` or `data/skills/skills.json`.

## Why an HTML prototype and not a Figma file

The plan asked for a Figma file. The prototype is in HTML and CSS instead, for three reasons:

- The tokens in `tokens.css` are the same CSS variables the frontend will put in `apps/web/app/globals.css`, so there is nothing to copy by hand and nothing to drift.
- Every screen can be opened, clicked and checked at any width, including the open and closed rule traces and the two posting input modes.
- Anyone can review it from the repository without a Figma account.

## The idea

A patient mentor who shows their working. Off-white cloth, dark ink, one indigo from tenun ikat, and a thread that ties things together:

- In the home page hero, a thread runs from Python in the CV to the Python requirement. SQL, Pandas and Tableau hang loose: they are what is missing.
- On the report, a thread runs down the left of every rule trace.
- The learning suggestions are a thread with a knot for every skill, in the order A* found.

The home page opens on a deep indigo field with the match drawn on it. The privacy band at the end of the page uses the same field. Everything else stays calm on paper, with indigo only for actions, links and the thread.

## Changes from the draft

| Draft | Now | Why |
|---|---|---|
| Hex values | OKLCH values, same hues | Even steps in lightness, easier to check contrast |
| One accent, no dark surface besides toasts | Two field tokens, `surface-field` and `surface-field-2`, plus ink and borders for text on them | The home page needs one bold moment to be eye catching; it is the same indigo, made deeper |
| Display size 48 px | A fluid display scale up to 84 px for the home page, and a separate, smaller app scale for the working screens | Big type carries the landing page; the app screens stay compact |
| Badges with `radius-sm` | Pill badges | Badges read as marks next to square skill rows and buttons |
| Weights 400, 500, 600 and 700 | 400 and 700 only, JetBrains Mono 400 | Fewer font files; the contrast between weights is clearer |
| Report in one column, at most 960 px | Main column (verdict, skills, learning suggestions) with a side column (probability, experience) at 1200 px; one column on phones in the same order | The numbers sit next to the reasons on a laptop; on a phone it still reads top to bottom |
| Spacing up to 80 px | Spacing up to 144 px for sections of the home page and the document pages | Room between sections on the landing page |
| Mobile below 1024 px | Mobile below 960 px, phone layout below 640 px | Matches the breakpoints in `base.css` |
| UI text in Indonesian | UI text in English: Matched, Missing, Uncertain, Unknown; Qualified, Not qualified yet, Not certain yet | Team decision; CVs and job posts can still be in Indonesian or English |
| Footer with the course line and a code link | Footer with the wordmark and links to How it works and Privacy | Keeps the product page about the job seeker |
| CV by PDF only | The CV can be pasted as text too, with the same switch as the job post | Scanned PDFs have no text to read, and the warning tells the user to paste it |
| Report title from the job post | "Match result", with the first line of the job post or the image name below it | The job title is not extracted, so the page does not guess one |
| `prototype/components.html` linked in the footer | No components page in the app | It is a reference for building, not a page for job seekers |

Dark mode is not designed yet. The draft dark values stay in `DESIGN.md` until it is.

## Tokens

### Colour

| Token | Value | Use |
|---|---|---|
| `surface-page` | `oklch(96.8% 0.009 85)` | Page background |
| `surface-card` | `oklch(99.3% 0.005 85)` | Cards, inputs |
| `surface-subtle` | `oklch(93.6% 0.013 85)` | Quiet bands, notes, the segmented control |
| `surface-sunken` | `oklch(89.8% 0.018 85)` | The probability track |
| `surface-inverse` | `oklch(23% 0.014 272)` | Toasts |
| `surface-field` | `oklch(29% 0.105 266)` | The indigo field: home page hero and privacy band |
| `surface-field-2` | `oklch(34% 0.115 266)` | Hover on the field |
| `surface-accent` | `oklch(41% 0.14 266)` | Primary button, the thread |
| `surface-accent-hover` | `oklch(34% 0.115 266)` | Primary button hover |
| `surface-accent-subtle` | `oklch(93% 0.02 268)` | Dragging state, text button hover |
| `ink-primary` | `oklch(23% 0.014 272)` | Headings and body |
| `ink-secondary` | `oklch(42% 0.017 272)` | Supporting text |
| `ink-tertiary` | `oklch(50.5% 0.016 272)` | Captions and labels |
| `ink-on-field` | `oklch(96.8% 0.009 85)` | Text on the field |
| `ink-on-field-2` | `oklch(85% 0.035 266)` | Supporting text on the field |
| `ink-matched`, `ink-missing`, `ink-uncertain`, `ink-unknown` | see `tokens.css` | Status words and icons |
| `status-*-bg`, `status-*-fill` | see `tokens.css` | Badge and banner backgrounds, knots and pins |
| `border-default`, `border-strong`, `border-focus` | see `tokens.css` | Hairlines, input and quiet button outlines, the focus ring |
| `border-on-field`, `border-focus-on-field` | see `tokens.css` | The same on the field |

Contrast, measured from the OKLCH values: body ink on the page 15.4:1, secondary ink 7.7:1, tertiary ink 5.4:1, white on the accent 8.9:1, ink on the field 13.1:1, supporting ink on the field 9.1:1. Each status word on its badge background is between 5.5:1 and 7.0:1.

### Type

| Role | Font | Size |
|---|---|---|
| Display (home page hero) | Plus Jakarta Sans 700 | 44 to 84 px, fluid |
| Section head (home page) | Plus Jakarta Sans 700 | 32 to 56 px, fluid |
| Document title (How it works, Privacy) | Plus Jakarta Sans 700 | 36 to 60 px, fluid |
| App title | Plus Jakarta Sans 700 | 26 to 32 px |
| App section head | Plus Jakarta Sans 700 | 22 px |
| Big number (probability) | Plus Jakarta Sans 700 | 36 to 44 px |
| Body | Plus Jakarta Sans 400 | 16 px |
| Small, captions | Plus Jakarta Sans 400 | 14 and 13 px |
| Rule traces, study hours | JetBrains Mono 400 | 13 to 14 px |

Numbers use tabular figures.

### Spacing, radius, motion

- Spacing: 2, 4, 8, 12, 16, 24, 40, 64, 96, 144 px. Sections on the home page are 120 to 176 px apart on desktop and shrink on smaller screens.
- Radius: 4 px small, 8 px for buttons and inputs, 12 px for cards and drop zones, pill for badges and knots.
- Shadows: only the menu panel and the toast.
- Motion: colour and a 1 px press on buttons, 120 to 220 ms, and the spinning loader. All of it stops under `prefers-reduced-motion`.

## Components

`components.html` shows each of these in all its states.

| Component | States shown |
|---|---|
| Button: primary, quiet, text | Normal, hover, focus, pressed, disabled, busy |
| Status badge | Matched, Missing, Uncertain, Unknown; always an icon and a word |
| Verdict banner | Qualified, Not qualified yet, Not certain yet |
| Skill row with rule trace | Closed and open; a plain sentence first, then the formal steps, each with its rule |
| Learning suggestions | Done, normal and uncertain knots; "Not certain, skip it if you know it" |
| Drop zone | Empty, dragging, error, file chosen |
| Text input | Normal, disabled |
| Alert | Uncertain reading, unreadable posting, too few skills in the CV |
| Toast | After the session ends |
| Progress steps (on `processing.html`) | Done, running, waiting |
| Probability meter (on `report.html`) | The percent, the track, both parent values, the table row used, and the guide note |

## Answers to the open questions in the draft

- **Logo.** A wordmark: two knots joined by a thread, then "Jodoh Kerja". It reads as tying two things together, not as a heart.
- **Home page illustration.** None. The hero shows the product itself: the match of a real (invented) CV and posting, drawn as threads, labelled for screen readers.
- **How much rule trace to show.** The plain sentence and the formal steps together, closed by default. On the report, the first missing skill is open so the reader sees what a trace looks like.
- **Prerequisites in the learning suggestions.** Every skill the user has to learn is a knot, prerequisites included, in the order A* found. The caption says prerequisites are counted. A skill the user already has is shown as a filled knot on the home page to show where the path starts.

## Words

UI text is in English, short and kind. "Not qualified yet", never "failed" or "rejected". Every screen says what happened and one thing to do. The probability always carries the note "This estimate is a practice guide, not a prediction of the company’s decision." Skill names stay as the industry writes them (Python, SQL, Docker).

## Credits

- Icons: [Lucide](https://lucide.dev), ISC licence, copyright Lucide contributors.
- Fonts: Plus Jakarta Sans and JetBrains Mono, SIL Open Font Licence, from Google Fonts.
