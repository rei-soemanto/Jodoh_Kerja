# Labelled postings

42 real IT job postings with gold skill labels: 30 for development, 15 in English and 15 in Indonesian, and 12 kept apart for a final test (see [Holdout postings](#holdout-postings)). Evaluation 1 compares the skills Jodoh Kerja extracts from the 30 with these labels, and Evaluation 5 compares the 15 Indonesian ones as text and as images made from the same text (see [../flyers/README.md](../flyers/README.md)).

## Fields

One file per posting, `<id>.json`:

| Field | Meaning |
|---|---|
| `id` | `en-01` to `en-15` and `id-01` to `id-15`; `en-h01` to `en-h06` and `id-h01` to `id-h06` in `holdout/` |
| `lang` | `en` or `id`, the main language of the posting |
| `source` | The public page the text was copied from |
| `text` | The posting: the job title on the first line, the company on the second, then the body |
| `tokens` | The text split by the tokenizer below |
| `labels` | One label per token: `B-SKILL`, `I-SKILL` or `O` |
| `mustHave` | Skill IDs from [../skills/skills.json](../skills/skills.json) that the posting requires |
| `preferred` | Skill IDs the posting only prefers. A skill that is both required and preferred is in `mustHave` only |
| `unknown` | Labelled skill phrases that match no skill in the graph. Jodoh Kerja should show them as unknown, or match them by name, never as missing |

The tokenizer is the regular expression `[A-Za-z0-9]+(?:[.'][A-Za-z0-9]+)*[+#]*|[^\sA-Za-z0-9]`. It keeps `Node.js`, `C++`, `C#` and `We're` whole and makes every other symbol its own token, so `CI/CD` is three tokens labelled `B-SKILL I-SKILL I-SKILL`.

`services/api/tests/knowledge/test_postings.py` checks the fields, that the tokens come from the text, that the labels are valid BIO, that every skill ID is in the graph, that no posting holds an email, phone number or link, and that the flyer index matches the Indonesian texts.

## How the postings were chosen

The 30 development postings come from public job pages on [Kalibrr](https://www.kalibrr.id), collected in December 2026. Its `robots.txt` allows job pages. JobStreet was not used because its `robots.txt` disallows them.

1. Search Kalibrr for 21 IT roles, in English (software engineer, QA, network engineer, data analyst and others) and in Indonesian (staf IT, teknisi jaringan, teknisi komputer, admin IT, pengembang aplikasi, staff programmer).
2. Keep postings in the "IT and Software" function whose text is at least 400 characters, and only one posting per company.
3. Take the newest posting per role in turn until there are 15 per language. The language is decided by counting common English and Indonesian function words.
4. Turn the HTML into plain text with `- ` bullets, remove invisible characters, and replace typographic dashes and quotes with plain ones. Emails, links and phone numbers would be removed; none were present.

The texts belong to the employers who posted them. They are copied here unchanged apart from step 4, only to evaluate Jodoh Kerja, and each keeps its source link. A posting is removed on request.

## Labelling rules

1. Label named technologies and learnable technical skills: languages, frameworks, databases, tools, platforms, methods (Agile, Scrum, UAT) and technical fields (networking, cybersecurity, IT support).
2. Use the shortest span that names the skill: `Git` in "Git version control", `Linux` in "Linux administration". A longer name is kept when it is the skill itself: "User Acceptance Testing", "Microsoft SQL Server".
3. Do not label soft skills, degrees, job titles, human languages, company names or industries, or generic words such as "software", "system" or "data". The title and company lines are never labelled.
4. Once a phrase is labelled in a posting, every occurrence of it in that posting is labelled, in the duties as well as the requirements. A general word used in passing ("run all testing phases", "network devices") is not labelled.
5. Each span is given one skill ID when a person who knows the field would say the graph skill covers it ("RESTful API" → `rest-api`, "Tableu" → `tableau`, "LAN/WAN" → `computer-networking`, "firewall" → `cybersecurity`). Otherwise it has no ID and goes into `unknown` ("Tailwind CSS", "Grafana", "MikroTik").
6. A certification is labelled as the skill it certifies ("CCNP" → `cisco-networking`).
7. Alternatives joined by "or", "/" or "such as" are all required.
8. A skill is preferred when its sentence or section says so: "is a plus", "preferred", "nice to have", "advantage", "nilai plus", "nilai tambah", "diutamakan".
9. A skill the employer says it will teach is not a requirement and is not labelled (id-02 lists what its trainee programme teaches).

## Numbers

| | Tokens | Skill spans | Must-have IDs | Preferred IDs | Unknown phrases | Postings with no must-have ID |
|---|---|---|---|---|---|---|
| English | 4954 | 256 | 77 | 1 | 77 | 1 (en-04, a product manager role) |
| Indonesian | 3881 | 246 | 68 | 5 | 67 | 4 (id-02, id-11, id-14, id-15) |
| Holdout, English | 1332 | 108 | 51 | 0 | 40 | 0 |
| Holdout, Indonesian | 1349 | 105 | 35 | 5 | 31 | 0 |

When the skill graph grew from 44 to 74 skills, the labelled phrases that now have a skill moved from `unknown` to `mustHave` or `preferred` by the rules above. "Web development" in id-03 also got its label.

## Holdout postings

`holdout/` has 6 English and 6 Indonesian postings, collected and labelled in the same way before the noise filter, rule R9 and the graded chance were written. They answer one question: does the app also work on posts nobody tuned it on? They were run once, after the code was finished. The result is in [docs/eval/results.md](../../docs/eval/results.md). It showed one bug, a wrapped line taken for a heading in id-h06, which was fixed afterwards, so id-h06 no longer counts as unseen. Nothing else was changed because of the result.

What limits this test:

- The same person collected, labelled and tuned, so it is not a blind test.
- All 12 also come from Kalibrr's "IT and Software" function, so they say little about other job sites or fields.
- id-h03 to id-h06 are different jobs from employers that already have a development posting, because too few new employers had Indonesian IT posts.
- When the graph grew, unknown phrases that equal a new skill's name or alias were given its ID by a script. No other label changed.
- 12 postings are few, so one posting moves the averages a lot.

If the code is ever tuned on these postings, they stop being a holdout and new ones are needed.

## Checking a sample

One person labelled all 42 postings. A second person should check a sample, for example three postings per language, and record the disagreements. To read a posting with its labels:

```bash
cd services/api
uv run python -c "import json,sys; p=json.load(open('../../data/postings/'+sys.argv[1]+'.json',encoding='utf-8')); [print(l, t) for t,l in zip(p['tokens'],p['labels']) if l!='O']; print(p['mustHave'], p['preferred'], p['unknown'])" id-03
```
