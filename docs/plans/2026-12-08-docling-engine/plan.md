---
title: Granite Docling 500M as a second, selectable engine
status: draft
created: 2026-12-08
updated: 2026-12-08
design_review: { status: changes-requested, rounds: 1, last: 2026-12-08 }
approved: null
adr_review: null
---

# Granite Docling 500M as a second, selectable engine

## Summary

scanscribe's only engine, PaddleOCR, returns lines of text. Issue #19 adds an optional second
engine, Granite Docling V2 500M, which returns each page's structure in reading order: headings,
lists, tables, equations, footnotes. Nothing changes unless the caller asks for it:
- `--engine docling` picks the new engine, and Paddle stays the default (R1).
- A new `docling` extra installs it. It conflicts with the `gpu` and `cpu` extras (D5).
- `--format markdown|json|html` gives structured output, from Docling only (R6, R7).
- New typed API: `load_document_engine`, `extract` and the result types (D2, D3).

A prototype comes first (phase 01). It pins the model and measures speed and memory. Phase 04
scores Docling against Paddle on self-made pages and on real pages verified locally. Docling is
documented as supported only if it meets the thresholds in R14 to R17.

```text
open_source ─> load_engine          ─> ocr_source ─> format_pages            (paddle, default)
open_source ─> load_document_engine ─> extract    ─> export: text|md|json|html  (docling)
```

Main risk: the model runs off on hard pages: it repeats lines or invents text. The per-page token
cap (D6) and the scores for invented text (R15) guard against it.

## Why

Study tools such as `study-book-chapter` rebuild headings, footnotes and two-column order by
hand from scanscribe's flat text. PaddleOCR returns no structure, and `--columns` is a fixed
equal-width split that breaks on uneven layouts. Granite Docling V2 500M, an Apache 2.0
vision-language model small enough for a 12 GB GPU, turns a page image into its elements in
reading order, with positions. Issue #19 asks for it beside PaddleOCR, not instead of it.

## What changes

- New `docling` extra (Transformers, PyTorch, `docling-core`), conflicting with `cpu`/`gpu` (D5).
- New internal module `scanscribe.docling_engine`, the only module that imports the Docling stack
  (D1, R9).
- New public names: `DocumentEngine`, `DocumentResult`, `PageResult`, `Block`, `BBox`,
  `load_document_engine`, `extract`, `export_document` (D2, D3). Existing names keep their
  signatures and behavior (R1).
- CLI: `--engine {paddle,docling}` and `--format {text,markdown,json,html}` (R2, R6).
- A benchmark kit (phase 01); README, `CHANGELOG.md`, a downstream integration note (phase 03).

### Non-goals

- Replacing PaddleOCR, changing the default engine, or routing or falling back between engines.
- The Granite Docling 2B model, or any setting to pick a model variant.
- Changes inside `scanscribe-mcp` or `mx-knowledge`. Their owners adopt the new API from a tag.
- A plugin framework, a web UI, an inference server, vLLM or MLX back ends.
- A custom DocTags parser: `docling-core` decodes DocTags (D4).

## Terms

- **Paddle engine**: today's `OcrEngine`, built by `load_engine`. It reads strips of a page and
  returns text lines.
- **Docling engine**: the new engine, running Granite Docling V2 500M, from `load_document_engine`.
- **The model**: `ibm-granite/granite-docling-v2-500m` on Hugging Face, pinned to one revision.
- **DocTags**: the model's output markup, which names each page element and its box.
- **Block**: one page element in the typed result: a kind (heading, paragraph, list item, table,
  equation, caption, footnote, page header, page footer, picture), its text, and its box if known.
- **Structured format**: `markdown`, `json` or `html`. **Text format**: today's page-marked text.
- **Self-made set**: generated benchmark pages with known text and structure, committed with
  their generator.
- **Local set**: real pages from the owner's `in/` folder, with ground truth the owner checks by
  hand. They never leave the machine; only counts are reported.
- **CER / WER**: character and word error rate against ground truth, after the alignment that
  `score.py` uses.

## Requirements

### R1 · Existing behavior is unchanged without the new options

A run that sets neither `--engine` nor `--format`, and every existing public call, behaves exactly
as before.
- **Given** the existing test suite, **when** it runs unchanged after every phase, **then** it passes.
- **Given** a Paddle install and the self-made set, **when** the same command runs before and after this plan, **then** the outputs are byte-identical.

### R2 · `--engine docling` selects the Docling engine

`--engine docling` runs the whole conversion with the Docling engine, and `--engine paddle` is the
default.
- **Given** `--engine docling` and the fake Docling engine, **when** scanscribe runs, **then** each page is read once, whole, by that engine.

### R3 · A missing engine is reported in one line

When the selected engine's extra isn't installed, scanscribe exits 1 with one line naming the
install command for that engine.
- **Given** no `docling` extra, **when** `--engine docling` runs, **then** the error names `uv sync --extra docling` and no output file is written.

### R4 · Options Docling can't honor are rejected before OCR

`--columns` above 1 or an explicit `--lang` with `--engine docling` is a usage error (exit 2),
raised before the engine loads.
- **Given** `--engine docling --columns 2`, **when** scanscribe runs, **then** it exits 2 and the engine is never built.
- **Given** `--engine docling --lang es`, **when** scanscribe runs, **then** it exits 2 with a message saying Docling detects the language itself.

### R5 · Structured formats need an engine that provides structure

A structured format with the Paddle engine is a usage error (exit 2) that names `--engine docling`.
- **Given** `--format markdown` without `--engine docling`, **when** scanscribe runs, **then** it exits 2 before any page is read.

### R6 · The default output suffix follows the format

Without `-o`, the output file is named after the input with `.txt`, `.md`, `.json` or `.html` for
the text, markdown, json and html formats.
- **Given** `book.pdf --engine docling --format json`, **when** scanscribe runs, **then** it writes `book.json`.

### R7 · Every output keeps source page numbers

Every format marks where each source page starts and carries that page's number.
- **Given** a 3-page input with `--format markdown`, **when** it is converted, **then** the output holds page markers 1, 2 and 3, in order.
- **Given** `--format json`, **when** it is converted, **then** every block carries its page number and its reading-order index.

### R8 · Structure is never invented

A block kind, box or table cell appears in the output only when the engine produced it.
- **Given** a page the engine returns as paragraphs only, **when** it is exported, **then** the output has no headings, tables or boxes for it.

### R9 · Engine packages are imported only by their adapter, only when loading

Importing `scanscribe`, or running the Paddle engine, never imports `torch`, `transformers` or
`docling_core`. Running the Docling engine never imports `paddle` or `paddleocr`.
- **Given** the test session, **when** it ends, **then** none of those modules was imported for real.

### R10 · The model is loaded once per engine

One `DocumentEngine` reuses its loaded model for every page and every `extract` call.
- **Given** one engine and two `extract` calls, **when** both finish, **then** the model was built once.

### R11 · Runaway pages are capped and flagged

Generating text for one page stops at the token cap (D6). A capped page is marked `truncated` in
the result, and its number is reported on stderr.
- **Given** a fake model that never stops, **when** a page is read, **then** the page is `truncated` and the run continues with the next page.

### R12 · Inference is local and works offline once cached

After the model is in the local cache, the Docling engine runs with no network access, and it
never sends page data off the machine.
- **Given** a cached model, `HF_HUB_OFFLINE=1` and the network disabled, **when** a PDF is converted, **then** it succeeds.

### R13 · Docling keeps the pipeline's contracts

With Docling, inputs, page order, progress, cancellation between pages, errors, check-first
validation and the atomic output write behave as they do with Paddle.
- **Given** a bad page in a folder, **when** `--engine docling` runs, **then** it fails with `InputError` before the model loads.

### R14 · Docling text accuracy is close to Paddle's

On the self-made set and on the local set, Docling's WER is at most 1 percentage point above
Paddle's, and below 3% overall.
- **Given** both engines on both sets, **when** `score.py` runs, **then** the WER gap is ≤ 1 pp and Docling's WER is < 3%.

### R15 · Docling invents almost no text

Words in Docling's output that aren't in the ground truth are ≤ 0.5% of the words, and no page
repeats a line more than twice in a row.
- **Given** the benchmark output, **when** it is scored, **then** the inserted-word rate is ≤ 0.5% and the repeat check finds no page.

### R16 · Docling recovers structure

On the self-made set, Docling must reach each of these:
- **Given** two-column pages, **when** scored, **then** ≥ 95% of pages have their paragraphs in the right order.
- **Given** headings, **when** scored, **then** ≥ 90% come out as headings at the right level.
- **Given** tables, **when** scored, **then** ≥ 90% of cells hold the right text in the right row and column.
- **Given** footnotes, **when** scored, **then** ≥ 95% of footnote words are present and none sit inside a body paragraph.
- **Given** equations, **when** scored, **then** ≥ 80% come out as equation blocks.

### R17 · Docling fits the owner's GPU and runs on the CPU

On the RTX 3060 12 GB, peak VRAM stays ≤ 8 GB, the warm rate is ≥ 0.5 pages/s, and a cached
cold load takes ≤ 60 s. On the CPU, a 9-page chapter completes.
- **Given** the local English chapter, **when** it runs on each device, **then** the measured numbers meet these limits.

## Decisions

### D1 · A second engine protocol, behind its own loader

Add a `DocumentEngine` protocol with `read_page(image, page_number) -> PageResult`. Its loader,
`load_document_engine(device, *, on_device)`, imports `scanscribe.docling_engine` only when
called, as ADR-0001 requires. The Docling engine also implements `recognize`, returning its block
texts in reading order, so `transcribe` and the text format work with it unchanged. Rejected:
widening `OcrEngine` (Paddle can't provide structure, and a fake would have to invent it);
`load_engine(engine=...)` returning a union (breaks typed callers of `load_engine`); entry-point
plugins (ADR-0001 already rejected them).

### D2 · Own typed result model, independent of Docling's types

`DocumentResult(pages)`, `PageResult(number, blocks, truncated, markdown, html)`,
`Block(kind, text, order, level, rows, bbox)` and `BBox`: frozen dataclasses in the base install.
Fields an engine can't fill stay `None` (R8). Rejected: exposing `docling_core`'s
`DoclingDocument` (ties the public API, and semver, to an upstream schema, and puts its package
in the base install). Details: notes.md#d2

### D3 · `extract` and `export_document` mirror `ocr_source` and `format_pages`

`extract(path, engine, *, dpi, on_page) -> DocumentResult` opens the source with check-first, calls
`on_page` before each page, and returns typed pages. `export_document(result, format) -> str`
renders one of the four formats. The CLI uses both. Rejected: a method per format on
`DocumentResult` (four names to freeze instead of one).

### D4 · Run the model with Transformers; decode and export with `docling-core`

The adapter sends each page image from our `PageSource` to the model through Hugging Face
Transformers, as the model card shows. It decodes the DocTags into a one-page `DoclingDocument`
with `docling-core`, which also exports that page's Markdown and HTML. Rejected: Docling's
`DocumentConverter` VLM pipeline (it renders PDFs and loops over pages itself, which bypasses
check-first, progress and cancellation; phase 01 compares its quality); vLLM (a serving stack);
a custom DocTags parser (a non-goal). Details: notes.md#d4

### D5 · `docling` is a third extra that conflicts with `cpu` and `gpu`

Each environment holds exactly one engine build: `gpu`, `cpu` or `docling`. The `[tool.uv]
conflicts` rule lists all three. PyTorch comes from PyPI, whose Linux wheels run on CUDA and on
the CPU. Rejected: allowing Docling alongside Paddle (two CUDA stacks in one environment; owner's
choice, 2026-12-08); separate `docling-gpu` and `docling-cpu` extras (PyTorch's default wheel
already covers both).

### D6 · One page at a time, with a token cap and no batching

The engine reads pages one by one. Generation stops at 8,192 new tokens per page, a figure phase
01 confirms against the densest self-made page. A job holds only its finished `PageResult`s.
Cancellation stays between pages, through `on_page`; one job runs per process (ADR-0002).
Rejected: batching pages (more memory, no proven gain; phase 01 measures it); no cap (one looping
page could run for minutes).

### D7 · Pin the model revision in code

The adapter loads the model at a fixed Hugging Face commit, recorded in phase 01. Changing it
needs a new benchmark run and a decision-log line. Rejected: `main` (results could change with
no change to scanscribe).

### D8 · Device names stay scanscribe's

`--device` keeps scanscribe's vocabulary: `gpu:N` maps to PyTorch's `cuda:N`, and the default is
the first CUDA GPU, else the CPU. `Using device:` is reported the same way. Rejected: exposing
PyTorch's names (two vocabularies for one option).

## Assumptions

- The Python 3.11 floor from #12 is merged before phase 02 starts; the model stack supports 3.11
  and 3.12.
- `--lang` keeps its `en` default for Paddle, and the parser uses `None` internally so R4 can tell
  an explicit `--lang` apart.
- The new public names make the release after `v0.2.0` a minor version, `v0.3.0`.
- PyPI's PyTorch wheel runs on the owner's driver (CUDA 12.x). Phase 01 confirms it.
- `CHANGELOG.md` doesn't exist yet. Phase 03 creates it, starting with this change.

## Risks

- The model loops or invents text on dense pages → D6, R11, R15.
- The model misses the R14 to R17 thresholds → phase 04 records the results. Docling is then
  documented as experimental, not supported, and the plan returns to `update` before close.
- The VRAM or speed limits fail on the 3060 → phase 01 measures them before any adapter code.
- Upstream changes its DocTags or `docling-core` API → pinned model revision (D7) and pinned
  `docling-core` range in the lock.
- A test imports the real PyTorch stack → the session-end check covers `torch`, `transformers`
  and `docling_core` (R9).
- The PyTorch download is large on CPU-only machines → README says so; `cpu` Paddle is unchanged.

## Rollout & rollback

Additive: four PRs, one per phase, each merged by the owner. Nothing changes for Paddle users
(R1). The owner tags `v0.3.0` after phase 04. Rollback: revert the phase PRs. Removing the extra
and the new public names before a tag breaks no one; after a tag, removal is a major version.

## Open questions

- None

## Impact

- Packages / directories: `src/scanscribe/` (new `docling_engine.py`, `results.py`, `export.py`;
  changes to `api.py`, `engine.py`, `cli.py`, `__init__.py`), `tests/`, `pyproject.toml`,
  `uv.lock`, `README.md`, `CHANGELOG.md`, `docs/demos/`, `docs/decision-log.md`.
- Data: none. The model cache lives in the user's Hugging Face cache, outside the repository.
- Jobs / APIs: the public library API (ADR-0002); CI stays on the base install.

## Links

- Issue #19: asks for Granite Docling V2 500M as an additional engine, with structured exports.
- [ADR-0001](../../adrs/0001-ocr-engine-behind-an-interface.md): the engine sits behind an
  interface and is imported only when OCR starts.
- [ADR-0002](../../adrs/0002-public-library-api.md): the public API is `scanscribe.__all__`,
  versioned with semver.
- [ADR-0003](../../adrs/0003-mcp-server-in-a-separate-repository.md): `scanscribe-mcp` pins a
  scanscribe tag and copies its uv settings.
- [OCR check 2026-11-16](../../demos/2026-11-16-ocr-check/README.md): the Paddle baseline, scorer
  and page generator this plan extends.

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Prototype and benchmark kit | draft | 0/7 |
| 02 | Docling engine, selection and text output | draft | 0/9 |
| 03 | Structured exports and API docs | draft | 0/7 |
| 04 | Evaluation against thresholds | draft | 0/6 |

## Decision log
