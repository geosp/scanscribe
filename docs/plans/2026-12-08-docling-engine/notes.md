# Notes · Granite Docling 500M as a second, selectable engine

## Upstream facts to verify

Gathered on 2026-12-08 from the Hugging Face model card, IBM's blog and press coverage. Phase 01
task 1.1 checked each one on 2026-12-08 against the model card at the pinned revision and the
installed packages, in throwaway environments outside `uv.lock` (CPU runs; the GPU was busy, see
below). Marks: **verified**, **changed** (differs from what the plan assumed), **new**.

- **Verified.** Model `ibm-granite/granite-docling-v2-500m`, Apache 2.0 (model card and API
  tags), not gated. Built on `ibm-granite/granite-4.0-350m`; 0.54B parameters; a density router
  sends dense pages to a finer route. Successor to `granite-docling-258M`. A 2B sibling exists.
- **Verified.** Revision pinned for D7: `5c755096c2bda47ca448794fb842f758dd959a58` (last
  modified 2026-12-04).
- **Changed.** The output markup is **DocLang** (an XML vocabulary, spec 0.9), the successor of
  DocTags. Each element carries four location tokens on a 512 × 512 grid from the top-left;
  tables use OTSL cell tokens; formulas are LaTeX. Decode with `skip_special_tokens=False`.
- **Verified.** Prompt: `<doclang>` for the whole page, through the processor's chat template
  (`apply_chat_template(..., add_generation_prompt=True)`). Task prompts such as
  `<doclang> [<table>]` exist; the model follows no free-form instructions.
- **New.** Per page, the density router runs first: `model.model.predict_fine_route(pixel_values,
  pixel_attention_mask)`, then the inputs are rebuilt with `processor_kwargs={"fine_route": True}`
  when it says so. It costs one extra vision-encoder pass.
- **Changed.** The model card's example uses `max_new_tokens=16384`; the plan's cap is 8,192
  (D6). Task 3.1 measures the densest page against it.
- **Verified.** `trust_remote_code` is not needed: the repository has no Python files, and
  Transformers 5.27.0 loads `granite_docling` natively.
- **Verified.** Stack: `transformers>=5.23.0` (5.27.0 installed), `torch` 2.15.0, `torchvision`
  0.29.2 (**new**: the processor needs it), `pillow`, `docling-core` 2.110.0. All install and load
  the model on Python 3.11.14 and 3.12.12.
- **New.** `device_map=` needs the `accelerate` package; loading and then `.to(device)` works
  without it.
- **Changed.** PyPI's `torch` 2.15.0 Linux wheel is built for **CUDA 13.2** (`nvidia-*-cu13`
  packages, `triton` 3.9.0), not 12.x. `torch.cuda.is_available()` is true with driver 610.43.03.
  Windows wheels on PyPI remain CPU-only.
- **Verified.** Decoding: `docling_core.transforms.deserializer.doclang.DocLangDocDeserializer()
  .deserialize_str(text)` returns a `DoclingDocument`, which exports Markdown, HTML and JSON.
- **Verified (R11).** A cut-off output (generation stopped by the cap mid-element) raises
  `ValueError: Invalid DocLang XML: no element found`. The decoder is strict XML; there is no
  lenient mode.
- **Verified (task 3.2).** The model card's Docling section is commented out ("restore once
  Docling has the Granite Docling V2 presets"), but `docling` 2.157.0 (a meta-package over
  `docling-slim` 2.157.0) already ships the `granite_docling_v2_500m` VLM preset, listed as the
  default by `docling models`. So the `DocumentConverter` comparison can run.
- **Verified.** Languages on the model card include English and Spanish among 12.
- **First CPU observation** (self-made page 1, 6 short lines, Python 3.12, AMD Ryzen 9 8945HS):
  cached load 1.8 s, 110 new tokens in 8.5 s, peak RSS about 6 GB, text exact. Not an R17
  measurement; task 3.1 does those.
- Reported upstream, not checked: about 18.5 pages/s on one H100 with vLLM and MTP; 94.0%
  content similarity over 20,502 pages.

## D1 · Rejected alternatives

- Widening `OcrEngine` with structure: Paddle can't provide it, and its fake would have to invent
  it (R8).
- `load_engine(engine=...)` returning a union: breaks typed callers of `load_engine`.
- Entry-point plugins: ADR-0001 already rejected them.
- A `recognize` method on the Docling engine, so `transcribe` works unchanged: `ocr_source` cuts
  pages into `--columns` strips and keeps only lines, which drops `truncated` and lets a library
  call feed Docling half-pages. It would also give Docling two text paths that could drift.
- Changing the public `EngineFactory` to cover both engines: a semver change (ADR-0002). The
  second factory is a keyword-only parameter of the internal `run`/`convert`, so every existing
  `run(argv, factory)` call stays valid.

## D2 · The typed result model

```text
DocumentResult
  engine: str                 "docling"
  model_revision: str         the pinned Hugging Face commit (D7)
  pages: tuple[PageResult, ...]
PageResult
  number: int                 source page number, from 1
  blocks: tuple[Block, ...]   in reading order
  truncated: bool             generation hit the token cap (D6)
  decode_error: bool          the output stayed under the cap but would not decode (R23)
  markdown: str | None        this page rendered by docling-core, headers and footers included;
                              None for engines without it, for decode_error pages and
                              for a page docling-core decoded but couldn't render
  html: str | None            the same, as the fragment inside docling-core's <body>,
                              whose tag may carry attributes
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

Page-relative fractions make boxes independent of `--dpi`. A block holds no page number: the
page it sits in gives it.

The JSON format, frozen in phase 01 (task 2.2) and documented in phase 03:

```text
{ "schema_version": 1, "engine": ..., "model_revision": ...,
  "pages": [ { "number": 1, "truncated": false, "decode_error": false,
               "blocks": [ { "page": 1, "order": 0, "kind": "heading", "text": ...,
                             "level": 1, "rows": null, "bbox": [l, t, r, b] | null } ] } ] }
```

Each block repeats its page number so that a flat list of blocks still carries it (R7).

Page markers (R7): the text format keeps `--- Page N ---`. Markdown puts `<!-- page N -->` on its
own line before each page. HTML wraps each page in `<section data-page="N">`. A page whose
`markdown` or `html` is `None` exports as its marker only (R8).

Rendering, checked on 2026-12-08 against docling-core 2.110.0 with a self-made document:

- `export_to_markdown()` and `export_to_html()` render only the body layer by default, dropping
  page headers and footers. The adapter passes `{ContentLayer.BODY, ContentLayer.FURNITURE}`, the
  set `blocks_from` reads, so both match the blocks and the text format (D3).
- `export_to_html()` returns a whole document: `<!DOCTYPE>`, a `<head>` with a stylesheet, then
  `<body><div class='page'>…</div></body>`. The adapter keeps what lies inside `<body>`; the
  exporter wraps it in the page's `<section>` and writes one document head.
- Markdown keeps the model's `*…*` around italic titles unescaped (they render as italics, not
  structure, so R8 holds), and escapes `_` and `<`. Tables render as Markdown tables; only the text
  format joins a table's cells with spaces.
`truth.json` uses the same block fields, so `score.py` compares like with like. Frozen on
2026-12-08 (phase 01 task 2.2). `truth.json` adds page fields the export doesn't have: `file`,
`language` (`en` or `es`), `layout` (`one-column`, `two-column`, `two-column-uneven`, `table`,
`equations`, `phone`) and `size` in pixels. A table block's `text` is its cells, one row per line.

## D4 · Why not Docling's own converter

`DocumentConverter` with the VLM pipeline takes a file path and owns rendering and the page loop.
scanscribe's contracts live in that loop:
- check-first: every page is validated before the engine loads;
- `on_page` progress and cancellation between pages;
- natural ordering of image folders;
- pypdfium2 rendering at `--dpi`.

Calling the model per page through Transformers keeps them. `docling-core`, a small pydantic
package, still does the decoding and exporting, so no DocLang parsing is hand-written.
Docling 2.157.0 supports this model (`--vlm-model granite_docling_v2_500m`), so phase 01 runs
both paths on the self-made set. If the converter is clearly better (more than 1 pp
WER or 5 pp on any R16 measure), the plan returns to `update`.

Also rejected: vLLM (a serving stack, out of scope) and a hand-written DocLang parser
(`docling-core` already decodes DocLang).

## D6 · Rejected alternatives

- One page at a time: 0.36 pages/s in phase 01, below R17's warm rate.
- Batches of 2: 0.56 pages/s, little headroom over R17.
- A wall-clock limit per page, or a repeat check at run time: the token cap plus R20's scoring are
  enough for now.

## Downstream

uv settings for dependent projects, and the model cache. Checked on 2026-12-08 (phase 03 tasks
2.1 and 2.4):

- Two minimal scratch projects that depend on this checkout were locked with `uv lock`. One with
  only `cpu` and `gpu` extras and the two-extra `conflicts` rule locked, with no PyTorch or
  docling-core in its lock. One with `cpu`, `gpu` and `docling` extras and the three-extra rule
  locked, and `uv sync --extra cpu --extra docling` was refused under the rule. So a dependent
  project needs the three-extra rule only if it offers Docling (docs/integration.md).
- With huggingface_hub 2.4.0, the model's folder
  `~/.cache/huggingface/hub/models--ibm-granite--granite-docling-v2-500m/` holds only links; the
  1.2 GB of weights sit in a shared store, `~/.cache/huggingface/hub/blobs/`. `hf cache rm
  model/ibm-granite/granite-docling-v2-500m --dry-run` reported the whole 1.2 GB; deleting the
  folder by hand would leave it.

## Thresholds

The R14 to R17 numbers are proposals, fixed at approval and before any evaluation run. How they
were chosen:
- **WER gap ≤ 1 pp, WER < 3%:** Paddle read the 2026-11-16 self-made pages at 100%, so Docling
  has little room to be worse on text. The 2026-11-16 similarity of ≥ 0.9998 on real chapters
  compares the prototype with scanscribe, not with ground truth. Phase 04 was to measure real-page
  WER; the local set was dropped on 2026-12-09, so no real page is scored.
- **Inserted words ≤ 0.5%:** invented text is the costliest error for study tools, since nobody
  notices it.
- **Structure scores:** Paddle scores 0 on headings, tables and footnote separation by design.
  Headings count by kind, not level: the model gives every heading level 1 (phase 01), and
  scanscribe doesn't invent levels (R8).
  These numbers ask for "usable without hand repair" on clean self-made pages.
- **VRAM ≤ 8 GB:** leaves 4 GB of the 12 GB card for the desktop and other work.
- **≥ 0.5 pages/s warm:** a 300-page book in ~10 min.
- **No CPU limit:** dropped on 2026-12-08, when Docling became GPU-only (D8, R22).
- **Per set, not pooled:** (the local set was dropped on 2026-12-09; only the self-made set is
  scored.) The local set is smaller and harder, and pooling would let the clean
  self-made pages hide a bad local result. Paddle's self-made baseline is measured in phase 01
  with the same `score.py`.

## Benchmark kit

Phase 01 adds `docs/demos/2026-12-08-docling-check/`:
- `make_pages.py`: self-made pages with known text and a `truth.json` that also records the
  structure (headings with levels, paragraph order, footnotes, table cells, equations). It covers
  one-column and two-column layouts, English and Spanish, and phone-screenshot sizes. It reuses
  the sentence lists and fonts of `2026-11-16-ocr-check/make_pages.py`.
  It also writes `pages.pdf`, an image-only PDF of the same pages in the same order, so a PDF run
  and an image-folder run share one `truth.json`.
- `score.py`: replaces the 2026-11-16 word scorer, keeping its idea. On text-format output (`---
  Page N ---`) it measures WER, CER, inserted words (one for one against the page's truth, plus
  extra pages) and looping pages (a line or a run of 3 to 20 words repeated more than twice in a
  row). It also counts `truncated` and `decode_error` pages in the JSON. On JSON-format output it
  measures the R16 structure scores against `truth.json`. Phase 01 feeds it the prototype script's
  output; phase 04 feeds it scanscribe's own text output (Paddle's default, Docling's `--format
  text`) and Docling's `--format json`. Each engine runs in its own environment (D5); `score.py`
  reads the saved outputs. It prints only counts, so it is safe to run on the local set. Every rate
  is computed per set.
- Paddle baselines: today's default output on the self-made set, one per extra (`gpu`, `cpu`),
  stored in phase 01 so later phases can check R1 byte for byte.
- `measure.py`: wraps any command that prints scanscribe's `Processing page N...` progress lines.
  Cold load runs from start to page 1's line; the warm rate is all N pages over (wall − cold load),
  which holds when batched progress lines arrive in groups; peak RAM is the largest waited-for child
  (`RUSAGE_CHILDREN`); peak VRAM is the largest nvidia-smi sum over the tree, polled every 0.2 s, so
  a lower bound. A failed run shows its exit code and no rates.
- `check_score.py`: builds perfect and known-error outputs from `truth.json` and checks every count
  `score.py` gives.
- Word rule: words are runs of letters or of digits after NFKC, with LaTeX Greek letters read as
  symbols and other LaTeX commands dropped, so a drawn `mc²` and LaTeX `mc^{2}` score the same.
  CER is measured on those words.

The local set is about 20 real pages: the two chapters used on 2026-11-16 plus a few two-column
and footnote-heavy pages. The owner writes the ground truth in `in/`, which Git ignores. Dropped
from phase 04 on 2026-12-09 (owner's choice).
