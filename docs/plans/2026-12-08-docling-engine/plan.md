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

scanscribe's only engine, PaddleOCR, returns flat lines of text. Issue #19 adds an optional second
engine, Granite Docling V2 500M, which returns each page's structure in reading order:
- `--engine docling` picks it; Paddle stays the default and unchanged (R1, R2). With Docling,
  `--columns` above 1 and `--lang` are rejected (R4).
- A new `docling` extra installs it, never alongside Paddle's `gpu` or `cpu` extras (D5).
- `--format markdown|json|html` gives structured output, from Docling only (R5).
- New API: `DocumentEngine`, `load_document_engine`, `extract`, `export_document` and the result
  types (D1 to D3), experimental and outside semver until Docling passes phase 04 (D9).

Phase 01 prototypes and builds a benchmark, 02 adds the engine with text output, 03 the
structured formats; 04 scores Docling (R14 to R20). If it fails, it ships as experimental.

```text
open_source ─> load_engine          ─> ocr_source ─> format_pages                    (paddle, default)
open_source ─> load_document_engine ─> extract    ─> export_document: text|md|json|html  (docling)
```

Main risk: the model loops or invents text on hard pages; the token cap (D6), the truncation flag
(R11) and the scores (R15, R20) limit it.

## Why

Study tools such as `study-book-chapter` rebuild headings, footnotes and two-column order by
hand from scanscribe's flat text. PaddleOCR returns no structure, and `--columns` is a fixed
equal-width split that breaks on uneven layouts. Granite Docling V2 500M, an Apache 2.0
vision-language model small enough for a 12 GB GPU, turns a page image into its elements in
reading order, with positions. Issue #19 asks for it beside PaddleOCR, not instead of it.

## What changes

The Summary lists the user-facing changes; Impact lists the files. Docling code lives in one
internal module, `scanscribe.docling_engine`, the only one that imports its stack (R9).

### Non-goals

- Replacing PaddleOCR, changing the default engine, or routing or falling back between engines.
- The Granite Docling 2B model, or any setting to pick a model variant.
- Changes inside `scanscribe-mcp`, `mx-knowledge` or `study-book-chapter`. Their owners adopt the
  new output from a tag.
- A plugin framework, a web UI, an inference server, vLLM or MLX back ends, a DocTags parser (D4).
- A wall-clock limit per page, or detecting repeated lines at run time (D6).

## Terms

- **Paddle engine**: today's `OcrEngine`, built by `load_engine`. Its `recognize` method reads one
  strip of a page and returns text lines. `gpu` and `cpu` are its two install extras.
- **Docling engine**: the new engine, a `DocumentEngine` built by `load_document_engine`, running
  the model. Its `read_page` method reads one whole page and returns a `PageResult`. Both loaders
  pass the chosen device name to an optional `on_device` callback, else print it (D8).
- **The model**: `ibm-granite/granite-docling-v2-500m` on Hugging Face, pinned to one revision.
- **DocTags**: the model's output markup, which names each page element and its box.
- **Page source**: `open_source` opens a PDF or image folder as a `PageSource`, which renders
  pages one at a time. **Check-first**: it validates every page before any engine loads, and
  raises `InputError` (exit 1) for a bad one.
- **Pipeline calls**: `ocr_source` runs a Paddle engine over a page source and returns each
  page's lines; `format_pages` joins them into page-marked text (`--- Page N ---`); `transcribe`
  does both in one call. `on_page(number, total)` is called once per page, for progress and
  cancellation.
- **Block**: one page element in a result: its kind (heading, paragraph, list item, table,
  equation, caption, footnote, page header, page footer, picture), text, reading-order index, and,
  when the engine gives them, heading level, table cells and box.
- **Structured format**: `markdown`, `json` or `html`. **Text format**: page-marked text.
- **Fake Docling engine**: a test double in `tests/conftest.py` that returns scripted blocks, can
  mark pages truncated and counts model builds. CI uses it and never installs the model.
- **Self-made set**: generated benchmark pages with known text and structure, committed with
  their generator. **Local set**: about 20 real pages in the owner's `in/` folder, with ground
  truth the owner checks by hand; only counts leave the machine. The **local chapter** is one
  9-page English chapter from it.
- **CER / WER**: character and word error rate, after the alignment that the benchmark's
  `score.py` uses (notes.md#benchmark-kit).
- **Downstream tools**: `scanscribe-mcp` and `mx-knowledge` call the library API;
  `study-book-chapter` reads the text output.
- **`update`**: the plan step that revises an approved plan and sends it back to design review.

## Requirements

### R1 · Existing behavior is unchanged without the new options

A run that sets neither `--engine` nor `--format`, and every existing public call, must behave
exactly as before.
- **Given** the existing test suite, **when** it runs unchanged after every phase, **then** it passes.
- **Given** a Paddle install and the self-made set, **when** the same command runs before and after this plan, **then** the outputs are byte-identical.

### R2 · `--engine docling` selects the Docling engine

`--engine docling` must run the whole conversion with the Docling engine; `paddle` is the default.
- **Given** `--engine docling` and the fake Docling engine, **when** scanscribe runs, **then** each page is read once, whole, by that engine.

### R3 · A missing engine is reported in one line with a way forward

When the selected engine isn't installed, scanscribe must exit 1 with one line naming how to get
a working engine.
- **Given** no `docling` extra, **when** `--engine docling` runs, **then** the line names `uv sync --extra docling` and no output file is written.
- **Given** only the `docling` extra, **when** scanscribe runs without `--engine`, **then** the line names the `gpu` and `cpu` install commands and `--engine docling`.

### R4 · Options Docling can't honor are rejected before OCR

With `--engine docling`, `--columns` above 1 or an explicit `--lang` must be a usage error (exit
2), raised before the engine loads.
- **Given** `--engine docling --columns 2`, **when** scanscribe runs, **then** it exits 2 and the engine is never built.
- **Given** `--engine docling --lang es`, **when** scanscribe runs, **then** it exits 2 with a message saying Docling detects the language itself.

### R5 · Structured formats need the Docling engine

A structured format with the Paddle engine must be a usage error (exit 2) that names
`--engine docling`.
- **Given** `--format markdown` without `--engine docling`, **when** scanscribe runs, **then** it exits 2 with a message naming `--engine docling`, before any page is read.

### R6 · The default output suffix follows the format

Without `-o`, the output must be named after the input with `.txt`, `.md`, `.json` or `.html`.
- **Given** `book.pdf --engine docling --format json`, **when** scanscribe runs, **then** it writes `book.json`.

### R7 · Every output keeps source page numbers

Every format must mark where each source page starts and carry that page's number.
- **Given** a 3-page input with `--format markdown`, **when** it is converted, **then** the output holds page markers 1, 2 and 3, in order.
- **Given** `--format json`, **when** it is converted, **then** every block carries its page number and its reading-order index.

### R8 · Structure is never invented

A block kind, box or table cell must appear in the output only when the engine produced it.
- **Given** a page the engine returns as paragraphs only, **when** it is exported, **then** the output has no headings, tables or boxes for it.

### R9 · Engine packages are imported only by their adapter, only when loading

Each engine's packages must be imported only by its own adapter: `torch`, `transformers` and
`docling_core` by the Docling one, `paddle` and `paddleocr` by the Paddle one.
- **Given** the test session, **when** it ends, **then** none of those modules was imported for real.

### R10 · The model is loaded once per engine

One `DocumentEngine` must reuse its loaded model for every page and every `extract` call.
- **Given** one engine and two `extract` calls, **when** both finish, **then** the model was built once.

### R11 · Runaway pages are capped and flagged

Generation for one page must stop at the token cap (D6), and the page must be marked `truncated`.
- **Given** a fake model that never stops, **when** a page is read, **then** the page is `truncated` and the run continues with the next page.

### R18 · The CLI reports truncated pages

The CLI must print one stderr line per truncated page, naming its number. The library never
prints.
- **Given** the fake Docling engine truncating page 2, **when** the CLI converts 3 pages, **then** stderr names page 2 and the output holds all 3 pages.

### R12 · Inference is local and works offline once cached

Page images must go only to the local model. Once the model is cached, a run must need no network.
- **Given** a cached model, `HF_HUB_OFFLINE=1` and the network disabled, **when** a PDF is converted, **then** it succeeds.

### R21 · A model missing offline is reported in one line

When the model isn't cached and Hugging Face can't be reached, scanscribe must exit 1 with one
line saying the model must be downloaded once online.
- **Given** an empty cache and `HF_HUB_OFFLINE=1`, **when** `--engine docling` runs, **then** it exits 1 with that line and writes no output.

### R13 · Docling keeps the pipeline's contracts

With Docling, inputs, page order, progress, cancellation, errors, check-first and the atomic
output write must behave as they do with Paddle.
- **Given** a bad page in a folder, **when** `--engine docling` runs, **then** it fails with `InputError` before the model loads.
- **Given** a 3-page input, **when** `extract` runs, **then** `on_page` is called for pages 1, 2, 3 in order and the result holds them in that order.
- **Given** `on_page` raising on page 2, **when** `extract` runs, **then** the error propagates and the source is closed.
- **Given** an existing output and a failure on page 2, **when** the CLI runs, **then** the output file is unchanged.

### R14 · Docling's text accuracy is close to Paddle's

On each set, Docling's WER must be at most 1 percentage point above Paddle's.
- **Given** both engines on the self-made set and on the local set, **when** `score.py` runs, **then** the gap is ≤ 1 pp on each set.

### R19 · Docling's text accuracy is high on its own

On each set, Docling's WER must be below 3%.
- **Given** Docling on each set, **when** `score.py` runs, **then** its WER is < 3% on each.

### R15 · Docling invents almost no text

On each set, words in Docling's output that aren't in the ground truth must be ≤ 0.5% of its words.
- **Given** Docling's output on each set, **when** it is scored, **then** the inserted-word rate is ≤ 0.5%.

### R20 · Docling never loops on a page

No page in Docling's output may repeat a line more than twice in a row.
- **Given** Docling's output on both sets, **when** the repeat check runs, **then** it finds no page.

### R16 · Docling recovers structure

On the self-made set, Docling must reach each of these:
- **Given** two-column pages, **when** scored, **then** ≥ 95% of pages have their paragraphs in the right order.
- **Given** headings, **when** scored, **then** ≥ 90% come out as headings at the right level.
- **Given** tables, **when** scored, **then** ≥ 90% of cells hold the right text in the right row and column.
- **Given** footnotes, **when** scored, **then** ≥ 95% of footnote words are present and none sit inside a body paragraph.
- **Given** equations, **when** scored, **then** ≥ 80% come out as equation blocks.

### R17 · Docling fits the owner's machine

On the local chapter, Docling must stay within these limits.
- **Given** the RTX 3060 12 GB, **when** it runs, **then** peak VRAM is ≤ 8 GB, the warm rate is ≥ 0.5 pages/s and a cached cold load takes ≤ 60 s.
- **Given** the CPU, **when** it runs, **then** it finishes in ≤ 30 min.

## Decisions

### D1 · A second engine protocol, and a Docling-only pipeline

`DocumentEngine`, beside `OcrEngine` in `engine.py`, has one method, `read_page(image,
page_number) -> PageResult`. `load_document_engine(device, *, on_device)` imports the adapter
only when called (ADR-0001). The Docling engine has no `recognize`: text output always goes
through `extract` and `export_document`, so the truncation flag survives and no page is cut into
columns. The CLI gets a second, keyword-only factory, `run(argv, engine_factory, *,
document_engine_factory=load_document_engine)`; tests pass the fake there. This departs from
ADR-0001 (Open questions). Rejected alternatives: notes.md#d1

### D2 · Own typed result model, independent of Docling's types

`DocumentResult(engine, model_revision, pages)`, `PageResult(number, blocks, truncated, markdown,
html)`, `Block(kind, text, order, level, rows, bbox)` and `BBox` are frozen dataclasses in the
base install. Fields an engine can't fill stay `None` (R8). A block's page number is its
`PageResult.number`; the JSON export writes it on each block (R7). Rejected: exposing
`docling_core`'s `DoclingDocument` (ties the public API to an upstream schema and puts that
package in the base install). Details: notes.md#d2

### D3 · `extract` and `export_document` mirror `ocr_source` and `format_pages`

`extract(path, engine, *, dpi, on_page) -> DocumentResult` opens the source check-first, calls
`on_page` for each page, and returns typed pages. `export_document(result, format) -> str` lives
in `output.py` beside `format_pages`; its text format reuses `format_pages` on the block texts.
Phase 02 ships the text format, phase 03 the others. Rejected: a method per format on
`DocumentResult` (four names to freeze instead of one).

### D4 · Run the model with Transformers; decode and export with `docling-core`

The adapter sends each page image to the model through Hugging Face Transformers, as the model
card shows, and decodes the DocTags into a one-page `DoclingDocument` with `docling-core`, which
also renders that page's Markdown and HTML. Rejected: Docling's `DocumentConverter` (it owns the
page loop, bypassing check-first, progress and cancellation), vLLM and a hand-written DocTags
parser. Phase 01 compares the converter; the threshold that would reopen this is in
notes.md#d4.

### D5 · `docling` is a third extra that conflicts with `cpu` and `gpu`

An environment holds exactly one of Paddle-GPU, Paddle-CPU or Docling. The `[tool.uv] conflicts`
rule lists all three extras. PyTorch comes from PyPI, whose Linux wheels run on CUDA and on the
CPU. Rejected: Docling alongside Paddle (two CUDA stacks in one environment; owner's choice,
2026-12-08); separate `docling-gpu` and `docling-cpu` extras (one PyTorch wheel covers both).

### D6 · One page at a time, capped at 8,192 new tokens

The engine reads pages one by one and stops generating at 8,192 new tokens per page; phase 01
confirms the figure on the densest self-made page. A job holds only its finished `PageResult`s,
and cancellation stays between pages (ADR-0002). The cap bounds tokens, not time: phase 01
measures the CPU's worst case and the README states it. Rejected: batching (more memory; adopted
only through `update` if phase 01 shows ≥ 1.5× the warm rate within R17's VRAM limit); a
wall-clock limit or a run-time repeat check (the cap plus R20's scoring are enough for now).

### D7 · Pin the model revision in code; download only the weights

The adapter loads the model at a fixed Hugging Face commit, recorded in phase 01. On first use
Hugging Face downloads the weights into the user's cache; page images go only to the local
model (R12). Changing the revision needs a new benchmark run and a decision-log line. Rejected:
`main` (results could change with no change to scanscribe).

### D8 · Device names stay scanscribe's

`--device` keeps scanscribe's names: `gpu:N` maps to PyTorch's `cuda:N`, and the default is the
first CUDA GPU, else the CPU. The device is reported as Paddle's is, as a `Using device: <name>`
line on stderr. Rejected: exposing PyTorch's names (two vocabularies for one option).

### D9 · The Docling API is experimental until phase 04 passes

The Docling names are public but outside the semver promise until the README calls Docling
supported. Until then they may change in a minor version. The README and the decision log say so
from phase 02. Rejected: holding the names back until phase 04 (phase 03's exports and the
benchmark need them); freezing them at once (an engine that fails R14 to R20 would lock its API).

### D10 · Tell an explicit `--lang` apart with a sentinel default

`--lang` keeps `en` as its parsed default, but as a module-level `str` subclass instance. R4
detects an explicit `--lang` by identity. `test_defaults` and the help text stay unchanged (R1).
Rejected: a `None` default (changes the parsed value and an existing test); scanning `argv` (misses
`--lang=es` forms and abbreviations).

## Assumptions

- The model stack supports Python 3.11 and 3.12. Phase 01 confirms it.
- PyPI's PyTorch wheel runs on the owner's driver (CUDA 12.x). Phase 01 confirms it.
- `CHANGELOG.md` doesn't exist yet. Phase 03 creates it, starting with this change.

## Risks

- The model loops or invents text → D6 caps tokens, R11 and R18 flag capped pages; R15 and R20
  measure the rest in phase 04. Repeats under the cap are not caught at run time (Non-goals).
- The VRAM or speed limits fail on the 3060 in phase 01 → the plan goes back to `update` before
  phase 02. The options are: allow batching (D6), relax R17 with the owner, or stop the plan.
- The model misses R14 to R20 in phase 04 → it ships as experimental (D9), and the plan returns
  to `update` before close.
- Upstream changes DocTags or the `docling-core` API → pinned model revision (D7) and a pinned
  `docling-core` range in the lock.
- A test imports the real PyTorch stack → the session-end check covers it (R9).
- The PyTorch download is large on CPU-only machines → the README says so; `cpu` Paddle is
  unchanged.

## Rollout & rollback

- **Rollout:** four PRs, one per phase, each merged by the owner. Paddle users see no change (R1).
  Phase 04 bumps the version to `0.3.0`; the owner then tags `v0.3.0`.
- **Rollback before the tag:** revert the phase PRs newest first. Reverting phase 02 restores
  `pyproject.toml`'s two-extra `conflicts` rule and `uv.lock`; check with `uv lock --check`.
- **After the tag:** a fix is a new tag. While Docling is experimental (D9), its names can be
  removed in a minor version; `scanscribe-mcp`, which copies the `conflicts` rule (ADR-0003), then
  restores its copy.

## Open questions

- D1 adds a second engine protocol and a third install command, while ADR-0001 says the CLI
  talks to OCR only through `OcrEngine`. Proposed: a new ADR-0004, drafted in phase 04, that
  supersedes ADR-0001 and covers both protocols.

## Impact

- Packages / directories: `src/scanscribe/` (new `docling_engine.py`, `results.py`; changes to
  `api.py`, `engine.py`, `output.py`, `cli.py`, `__init__.py`), `tests/`, `pyproject.toml`,
  `uv.lock`, `README.md`, `CHANGELOG.md`, `docs/demos/`, `docs/decision-log.md`, `docs/adrs/`.
- Data: none. The model lives in the user's Hugging Face cache, outside the repository.
- Jobs / APIs: the public library API (ADR-0002); CI stays on the base install.

## Links

- Issue #19: asks for Granite Docling V2 500M as an additional engine, with structured exports.
- ADRs: [0001](../../adrs/0001-ocr-engine-behind-an-interface.md) (engine behind an interface,
  imported only when OCR starts), [0002](../../adrs/0002-public-library-api.md) (`__all__` under
  semver, one job per process), [0003](../../adrs/0003-mcp-server-in-a-separate-repository.md)
  (`scanscribe-mcp` pins a tag and copies the uv settings).
- [OCR check 2026-11-16](../../demos/2026-11-16-ocr-check/README.md): the Paddle baseline, scorer
  and page generator this plan extends.

## Phases

| Phase | Title | Delivers | Status | Tasks |
| --- | --- | --- | --- | --- |
| 01 | Prototype and benchmark kit | (evidence for D4, D6, D7, R17) | draft | 0/9 |
| 02 | Docling engine, selection and text output | R1–R4, R9–R13, R18, R21 | draft | 0/12 |
| 03 | Structured exports and docs | R5–R8 | draft | 0/7 |
| 04 | Evaluation and release | R14–R17, R19, R20 | draft | 0/9 |

## Decision log
