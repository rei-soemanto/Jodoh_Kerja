# Labelled postings

30 real IT job postings, 15 in English and 15 in Indonesian, with gold skill labels. Evaluation 1 compares the skills Jodoh Kerja extracts from them with these labels, and Evaluation 5 compares the 15 Indonesian ones as text and as images made from the same text (see [../flyers/README.md](../flyers/README.md)).

## Fields

One file per posting, `<id>.json`:

| Field | Meaning |
|---|---|
| `id` | `en-01` to `en-15` and `id-01` to `id-15` |
| `lang` | `en` or `id`, the main language of the posting |
| `source` | The public page the text was copied from |
| `text` | The posting: the job title on the first line, the company on the second, then the body |
| `tokens` | The text split by the tokenizer below |
| `labels` | One label per token: `B-SKILL`, `I-SKILL` or `O` |
| `mustHave` | Skill IDs from [../skills/skills.json](../skills/skills.json) that the posting requires |
| `preferred` | Skill IDs the posting only prefers. A skill that is both required and preferred is in `mustHave` only |
| `unknown` | Labelled skill phrases that match no skill in the graph. Jodoh Kerja should show them as unknown, never as missing |

The tokenizer is the regular expression `[A-Za-z0-9]+(?:[.'][A-Za-z0-9]+)*[+#]*|[^\sA-Za-z0-9]`. It keeps `Node.js`, `C++`, `C#` and `We're` whole and makes every other symbol its own token, so `CI/CD` is three tokens labelled `B-SKILL I-SKILL I-SKILL`.

`services/api/tests/knowledge/test_postings.py` checks the fields, that the tokens come from the text, that the labels are valid BIO, that every skill ID is in the graph, that no posting holds an email, phone number or link, and that the flyer index matches the Indonesian texts.

## How the postings were chosen

All 30 come from public job pages on [Kalibrr](https://www.kalibrr.id), collected in December 2026. Its `robots.txt` allows job pages. JobStreet was not used because its `robots.txt` disallows them.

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
5. Each span is given one skill ID when a person who knows the field would say the graph skill covers it ("RESTful API" → `rest-api`, "Tableu" → `tableau`, "LAN/WAN" → `computer-networking`, "firewall" → `cybersecurity`). Otherwise it has no ID and goes into `unknown` ("Kubernetes", "Jira", "Windows Server").
6. A certification is labelled as the skill it certifies ("CCNP" → `cisco-networking`).
7. Alternatives joined by "or", "/" or "such as" are all required.
8. A skill is preferred when its sentence or section says so: "is a plus", "preferred", "nice to have", "advantage", "nilai plus", "nilai tambah", "diutamakan".
9. A skill the employer says it will teach is not a requirement and is not labelled (id-02 lists what its trainee programme teaches).

## Numbers

| | Tokens | Skill spans | Must-have IDs | Preferred IDs | Unknown phrases | Postings with no must-have ID |
|---|---|---|---|---|---|---|
| English | 4954 | 256 | 53 | 0 | 105 | 1 (en-04, a product manager role) |
| Indonesian | 3881 | 245 | 46 | 3 | 92 | 4 (id-02, id-11, id-14, id-15) |

## Checking a sample

One person labelled all 30 postings. A second person should check a sample, for example three postings per language, and record the disagreements. To read a posting with its labels:

```bash
cd services/api
uv run python -c "import json,sys; p=json.load(open('../../data/postings/'+sys.argv[1]+'.json',encoding='utf-8')); [print(l, t) for t,l in zip(p['tokens'],p['labels']) if l!='O']; print(p['mustHave'], p['preferred'], p['unknown'])" id-03
```
