# Notes · Granite Docling 500M as a second, selectable engine

## Upstream facts to verify

Gathered on 2026-12-08 from the Hugging Face model card, IBM's blog and press coverage. Phase 01
checks each one against the model card and the installed packages before any code relies on it.

- Model: `ibm-granite/granite-docling-v2-500m`, Apache 2.0. Built on Granite 4.0 350M, with a
  learned router that spends more vision tokens only on dense pages. Successor to
  `granite-docling-258M`. A 2B sibling exists and is out of scope.
- Runtimes named upstream: Transformers, vLLM, MLX-VLM, and the Docling library.
- Reported speed: about 18.5 pages/s on one H100 (press figure; our 3060 will be far slower).
- Reported accuracy: 94.0% or 94.9% on IBM's benchmark; sources disagree.
- Unknown until phase 01: the exact prompt and chat template, the revision hash, the language
  coverage (Spanish especially), memory on a 12 GB card, CPU speed, and the `docling-core` API
  for decoding DocTags and exporting a single page.

## D2 · The typed result model

```text
DocumentResult
  pages: tuple[PageResult, ...]
PageResult
  number: int                 source page number, from 1
  blocks: tuple[Block, ...]   in reading order
  truncated: bool             generation hit the token cap (D6)
  markdown: str | None        this page rendered by docling-core, None for engines without it
  html: str | None            the same, as an HTML fragment
Block
  kind: BlockKind             heading | paragraph | list_item | table | equation | caption
                              | footnote | page_header | page_footer | picture
  text: str                   plain text; LaTeX for equations
  order: int                  reading-order index within the page, from 0
  level: int | None           heading level, when the engine gives one
  rows: tuple[tuple[str, ...], ...] | None   table cells, row by row
  bbox: BBox | None           page-relative box, when the engine gives one
BBox
  left, top, right, bottom: float   fractions of page width and height, 0 to 1
```

Page-relative fractions make boxes independent of `--dpi`. The JSON format serializes this model
with a top-level `schema_version: 1` and the engine and model revision used. Phase 03 documents
it in the README.

## D4 · Why not Docling's own converter

`DocumentConverter` with the VLM pipeline takes a file path and owns rendering and the page loop.
scanscribe's contracts live in that loop:
- check-first: every page is validated before the engine loads;
- `on_page` progress and cancellation between pages;
- natural ordering of image folders;
- pypdfium2 rendering at `--dpi`.

Calling the model per page through Transformers keeps them. `docling-core`, a small pydantic
package, still does the decoding and exporting, so no DocTags parsing is hand-written.
Phase 01 runs both paths on the self-made set. If the converter is clearly better (more than 1 pp
WER or 5 pp on any R16 measure), the plan returns to `update`.

## Thresholds

The R14 to R17 numbers are proposals, fixed at approval and before any evaluation run. How they
were chosen:
- **WER gap ≤ 1 pp, WER < 3%:** Paddle read the 2026-11-16 self-made pages at 100% and the real
  chapters with character similarity ≥ 0.9998, so Docling has little room to be worse on text.
- **Inserted words ≤ 0.5%:** invented text is the costliest error for study tools, since nobody
  notices it.
- **Structure scores:** Paddle scores 0 on headings, tables and footnote separation by design.
  These numbers ask for "usable without hand repair" on clean self-made pages.
- **VRAM ≤ 8 GB:** leaves 4 GB of the 12 GB card for the desktop and other work.
- **≥ 0.5 pages/s warm:** a 300-page book in ~10 min.

## Benchmark kit

Phase 01 adds `docs/demos/2026-12-08-docling-check/`:
- `make_pages.py`: self-made pages with known text and a `truth.json` that also records the
  structure (headings with levels, paragraph order, footnotes, table cells, equations). It covers
  one-column and two-column layouts, English and Spanish, and phone-screenshot sizes. It reuses
  the sentence lists and fonts of `2026-11-16-ocr-check/make_pages.py`.
- `score.py`: extends the 2026-11-16 word scorer with CER, inserted words, repeated lines and
  the R16 structure measures. It prints only counts, so it is safe to run on the local set.
- `measure.py`: cold load time, warm pages/s and peak RAM and VRAM per device.

The local set is about 20 real pages: the two chapters used on 2026-11-16 plus a few two-column
and footnote-heavy pages. The owner writes the ground truth in `in/`, which Git ignores.
