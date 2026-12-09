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

Letter pages are 1275 × 1650 pixels (150 DPI). [set/pages.pdf](set/pages.pdf) holds the same 12 pages as an image-only PDF, and [set/truth.json](set/truth.json) is their ground truth in the export's block shape (notes.md#d2). The 12 PNGs `set/page01.png` to `set/page12.png` are committed with them (1 MB in
all, self-made), so R1's baselines don't depend on the fonts of the machine that regenerates them.
The generator still reproduces every file byte for byte:

```bash
uv run python docs/demos/2026-12-08-docling-check/make_pages.py /tmp/selfmade
for f in /tmp/selfmade/*; do cmp "$f" "docs/demos/2026-12-08-docling-check/set/$(basename "$f")"; done
```

Running it twice gave identical bytes for every file. Pages 5, 7 and 10 were checked by eye against `truth.json`. Both the PDF and the PNG folder open with scanscribe's `open_source` as 12 pages.

## Scorer and measurement

- [score.py](score.py) scores page-marked text (WER, CER, inserted words, looping pages) or the JSON export (R16 structure scores, truncated and undecodable pages) against `truth.json`. It prints counts only.
  - Inserted words (R15) are output words with no counterpart in the page's truth, counted one for one, plus every word on an extra page: an invented word that replaces a real one counts, a moved word doesn't.
  - A page loops (R20) when a line, or a run of 3 to 20 words, repeats more than twice in a row, so a loop inside one paragraph line is caught.
  - Equations are matched by their words, like headings, not just counted.
- [check_score.py](check_score.py) checks it: perfect outputs in both formats score perfect, and outputs with known errors give exactly the expected counts. The errors are a deleted, a changed and an added word, a tripled line, a missing page, moved paragraphs, a sentence looping inside a paragraph, a duplicated and an extra page, swapped paragraphs, a wrong heading level, a wrong table cell, a merged footnote, an equation and a paragraph swapping kinds, two footnotes sharing words, a truncated and an undecodable page. Result: 41 of 41 checks pass.
- [measure.py](measure.py) wraps a run and reports its exit code, wall time, cold load, warm pages/s and peak RAM and VRAM, from the `Processing page N...` progress lines. A failed run shows no rates.

```bash
uv run python docs/demos/2026-12-08-docling-check/check_score.py docs/demos/2026-12-08-docling-check/set/truth.json
uv run python docs/demos/2026-12-08-docling-check/measure.py -- .venv/bin/scanscribe docs/demos/2026-12-08-docling-check/set -o out.txt
uv run python docs/demos/2026-12-08-docling-check/score.py text docs/demos/2026-12-08-docling-check/set/truth.json out.txt
```

## Task 2.4: measure.py against the 2026-11-16 timing

The 14 colour pages of [2026-11-16-ocr-check/make_pages.py](../2026-11-16-ocr-check/make_pages.py), Paddle on the GPU, run twice:

| Run | Wall s | 2026-11-16 | Difference | Cold load s | Warm pages/s | Peak RAM GiB | Peak VRAM GiB | Words correct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6.6 | 5.7 | +16% | 3.6 | 4.67 | 2.08 | 1.02 | 868 / 868 |
| 2 | 4.6 | 5.7 | −19% | 1.9 | 5.19 | 1.80 | 1.02 | 868 / 868 |

Both runs are within 20% of the 2026-11-16 figure. The 9-page English chapter comparison (14.4 s) moves to phase 04: that chapter isn't on this machine.

## Task 2.5: Paddle baselines

Today's code with each Paddle extra, default options, on the PNG folder and on `pages.pdf`. The outputs are in [baseline/](baseline/), named `paddle-<extra>-<folder|pdf>.txt`; later phases diff against them byte for byte (R1).

| Extra | Input | Device | Wall s | Cold load s | Warm pages/s | Peak RAM GiB | Peak VRAM GiB | WER | CER | Inserted words |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gpu` | folder | `gpu:0` | 6.3 | 2.1 | 2.86 | 2.02 | 2.31 | 30.21% | 26.16% | 0.00% |
| `gpu` | PDF | `gpu:0` | 7.4 | 2.0 | 2.22 | 1.88 | 3.85 | 30.52% | 26.20% | 0.23% |
| `cpu` | folder | `cpu` | 227.0 | 1.5 | 0.05 | 2.47 | 0.00 | 30.21% | 26.16% | 0.00% |
| `cpu` | PDF | `cpu` | 320.2 | 1.5 | 0.04 | 3.83 | 0.00 | 30.52% | 26.20% | 0.23% |

- **GPU and CPU agree:** on this set the `gpu` and `cpu` outputs are byte-identical, for both inputs. The baselines are still kept per extra, because the two builds differed on the 2026-11-16 real chapters.
- **Folder and PDF differ in 4 lines**, because the PDF is rendered again at 200 DPI.
- **Where Paddle loses words:** pages 1, 2 and 7 to 12 read with 0% WER. Every error is on the two-column pages 3 to 6 (54% to 79% WER per page), where one-column reading interleaves the lines of both columns. This is the problem the plan's Why describes.
- Cold load is measured to page 1's progress line, so any set-up Paddle does on its first page counts toward the warm part of the run.
- Warm pages/s in this table and in task 2.4's are N pages over (wall − cold load), recomputed from the recorded wall and cold-load times when `measure.py` adopted that definition (design review round 3, F61). The first runs used pages 2 to N from page 2's line.

## Task 3.1: the model, run through Transformers

[prototype.py](prototype.py) runs the model at the pinned revision (`5c755096…`) the way D4 describes: scanscribe's `open_source` (check-first, 200 DPI), the density router, greedy generation capped at 8,192 new tokens, and `docling-core`'s `DocLangDocDeserializer`. It writes the frozen text and JSON shapes and prints scanscribe's progress lines, so `measure.py` times it. It ran in a throwaway environment (Python 3.12.12, `torch` 2.15.0 with CUDA 13.2, `transformers` 5.27.0, `docling-core` 2.110.0, scanscribe's base install), never in `uv.lock`.

**GPU only.** Docling is GPU-only by the owner's choice (plan D8, R22), so there is no CPU run. A CPU run started before that decision was stopped and its partial numbers are not reported.

### Accuracy on the self-made set (GPU)

| Run | WER | CER | Inserted words | Looping pages | Reading order (two-column) | Headings | Table cells | Footnote words | Equations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Docling, PNG folder | 0.39% | 0.08% | 5 of 1,292 (0.39%) | 0 | 4 / 4 | 14 / 14 | 40 / 40 | 38 / 38 | 6 / 6 |
| Docling, PDF | 0.46% | 0.09% | 6 of 1,292 (0.46%) | 0 | 4 / 4 | 14 / 14 | 40 / 40 | 38 / 38 | 6 / 6 |
| Paddle baseline, PNG folder | 30.21% | 26.16% | 0 of 1,291 (0.00%) | 0 | - | - | - | - | - |

- **Text:** 4 or 5 substituted words and 1 inserted word in 1,291. Every two-column page is in the right order, where Paddle reads across the columns.
- **Inserted words:** scored after the phase 01 implementation review (F86), each substituted word now counts as invented, so Docling's rate is 0.39% (folder) and 0.46% (PDF), within R15's 0.5% but with little headroom. Paddle's words are all real but out of order, so its rate is 0%; the first scorer counted its reordering as 12.78%.
- **Structure:** tables, footnotes (none merged into the body) and equations (LaTeX) are all right.
- **Headings:** all 14 come out as headings, but every one as `section_header` level 1, so only 8 of 14 match the truth's level. R16 now scores headings by kind, since scanscribe doesn't invent levels (R8; owner's choice, 2026-12-08). Page headers and footers come through, in Docling's furniture layer.
- **Truncation:** no page reached the cap; the densest page used 269 new tokens of 8,192.
- **Routes:** the density router sent all 12 self-made pages to the coarse route, so every batch of 4 was full. Dense real pages may take the fine route and split a batch in two, which would lower the rate; phase 04 records the routes on the local chapter.

### Speed and memory (GPU, PNG folder, 12 pages)

| Batch | Wall s | Cold load s | Pages/s after load | Peak RAM GiB | Peak VRAM GiB | Output vs batch 1 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 38.6 | 4.8 | 0.36 | 2.30 | 1.95 | - |
| 2 | 26.1 | 4.7 | 0.56 | 2.49 | 2.60 | identical |
| 4 | 20.1 | 4.8 | 0.78 | 2.81 | 4.29 | identical |

- Pages/s after load is 12 pages over (wall − cold load), the warm rate `measure.py` now reports; with batches the progress lines arrive in groups.
- Generation runs at about 80 tokens/s, 1.7 to 3.2 s per page; it is 30 of the 39 seconds at batch 1. The rest is load, rendering and the router's extra vision pass per page.
- **R17's warm rate (≥ 0.5 pages/s) fails at batch 1 (0.36)** and passes at batch 2 (0.56) and 4 (0.78). Batch 4 gives 2.2× the warm rate at 4.3 GB of VRAM, which meets D6's bar for adopting batching (≥ 1.5× within R17's 8 GB). The owner adopted batches of 4 (plan D6, 2026-12-08).
- Cold load (4.8 s) and VRAM (≤ 4.3 GB) are well within R17's 60 s and 8 GB.
- **Worst case (D6):** a page forced to run to the cap (`--force-cap`) took **88.7 s** on the GPU for 8,192 tokens. Its cut-off output didn't decode (`Invalid DocLang XML`), so the page came out `truncated` with no blocks, and the run went on: the R11 fallback works.
- **Worst case in a batch of 4 (D6):** 4 pages, all forced to the cap in one batch, took **105.4 s** to generate (111.5 s wall, 2.64 GB peak VRAM, `gpu:0`); all 4 came out `truncated` and the run went on. A batch with one runaway page therefore costs about as long as that page alone, and VRAM stays far within R17's 8 GB.
- **Local chapter:** not on this machine. By the owner's choice, phase 01 measures R17 on the self-made set and the local-chapter checks move to phase 04.

## Task 3.2: Docling's own converter

`docling` 2.157.0 ships the `granite_docling_v2_500m` VLM preset (the model card's note that it doesn't is out of date). Run on `pages.pdf` in its own environment:

```bash
docling convert set/pages.pdf --pipeline vlm --vlm-model granite_docling_v2_500m --device cuda --to json --output out/
python converter.py out/pages.json 12 --text conv.txt --json conv.json
```

It loaded `revision=main`, which resolved to the same commit we pin. [converter.py](converter.py) maps its items to blocks exactly as `prototype.py` does.

| Path | WER | Reading order | Headings | Table cells | Footnote words | Equations | Wall s (12 pages, with load) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Converter, PDF | 0.46% | 4 / 4 | 14 / 14 | 40 / 40 | 38 / 38 | 6 / 6 | 30.1 |
| Prototype, PDF | 0.46% | 4 / 4 | 14 / 14 | 40 / 40 | 38 / 38 | 6 / 6 | 38.8 |

The two text outputs are byte-identical. The converter is not better by D4's threshold (1 pp WER or 5 pp on an R16 measure), so D4 stands: calling the model per page keeps check-first, progress and cancellation. The converter's exit printed a harmless `AttributeError` from its own `__del__`.

## Task 3.3: offline operation

| Case | Command | Result |
| --- | --- | --- |
| Cached model, `HF_HUB_OFFLINE=1`, network cut (`unshare -rn`) | `prototype.py set/pages.pdf --device cuda` | exit 0; output byte-identical to the online run (R12) |
| Cached model, network cut, `HF_HUB_OFFLINE` unset | same, one page | exit 0: with a commit-pinned revision, Transformers falls back to the cache |
| Empty cache (`HF_HOME` empty), `HF_HUB_OFFLINE=1` | same, one page | exit 1, `OSError: We couldn't connect to 'https://huggingface.co' to load the files, and couldn't find them in the cached files.` Phase 02 maps this to R21's one line |

## Phase 02 task 5.1: real-model tests and Paddle unchanged

**Model tests** ([tests/test_model.py](../../../tests/test_model.py), marked `model`, skipped unless `SCANSCRIBE_MODEL_TESTS=1`): in a `uv sync --locked --extra docling` environment on `gpu:0` (RTX 3060 12 GB), with the model in the Hugging Face cache, all 3 pass in 20 s.

| Test | Pages | Result |
| --- | --- | --- |
| Text through `extract` and `export_document` | `page01.png`, `page03.png` | both pages read, unflagged, ≤ 2% of truth words missing |
| Token cap lowered to 24 | same | both pages `truncated`, the run goes on (R11) |
| CLI with `HF_HUB_OFFLINE=1` under `unshare -rn` (no network) | same | exit 0, empty stdout, 2 pages written (R12) |

```bash
UV_PROJECT_ENVIRONMENT=<env> uv sync --locked --extra docling
SCANSCRIBE_MODEL_TESTS=1 <env>/bin/python -m pytest tests/test_model.py
```

**Paddle unchanged (R1):** today's code, each extra in its own environment, on `set/` and `set/pages.pdf`, compared with `cmp` against the phase 01 baselines.

| Extra | Device | Folder | PDF |
| --- | --- | --- | --- |
| `gpu` | `gpu:0` | byte-identical | byte-identical |
| `cpu` | `cpu` | byte-identical | byte-identical |

## Phase 02 task 1.1: the `licenses` job on PR #20

CI run on commit `d3937ca`: every job passed except `licenses` and `links` (and so `ci-ok`).

- **`licenses` failed** on licenses outside the allowlist, all brought in by the `docling` extra:
  - 8 `nvidia-*` packages (`cublas`, `cuda-cccl`, `cuda-nvrtc`, `cufile`, `cusolver`, `cusparse`, `nvjitlink`, `nvtx`): `LicenseRef-NVIDIA-Proprietary`;
  - `torch` 2.15.0: `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib` (`BSL-1.0` and the LLVM exception aren't allowlisted);
  - `regex`: `Apache-2.0 AND CNRI-Python`.
  - No vulnerable package at severity high or above.
  - The owner decides the allowlist (issue #1) before this merges.
- **`links` failed** on one link inside a verbatim reviewer report, `docs/reviews/2026-12-08-docling-engine/raw/impl-review-phase-01-round-01-contract.md`, which quotes this README's `set/pages.pdf` link; from `raw/` it resolves to a file that doesn't exist. Raw reports are kept unchanged.
- **Owner's decision (2026-12-08, issue #1):** allow NVIDIA's CUDA packages, `torch` and `regex` by name (`allow-dependencies-licenses` in `.github/workflows/ci.yml`), leaving the license allowlist unchanged, and skip `docs/reviews/*/raw/` in the link check. On commit `52719a6` every CI job passes, `ci-ok` included.

## Phase 02: a scanned book through the CLI (manual check)

The owner's own copy of a scanned Spanish non-fiction book (155 pages, typeset, with pen marks and specks), kept in the git-ignored `in/` and never committed. Seven pages were cut into a sample with pypdfium2 to cover its layouts: running headers and page numbers, a footnote, a figure drawn as a three-column list, a two-column comparison box, an indented psalm quotation, a boxed list and a table printed sideways. Run by the coding agent on 2026-12-08, on `gpu:0` (RTX 3060 12 GB), with the `docling` extra:

```bash
scanscribe in/panorama-sample.pdf -o out/panorama-sample-docling.txt --engine docling
```

- **Run:** exit 0 in 23 s wall for 7 pages, model load included; no page flagged; 7 page markers.
- **Transformers warning, fixed:** the first run printed `Kwargs passed to processor.__call__ have to be in processor_kwargs dict` 9 times on stderr, because `padding=True` was passed outside `processor_kwargs`. Transformers 5.27 still applied it (`processing_utils.py` merges loose arguments in), so the output was right. After the fix, stderr has only scanscribe's own lines and the output is byte-identical.
- **Text:** accents, ñ, ¿ and ¡ read correctly. Pages 1 and 7 were checked against their images line by line; the other 5 were read for sense only. About 8 words across the 7 pages read wrong: a dropped or wrong letter, a lost tilde, and one word under a pen mark. There are also 2 stray apostrophes from specks. No invented sentences, no repeated lines.
- **Structure in text:** running headers and page numbers come out as their own lines, and the footnote sits at the page's end, with its superscript reference dropped from the body. The quoted poem keeps one line per verse. Every paragraph is one line.
- **Tables in text:** cells are joined by spaces (D2), so in plain text column boundaries can't be told apart; phase 03's Markdown export keeps them. The sideways table was turned upright and read row by row in the right order. One cell's last line moved into the cell beside it.
- **Italics:** the model wraps an italic title in Markdown asterisks inside the paragraph's text (2 places). `docling-core` passes that through as item text, so the text format shows `*…*`. Left as is; noted for phase 03 and 04.

## Phase 04: evaluation and release

Run by the coding agent on 2026-12-09 at `1757e34`, same machine as above, on `gpu:0` (RTX 3060 12 GB, otherwise idle at 26 MiB) unless a row says `cpu`. Each engine ran in its own environment: `uv sync --locked --extra gpu`, `--extra cpu` and `--extra docling`, each in a separate `UV_PROJECT_ENVIRONMENT`. Docling used its defaults (batches of 4), with the model already in the Hugging Face cache.

### Task 1.1: the self-made set (12 pages, 1,291 words)

```bash
measure.py -- <env>/bin/scanscribe set [-o …]                                      # Paddle
measure.py -- <env>/bin/scanscribe set --engine docling --format text|json -o …   # Docling
score.py text|json set/truth.json <output>
```

Accuracy (`score.py`):

| Engine | Input | Device | WER | CER | Inserted words | Looping pages |
| --- | --- | --- | --- | --- | --- | --- |
| Docling | folder | `gpu:0` | 0.39% | 0.08% | 5 of 1,292 (0.39%) | 0 |
| Docling | PDF | `gpu:0` | 0.46% | 0.09% | 6 of 1,292 (0.46%) | 0 |
| Paddle `gpu` | folder | `gpu:0` | 30.21% | 26.16% | 0 of 1,291 (0.00%) | 0 |
| Paddle `gpu` | PDF | `gpu:0` | 30.52% | 26.20% | 3 of 1,288 (0.23%) | 0 |

Structure (`score.py json` on Docling's `--format json`), the same for folder and PDF:

| Measure (R16) | Folder | PDF |
| --- | --- | --- |
| Two-column pages in reading order | 4 / 4 | 4 / 4 |
| Headings as heading blocks | 14 / 14 | 14 / 14 |
| Table cells right | 40 / 40 | 40 / 40 |
| Footnote words in footnote blocks | 38 / 38 | 38 / 38 |
| Equations as equation blocks | 6 / 6 | 6 / 6 |

No page was `truncated` or undecodable; no footnote merged into a body block; 8 of 14 headings also match the truth's level (not scored, R8).

Speed and memory (`measure.py`):

| Engine | Input | Format | Device | Wall s | Cold load s | Warm pages/s | Peak RAM GiB | Peak VRAM GiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Docling | folder | text | `gpu:0` | 24.2 | 8.7 | 0.77 | 2.85 | 4.29 |
| Docling | folder | json | `gpu:0` | 20.3 | 5.0 | 0.78 | 2.83 | 4.29 |
| Docling | PDF | text | `gpu:0` | 20.4 | 4.7 | 0.76 | 2.94 | 4.29 |
| Docling | PDF | json | `gpu:0` | 20.6 | 4.9 | 0.76 | 2.94 | 4.29 |
| Paddle `gpu` | folder | text | `gpu:0` | 9.2 | 4.5 | 2.55 | 2.05 | 2.31 |
| Paddle `gpu` | PDF | text | `gpu:0` | 7.4 | 2.0 | 2.22 | 1.98 | 3.85 |
| Paddle `cpu` | folder | text | `cpu` | 229.2 | 3.8 | 0.05 | 2.45 | 0.00 |
| Paddle `cpu` | PDF | text | `cpu` | 319.5 | 1.4 | 0.04 | 3.82 | 0.00 |

- Docling's text and structure scores are the same as phase 01's prototype on this set; scanscribe's own Docling engine reproduces them.
- Docling's four outputs are kept in [baseline/](baseline/) as `docling-<folder|pdf>.<txt|json>` (self-made pages only), so these scores can be checked again with `score.py`.
- Docling's first run had the slowest cold load (8.7 s), the only run after the environment was built; the rest took 4.7 to 5.0 s.
- **Local set and the 9-page English chapter:** dropped on 2026-12-09 by the owner's choice, so no real page is scored. Every result here comes from the self-made pages (plan Decision log, Risks).

### Task 1.2: requirements against their thresholds

Each requirement is judged on the self-made set, folder and PDF runs alike, on `gpu:0`.

| Requirement | Threshold | Result | Verdict |
| --- | --- | --- | --- |
| R14 · WER close to Paddle's | ≤ 1 pp above Paddle `gpu` | Docling 0.39% vs Paddle 30.21% (folder), 0.46% vs 30.52% (PDF): about 30 pp below | **pass** |
| R19 · WER low on its own | < 3% | 0.39% (folder), 0.46% (PDF) | **pass** |
| R15 · Invents almost no text | inserted words ≤ 0.5% | 0.39% (folder), 0.46% (PDF) | **pass**, with little headroom |
| R20 · Never loops | 0 looping pages | 0 (folder), 0 (PDF) | **pass** |
| R16 · Reading order, two-column pages | ≥ 95% | 4 / 4 (100%) | **pass** |
| R16 · Headings as heading blocks | ≥ 90% | 14 / 14 (100%) | **pass** |
| R16 · Table cells | ≥ 90% | 40 / 40 (100%) | **pass** |
| R16 · Footnote words, none in a body block | ≥ 95%, 0 merged | 38 / 38 (100%), 0 merged | **pass** |
| R16 · Equations as equation blocks | ≥ 80% | 6 / 6 (100%) | **pass** |
| R17 · Peak VRAM | ≤ 8 GB | 4.29 GiB (4.6 GB) | **pass** |
| R17 · Warm rate | ≥ 0.5 pages/s | 0.76 to 0.78 pages/s | **pass** |
| R17 · Cached cold load | ≤ 60 s | 4.7 to 8.7 s | **pass** |

Every requirement passes, so under D9 the README calls Docling supported (task 2.1).

### Task 2.2: the base install pulls no engine and no weights

In a fresh clone at `1757e34`: `uv sync --locked` (no extra), then `uv run pytest` under `unshare -rn` (no network) with `HF_HOME` set to an empty folder.

- `paddle`, `paddleocr`, `torch`, `transformers` and `docling_core` are not importable in that environment.
- **305 passed, 11 skipped** with no network, and the `HF_HOME` folder stayed empty. 6 skips are the opt-in `model` tests. The other 5 are permission tests that skip under root, which `unshare -rn` maps the user to; run as the normal user with the network up, the suite gives 310 passed, 6 skipped.
- CI's three `uv sync` steps in `.github/workflows/ci.yml` pass no `--extra`.
- **Rerun at `55a9607`** (after the impl review, F153 and F154), in a fresh clone with the same setup, under `unshare -c -n`, which cuts the network but keeps the normal user: **310 passed, 6 skipped**, the 6 being the opt-in `model` tests; `HF_HOME` stayed empty.

### Task 2.3: Paddle unchanged (R1)

Each Paddle extra on `set/` and `set/pages.pdf`, compared with `cmp` against [baseline/](baseline/):

| Extra | Device | Folder | PDF |
| --- | --- | --- | --- |
| `gpu` | `gpu:0` | byte-identical | byte-identical |
| `cpu` | `cpu` | byte-identical | byte-identical |

Rerun at `55a9607` (F153): `gpu` on `gpu:0`, folder and PDF, still byte-identical. The `cpu` runs weren't repeated: the code changes since `1757e34` are docstrings, help text, the version and `EXPERIMENTAL`, none of which reaches the OCR output.
