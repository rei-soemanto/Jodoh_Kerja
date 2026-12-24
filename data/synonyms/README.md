# Synonym dictionary

Normalisation maps each skill phrase to a skill ID from [../skills/skills.json](../skills/skills.json). It looks phrases up among the skill names and aliases there, plus the extra phrases here. How it works, step by step, is in [docs/architecture.md](../../docs/architecture.md#normalisation).

## `indonesian.json`

| Field | Meaning |
|---|---|
| `skills` | For a skill ID, more ways of writing it: Indonesian wording ("basis data", "uji coba", "teknisi komputer") and common English variants not in the graph ("unit test", "github actions") |
| `ignoredWords` | Common Indonesian and English words. A phrase or piece made only of these and numbers is not a skill ("dengan", "pengalaman 3 tahun"), and they are trimmed from the edges of a piece ("seperti Grafana" → "Grafana") |

The phrases were written by hand from common Indonesian IT job wording, checked against the requirement lines of the Handayani (2026) dataset the skill graph came from. None was copied from `data/postings/`, which is kept for Evaluation 1. A phrase is matched ignoring case and hyphens, so write it in lowercase.

Rules, checked by `services/api/tests/normalise/test_lexicon.py`:

- Every key is a skill ID in the graph.
- A phrase is never already a name or alias in the graph, and never listed twice.
- No phrase belongs to two skills. The app refuses to start if one does.

Some broad words are mapped on purpose because a posting usually means them that way: "database" and "basis data" → `sql`, "jaringan" → `computer-networking`, "firewall" → `cybersecurity`. "security" and "keamanan" alone are left out, because they are too broad.

## `calibration.json`

82 hand-written phrases with the skill they should map to, or `unknown`: 52 typos, paraphrases and names of graph and soft skills, and 30 tools, fields and places that are not in the graph. They are used only to choose `similarityThreshold` in [shared/normalise.json](../../shared/normalise.json):

```bash
cd services/api
uv run python -m app.normalise.calibrate
```

The command prints the closest skill and the similarity for every phrase that reaches the embedding step, then the accuracy and the number of wrong matches for each threshold, and the threshold it recommends.
