# Posting flyers

Evaluation 5 measures how much reading a posting from an image costs. It needs the 15 Indonesian postings in [../postings/](../postings/) as images that hold exactly the same text, so `make_flyers.py` lays each text out as a PNG flyer: the job title and company in a header band, then the body, wrapped to a 1080-pixel width with Pillow's built-in font.

The images are git-ignored. Recreate them with:

```bash
cd services/api
uv run python ../../data/flyers/make_flyers.py
```

The script writes `id-01.png` to `id-15.png` here and rewrites `flyers.csv`, which is committed:

| Column | Meaning |
|---|---|
| `posting` | The posting ID |
| `image` | The image file name |
| `width`, `height` | The image size in pixels |
| `textSha256` | SHA-256 of the posting text the image was made from |

`services/api/tests/knowledge/test_postings.py` fails when a posting text changes and `flyers.csv` was not made again. The script stops with an error if the font has no glyph for a character in a text, so no character is ever drawn as a box.
