# Docling check: benchmark kit and baselines

Evidence for phase 01 of [the docling plan](../../plans/2026-12-08-docling-engine/plan.md), following [notes.md#benchmark-kit](../../plans/2026-12-08-docling-engine/notes.md#benchmark-kit). Run by the coding agent on 2026-12-08. Later phase 01 tasks add their results here.

## Setup

| | |
| --- | --- |
| Machine | AMD Ryzen 9 8945HS (16 threads), 78 GB RAM, NVIDIA GeForce RTX 3060 12 GB, driver 610.43.03, Linux |
| scanscribe | `974583e` (same package code as `main`), `uv sync --locked --extra gpu`, then `--extra cpu` |
| Engine | `paddlepaddle-gpu` 3.3.1 / `paddlepaddle` 3.3.1, `paddleocr` 3.7.0, Python 3.12.12 |
| Options | defaults: `--lang en`, `--dpi 200`, `--columns 1` |

The GPU was otherwise idle (26 MiB in use) during every run.

## The self-made set

[make_pages.py](make_pages.py) renders 12 self-made pages (1,291 words) and their ground truth. Nothing in them comes from a book.

| Pages | Language | Layout | Structure it tests |
| --- | --- | --- | --- |
| 1, 2 | en, es | one column | page header, level 1 and 2 headings, paragraphs, footnote, page footer |
| 3, 4 | en, es | two equal columns | reading order across columns |
| 5, 6 | en, es | two uneven columns (60/40, 40/60) | reading order, footnote under columns |
| 7, 8 | en, es | table | 5 × 4 table with a header row, caption |
| 9, 10 | en, es | equations | three display equations each, drawn in Unicode, truth in LaTeX |
| 11, 12 | en, es | phone screenshot, 1080 × 2340 | large-type paragraphs, no header or footer |

Letter pages are 1275 × 1650 pixels (150 DPI). [set/pages.pdf](set/pages.pdf) holds the same 12 pages as an image-only PDF, and [set/truth.json](set/truth.json) is their ground truth in the export's block shape (notes.md#d2). Both are committed. The PNGs are not, since the generator reproduces them byte for byte:

```bash
uv run python docs/demos/2026-12-08-docling-check/make_pages.py /tmp/selfmade
cmp /tmp/selfmade/pages.pdf docs/demos/2026-12-08-docling-check/set/pages.pdf
```

Running it twice gave identical bytes for every file. Pages 5, 7 and 10 were checked by eye against `truth.json`. Both the PDF and the PNG folder open with scanscribe's `open_source` as 12 pages.

## Scorer and measurement

- [score.py](score.py) scores page-marked text (WER, CER, inserted words, repeated lines) or the JSON export (R16 structure scores) against `truth.json`. It prints counts only.
- [check_score.py](check_score.py) checks it: perfect outputs in both formats score perfect, and outputs with known errors (a deleted, a changed and an added word, a tripled line, a missing page, swapped paragraphs, a wrong heading level, a wrong table cell, a merged footnote, a lost equation, a truncated page) give exactly the expected counts. Result: 26 of 26 checks pass.
- [measure.py](measure.py) wraps a run and reports wall time, cold load, warm pages/s and peak RAM and VRAM, from the `Processing page N...` progress lines.

```bash
uv run python docs/demos/2026-12-08-docling-check/check_score.py docs/demos/2026-12-08-docling-check/set/truth.json
uv run python docs/demos/2026-12-08-docling-check/measure.py -- .venv/bin/scanscribe /tmp/selfmade -o out.txt
uv run python docs/demos/2026-12-08-docling-check/score.py text docs/demos/2026-12-08-docling-check/set/truth.json out.txt
```

## Task 2.4: measure.py against the 2026-11-16 timing

The 14 colour pages of [2026-11-16-ocr-check/make_pages.py](../2026-11-16-ocr-check/make_pages.py), Paddle on the GPU, run twice:

| Run | Wall s | 2026-11-16 | Difference | Cold load s | Warm pages/s | Peak RAM GiB | Peak VRAM GiB | Words correct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6.6 | 5.7 | +16% | 3.6 | 5.70 | 2.08 | 1.02 | 868 / 868 |
| 2 | 4.6 | 5.7 | −19% | 1.9 | 5.89 | 1.80 | 1.02 | 868 / 868 |

Both runs are within 20% of the 2026-11-16 figure. The 9-page English chapter comparison (14.4 s) is **not run yet**: that chapter isn't on this machine.

## Task 2.5: Paddle baselines

Today's code with each Paddle extra, default options, on the PNG folder and on `pages.pdf`. The outputs are in [baseline/](baseline/), named `paddle-<extra>-<folder|pdf>.txt`; later phases diff against them byte for byte (R1).

| Extra | Input | Device | Wall s | Cold load s | Warm pages/s | Peak RAM GiB | Peak VRAM GiB | WER | CER | Inserted words |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gpu` | folder | `gpu:0` | 6.3 | 2.1 | 3.12 | 2.02 | 2.31 | 30.21% | 26.16% | 12.78% |
| `gpu` | PDF | `gpu:0` | 7.4 | 2.0 | 2.37 | 1.88 | 3.85 | 30.52% | 26.20% | 12.81% |
| `cpu` | folder | `cpu` | 227.0 | 1.5 | 0.05 | 2.47 | 0.00 | 30.21% | 26.16% | 12.78% |
| `cpu` | PDF | `cpu` | 320.2 | 1.5 | 0.04 | 3.83 | 0.00 | 30.52% | 26.20% | 12.81% |

- **GPU and CPU agree:** on this set the `gpu` and `cpu` outputs are byte-identical, for both inputs. The baselines are still kept per extra, because the two builds differed on the 2026-11-16 real chapters.
- **Folder and PDF differ in 4 lines**, because the PDF is rendered again at 200 DPI.
- **Where Paddle loses words:** pages 1, 2 and 7 to 12 read with 0% WER. Every error is on the two-column pages 3 to 6 (54% to 79% WER per page), where one-column reading interleaves the lines of both columns. This is the problem the plan's Why describes.
- Cold load is measured to page 1's progress line, so any set-up Paddle does on its first page counts toward the warm part of the run.
