---
title: Granite Docling 500M as a second, selectable engine
status: in-progress
created: 2026-12-08
updated: 2026-12-09
design_review: { status: waived, rounds: 3, last: 2026-12-08 }
approved: 2026-12-08
adr_review: null
---

# Granite Docling 500M as a second, selectable engine

## Summary

Issue #19 adds Granite Docling V2 500M, a local model that returns each page's structure, beside
PaddleOCR, which returns flat text. Paddle stays the default and unchanged (R1).
- `--engine docling` picks it, rejecting `--columns` above 1 and an explicit `--lang` (R2, R4).
  It needs an NVIDIA GPU (R22); its `docling` extra never installs beside Paddle's extras (D5).
- `--format text` (default) works with both; `markdown|json|html` with Docling only (R5).
- Runs offline once cached (R12, R21), in batches of 4 pages; a cancel waits for the batch (D6).
- New API (`extract`, `export_document`, D1 to D3), experimental until phase 04 passed; under
  semver from `v0.3.0` (D9). ADR-0004 records it (D11).

Phase 01 benchmarks a self-made page set and checks VRAM and speed (R17); 02 adds the engine with
text output; 03 the structured formats; 04 scores Docling (R14 to R17, R19, R20). A miss in 01
returns the plan to `update`; one in 04 ships Docling as experimental and returns it there. Phase
04 passed on the self-made set, so Docling ships as supported.

```text
open_source ─> load_engine          ─> ocr_source     ─> format_pages                       (paddle, default)
open_source ─> load_document_engine ─> extract_source ─> export_document: text|md|json|html  (docling)
```

Main risk: looping or invented text on hard pages, limited by the cap (D6, R11) and scores (R15,
R20).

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
- A plugin framework, a web UI, an inference server, vLLM or MLX back ends, a DocLang parser (D4).
- Running Docling on the CPU, on Windows or on macOS (D8).
- A wall-clock limit per page, or detecting repeated lines at run time (D6).

## Terms

- **Paddle engine**: today's `OcrEngine`, built by `load_engine`. Its `recognize` method reads one
  strip of a page and returns text lines. `gpu` and `cpu` are its two install extras.
- **Docling engine**: the new engine, a `DocumentEngine` built by `load_document_engine`, running
  the model. Its `read_pages` method reads a batch of whole pages and returns one `PageResult` per
  page (D1). Both loaders
  report the chosen device (D8): to the optional `on_device` callback when one is given,
  otherwise as a `Using device:` line on stderr, as `load_engine` does today.
- **The model**: `ibm-granite/granite-docling-v2-500m` on Hugging Face, pinned to one revision.
- **Density router**: the model's own classifier that, per page, picks a **route**: coarse for
  sparse pages, fine for dense ones. A batch holds pages of one route (D6).
- **DocLang**: the model's output markup, an XML vocabulary that names each page element, its box
  and its reading order. It succeeds DocTags, the format of earlier Docling models.
- **Page source**: `open_source` opens a PDF or image folder as a `PageSource`, which renders
  pages one at a time. **Check-first**: it validates every page before any engine loads, and
  raises `InputError` (exit 1) for a bad one.
- **Pipeline calls**: `ocr_source` runs a Paddle engine over a page source and returns each
  page's lines; `format_pages` joins them into page-marked text (`--- Page N ---`); `transcribe`
  does both in one call. `extract_source` and `extract` are their Docling counterparts (D3). A
  **job** is one such call over one input. `on_page(number, total)` is called once per page, for
  progress and cancellation; with Docling, as the page joins a batch (D6).
- **Atomic output write**: the CLI writes to a temporary file and renames it into place
  (`write_atomic`), so a failed run leaves an existing output unchanged.
- **Block**: one page element in a result: its kind (heading, paragraph, list item, table,
  equation, caption, footnote, page header, page footer, picture), text, reading-order index, and,
  when the engine gives them, heading level, table cells and box.
- **Structured format**: `markdown`, `json` or `html`. **Text format**: page-marked text.
- **Fake Docling engine**: a test double in `tests/conftest.py` that returns scripted blocks, can
  mark pages truncated and counts model builds. CI uses it and never installs the model.
- **Self-made set**: generated benchmark pages with known text and structure, committed with their
  generator, as page images and as one image-only PDF with the same pages. **Local set**: about 20
  real pages in the owner's `in/` folder, with ground truth the owner checks by hand; only counts
  leave the machine. The **local chapter** is one 9-page English chapter from it. Both were
  dropped from phase 04 on 2026-12-09 (owner's choice): only the self-made set is scored.
- **`score.py`**: the benchmark scorer (notes.md#benchmark-kit). On text output it measures WER
  (word error rate), the inserted-word rate (output words absent from the ground truth, one for one)
  and looping pages (R20). On JSON output it measures R16's structure scores against the ground
  truth. It prints counts only.
- **Downstream tools**: `scanscribe-mcp` and `mx-knowledge` call the library API;
  `study-book-chapter` reads the text output.
- **`update`**: the plan step that revises an approved plan and sends it back to design review.
- **The owner**: the repository owner, who merges PRs, checks the local set's ground truth and
  runs the manual checks. **Decision log**: `docs/decision-log.md`.

## Requirements

### R1 · Existing behavior is unchanged without the new options

A run that sets neither `--engine` nor `--format`, and every existing public call, must behave
exactly as before.
The one exception is the CLI's missing-engine line, which gains an `--engine docling` hint (R3).
- **Given** the existing test suite, **when** it runs after every phase, **then** it passes; only the pinned lists in `tests/test_entry_point.py` (`PUBLIC_API`, `NO_PADDLE_SCRIPT`) gain entries.
- **Given** a Paddle install (`gpu` or `cpu`) and the self-made set, **when** the same command runs before and after this plan, **then** the output is byte-identical to that extra's baseline.

### R2 · `--engine docling` selects the Docling engine

`--engine docling` must run the whole conversion with the Docling engine; `paddle` is the default.
- **Given** `--engine docling` and the fake Docling engine, **when** scanscribe runs, **then** each page is read once, whole, by that engine.

### R3 · A missing engine is reported in one line with a way forward

When the selected engine isn't installed, scanscribe must exit 1 with one line naming how to get
a working engine.
- **Given** no `docling` extra, **when** `--engine docling` runs, **then** the line names `uv sync --extra docling` and no output file is written.
- **Given** only the `docling` extra, **when** scanscribe runs without `--engine`, **then** the CLI's line names the `gpu` and `cpu` install commands and `--engine docling`; the library's `EngineMissingError` message stays as it is.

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

Every format must mark where each source page starts and carry that page's number: text keeps
`--- Page N ---`, Markdown puts `<!-- page N -->` on its own line, HTML wraps each page in
`<section data-page="N">` (notes.md#d2).
- **Given** a 3-page input with `--format markdown`, **when** it is converted, **then** the output holds page markers 1, 2 and 3, in order.
- **Given** `--format json`, **when** it is converted, **then** every block carries its page number and its reading-order index.

### R8 · Structure is never invented

A block kind, box or table cell must appear in the output only when the engine produced it.
This includes the Markdown and HTML that `docling-core` renders.
- **Given** a page the engine returns as paragraphs only, **when** it is exported, **then** the output has no headings, tables or boxes for it.
- **Given** a hand-written paragraphs-only DocLang page decoded and rendered by the real `docling-core`, **when** it is exported as Markdown and HTML, **then** neither has a heading, table or box.

### R9 · Engine packages are imported only by their adapter, only when loading

Each engine's packages must be imported only by its own adapter: `torch`, `torchvision`,
`transformers` and `docling_core` by the Docling one, `paddle` and `paddleocr` by the Paddle one.
The test session's end-of-session check enforces it.
- **Given** the test session, **when** it ends, **then** none of those modules was imported for real.

### R10 · The model is loaded once per engine

One `DocumentEngine` must reuse its loaded model for every page and every `extract` call.
- **Given** one engine and two `extract` calls, **when** both finish, **then** the model was built once.

### R11 · Runaway pages are capped and flagged

Generation for one page must stop at the token cap (D6), and the page must be marked `truncated`,
with no blocks if `docling-core` can't decode the cut-off output.
- **Given** a fake model that never stops, **when** a page is read, **then** the page is `truncated` and the run continues with the next page.
- **Given** a decoder that raises on a truncated page, **when** the page is read, **then** it has no blocks, is `truncated`, and the next page is read.

### R23 · Undecodable pages are flagged

A page whose output stayed under the cap but won't decode must have no blocks and be marked
`decode_error`, and the run must go on.
- **Given** a decoder that raises on a page under the cap, **when** the page is read, **then** it has no blocks, is `decode_error` and not `truncated`, and the next page is read.

### R18 · The CLI reports truncated and undecodable pages

The CLI must print one stderr line per `truncated` or `decode_error` page, naming its number and
which. The library never prints these notices, and the text format marks them only on stderr.
- **Given** the fake Docling engine truncating page 2 and failing to decode page 3, **when** the CLI converts 3 pages, **then** stderr names page 2 as truncated and page 3 as undecodable, and the output holds all 3 pages.

### R12 · Inference is local and works offline once cached

Page images must go only to the local model. Once the model is cached, a run must need no network.
- **Given** a cached model, `HF_HUB_OFFLINE=1` and the network disabled, **when** a PDF is converted, **then** it succeeds.

### R21 · A model missing offline is reported in one line

When the model isn't cached and Hugging Face can't be reached, scanscribe must exit 1 with one
line saying the model must be downloaded once online.
- **Given** an empty cache and `HF_HUB_OFFLINE=1`, **when** `--engine docling` runs, **then** it exits 1 with that line and writes no output.

### R13 · Docling keeps the pipeline's contracts

With Docling, inputs, page order, errors, check-first and the atomic output write must behave as
they do with Paddle. Progress stays per page; cancellation waits for at most one batch (D6).
- **Given** a bad page in a folder, **when** the CLI runs with `--engine docling`, **then** it fails with `InputError` before the document engine factory is called.
- **Given** a 3-page input, **when** `extract` runs, **then** `on_page` is called for pages 1, 2, 3 in order and the result holds them in that order.
- **Given** `on_page` raising on page 2, **when** `extract` runs, **then** the error propagates, no batch holding page 2 is generated, and the source is closed.
- **Given** 6 pages and the engine raising on its second batch, **when** `extract` runs, **then** the error propagates and the source is closed.
- **Given** an existing output and a failure on page 2, **when** the CLI runs, **then** the output file is unchanged.

### R14 · Docling's text accuracy is close to Paddle's

On the self-made set, Docling's WER must be at most 1 percentage point above Paddle's, run with the `gpu`
extra. Each engine runs in its own environment (D5), and `score.py` compares the saved outputs.
- **Given** both engines on the self-made set, **when** `score.py` runs, **then** the gap is ≤ 1 pp.

### R19 · Docling's text accuracy is high on its own

On the self-made set, Docling's WER must be below 3%.
- **Given** Docling on the self-made set, **when** `score.py` runs, **then** its WER is < 3%.

### R15 · Docling invents almost no text

On the self-made set, words in Docling's output that aren't in the ground truth must be ≤ 0.5% of its words.
- **Given** Docling's output on the self-made set, **when** it is scored, **then** the inserted-word rate is ≤ 0.5%.

### R20 · Docling never loops on a page

No page in Docling's output may repeat a line, or a run of 3 to 20 words, more than twice in a
row; the word runs catch a loop inside one paragraph line.
- **Given** Docling's output on the self-made set, **when** `score.py` counts looping pages, **then** it finds none.

### R16 · Docling recovers structure

On the self-made set, Docling must reach each of these:
- **Given** two-column pages, **when** scored, **then** ≥ 95% of pages have their paragraphs in the right order.
- **Given** headings, **when** scored, **then** ≥ 90% come out as heading blocks, at whatever level the engine gives (R8).
- **Given** tables, **when** scored, **then** ≥ 90% of cells hold the right text in the right row and column.
- **Given** footnotes, **when** scored, **then** ≥ 95% of footnote words are present and none sit inside a body paragraph.
- **Given** equations, **when** scored, **then** ≥ 80% come out as equation blocks.

### R17 · Docling fits the owner's GPU

Docling must stay within these limits on the self-made set, in phase 01 and again in phase 04. A cached cold load runs from process start to page 1's progress line, with the weights
already downloaded; the warm rate is all pages over (wall time − cold load), as `measure.py`
reports.
- **Given** the RTX 3060 12 GB, **when** it runs, **then** peak VRAM is ≤ 8 GB, the warm rate is ≥ 0.5 pages/s and a cached cold load takes ≤ 60 s.

### R22 · Docling runs only on an NVIDIA GPU

Without a usable CUDA GPU, `--engine docling` must exit 1 with one line naming the Paddle engine,
before the model loads. `--engine docling --device cpu` must be a usage error (exit 2).
- **Given** no CUDA device, **when** `--engine docling` runs, **then** it exits 1 with that line and the model is never built.
- **Given** `--engine docling --device cpu`, **when** scanscribe runs, **then** it exits 2 before the engine loads.

## Decisions

### D1 · A second engine protocol, and a Docling-only pipeline

`DocumentEngine`, beside `OcrEngine` in `engine.py`, has a `batch_size` attribute and one method,
`read_pages(pages: Sequence[tuple[int, PageImage]]) -> list[PageResult]`, which reads up to
`batch_size` numbered pages and returns their results in the same order. `extract_source` checks
both: a `batch_size` below 1, or results that don't match the pages asked for, raise an error.
`load_document_engine(device, *, on_device)` imports the adapter only when called (ADR-0001). The
Docling engine has no `recognize`, so text output always goes through `extract_source` and
`export_document`. That keeps the truncation flag and never cuts a page into columns. The CLI gets a
second, keyword-only factory, `run(argv, engine_factory, *,
document_engine_factory=load_document_engine)`; tests pass the fake there. This departs from
ADR-0001 (D11). Rejected alternatives: notes.md#d1

### D2 · Own typed result model, independent of Docling's types

`DocumentResult(engine, model_revision, pages)`, `PageResult(number, blocks, truncated,
decode_error, markdown, html)`, `Block(kind, text, order, level, rows, bbox)` and `BBox` are frozen
dataclasses in the base install. Fields an engine can't fill stay `None`, and a heading level is
kept as the engine gives it (R8). `markdown` and `html` cover page headers and footers, as the
blocks do, and `html` is a body fragment. A block's page number comes from its `PageResult` (R7). Rejected:
exposing `docling_core`'s `DoclingDocument` (ties the public API to an upstream schema and puts that
package in the base install). Details: notes.md#d2

### D3 · `extract_source`, `extract` and `export_document` mirror `ocr_source`, `transcribe` and `format_pages`

`extract_source(source, engine, *, on_page) -> DocumentResult` renders consecutive pages from an
open page source, calling `on_page` as each joins a run of `engine.batch_size`, then passes the run
to `read_pages`; an exception from either stops the job and closes the source. `extract(path,
engine, *, dpi, on_page)` opens the source check-first and calls it. The CLI, like the Paddle path,
opens the source, then builds the engine, then calls `extract_source`, so a bad page fails before
the model loads (R13). There is no Docling `transcribe`: `export_document(extract(...), "text")` is
that call. `export_document(result, format) -> str` lives in `output.py` beside `format_pages`; its
text format reuses `format_pages` on every block's text lines in reading order, page headers and
footers included, as Paddle reads them. Phase 02 ships the text format, phase 03 the others.
Rejected: a method per format on `DocumentResult` (four names to freeze instead of one).

### D4 · Run the model with Transformers; decode and export with `docling-core`

The adapter runs the model through Hugging Face Transformers, as the model card shows: per
page, the density router picks the coarse or fine route, then generation runs with the
`<doclang>` prompt. The model is loaded and then moved with `.to(device)`, so `accelerate` is not
needed. `docling-core`'s `DocLangDocDeserializer` decodes the DocLang into a one-page
`DoclingDocument`, which also renders that page's Markdown and HTML. Rejected: Docling's
`DocumentConverter` (it owns the page loop, bypassing check-first, progress and cancellation),
vLLM and a hand-written DocLang parser. Phase 01 compares the converter when a Docling release
supports this model; the threshold that would reopen this is in notes.md#d4.

### D5 · `docling` is a third extra that conflicts with `cpu` and `gpu`

An environment holds exactly one of Paddle-GPU, Paddle-CPU or Docling. The `[tool.uv] conflicts`
rule lists all three extras. PyTorch and `torchvision` come from PyPI, whose Linux wheels bundle
CUDA (13.2 as of phase 01). PyPI's Windows wheels have no CUDA, so Docling is Linux-only (D8).
Rejected: Docling alongside Paddle (two CUDA stacks in one environment; owner's choice,
2026-12-08); a `docling-cpu` extra (Docling is GPU-only, D8).

### D6 · Batches of 4 pages, capped at 8,192 new tokens per page

The Docling engine has `batch_size` 4. `read_pages` sorts the run it gets into routes and
generates each route as one batch; each page stops at 8,192 new tokens. Results come back in page
order. Owner's choice, 2026-12-08: in phase 01, batches of 4 gave 0.78 pages/s at 4.3 GB of VRAM,
against 0.36 pages/s one page at a time, with identical output.

Progress stays per page: `on_page` runs as each page joins a run (D3). A cancel raised from
`on_page` stops before that run is generated, so it waits for at most one batch; this departs from
ADR-0002's "stop between pages" (D11). A job holds only its finished `PageResult`s.

The cap bounds tokens, not time: a capped page took 88.7 s in phase 01, and a batch takes as long
as its slowest page (README). Rejected alternatives: notes.md#d6.

### D7 · Pin the model revision in code; download only the weights

The adapter loads the model at commit `5c755096c2bda47ca448794fb842f758dd959a58`, recorded in
phase 01. On first use Hugging Face downloads the weights into the user's cache; nothing else is
fetched (R12). Loading needs no `trust_remote_code`: the repository holds no Python code (phase
01). Changing the revision needs a new benchmark run and a decision-log line.
Rejected: `main` (results could change with no change to scanscribe).

### D8 · Device names stay scanscribe's

`--device` keeps scanscribe's names: `gpu:N` maps to PyTorch's `cuda:N`, `gpu` alone means `gpu:0`,
and the default is the first CUDA GPU. Any other name is a usage error. Docling is GPU-only (owner's choice, 2026-12-08): with no usable CUDA GPU it exits
before loading the model, and `--device cpu` is a usage error (R22). This is an exception to
`AGENTS.md`'s "the GPU when available, otherwise the CPU", which still holds for Paddle and for the
tests. The device is reported as Paddle's is, as a `Using device: <name>` line on stderr.
Rejected: a CPU fallback (a runaway page could take tens of minutes; nobody needs it); exposing
PyTorch's names (two vocabularies for one option).

### D9 · The Docling API is experimental until phase 04 passes

The Docling names are public but outside the semver promise until the README calls Docling
supported. Until then they may change in a minor version. The README and the decision log say so
from phase 02. This departs from ADR-0002 (D11). Rejected: holding the names back until phase 04
(phase 03's exports and the
benchmark need them); freezing them at once (an engine that fails R14 to R20 would lock its API).

### D10 · Tell an explicit `--lang` apart with a sentinel default

`--lang` keeps `en` as its parsed default, but as a module-level `str` subclass instance.
Argparse returns that object only when `--lang` is absent, so the R4 check spots an explicit
`--lang` by identity. `test_defaults` (the parsed-defaults test in `tests/test_cli.py`) and the
help text stay unchanged (R1).
Rejected: a `None` default (changes the parsed value and an existing test); scanning `argv` (misses
`--lang=es` forms and abbreviations).

### D11 · ADR-0004 records the departures from ADR-0001 and ADR-0002

D1 adds a second engine protocol and D5 a third install extra, while ADR-0001 says the CLI talks to
OCR only through `OcrEngine`. D9 puts names in `__all__` outside semver, while ADR-0002 versions
every name there. D6 makes Docling stop between batches of up to 4 pages, where ADR-0002 expects
stops between pages. Phase 02 drafts ADR-0004 as `proposed`: it supersedes ADR-0001 and amends
ADR-0002 for experimental names and batch-level cancellation. Phase 04 adds the outcome (supported
or experimental) and the owner accepts it (owner's choice, 2026-12-08). Rejected: accepting it
before phase 02 (the outcome may need a further ADR); two ADRs (two documents for one change);
waiting for close (the code would contradict two accepted ADRs from phase 02 on).

## Assumptions

- The model stack supports Python 3.11 and 3.12. Verified in phase 01: 3.11.14 and 3.12.12.
- PyPI's PyTorch wheel runs on the owner's driver. Verified in phase 01: CUDA 13.2 with driver
  610.43.03.
- `CHANGELOG.md` doesn't exist yet. Phase 03 creates it, starting with this change.

## Risks

- The model loops or invents text → D6 caps tokens, R11 and R18 flag capped pages; R15 and R20
  measure the rest in phase 04. Repeats under the cap are not caught at run time (Non-goals).
- Real pages are harder than the self-made set, and since 2026-12-09 none is scored: Docling may
  read real books worse, or more slowly (dense pages take the fine route and split batches), than
  R14 to R20 show → the README says the results come from self-made pages; the phase 02 and 03
  manual checks on a real 7-page sample found no invented or looping text. A real-page problem
  found later is a fix within semver, or a new plan.
- The model misses R14 to R20 in phase 04 → it ships as experimental (D9), and the plan returns
  to `update` before close.
- Upstream changes DocLang or the `docling-core` API → pinned model revision (D7) and a pinned
  `docling-core` range in the lock.
- A test imports the real PyTorch stack → the session-end check covers it (R9).
- Someone installs the `docling` extra on a machine without a CUDA GPU → R22's one line names the
  Paddle engine, and the README says Docling needs an NVIDIA GPU on Linux.
- The `docling` extra pulls `nvidia-*` and `triton` packages whose licenses the required `licenses`
  CI job may reject → phase 02 task 1.1 records the job's result, and the owner decides the
  allowlist (issue #1) before that PR merges.
- A new model revision adds code that runs on load (`trust_remote_code`) → the pinned revision
  (D7) stops it; a new revision is reviewed like a dependency bump.

## Rollout & rollback

- **Rollout:** four PRs, one per phase, each merged by the owner. Paddle users see no change (R1).
  Phase 04 bumps the version to `0.3.0`; the owner then tags `v0.3.0`.
- **Rollback before the tag:** revert the phase PRs newest first. Reverting phase 02 restores
  `pyproject.toml`'s two-extra `conflicts` rule, `uv.lock` and `AGENTS.md` and removes ADR-0004's
  draft and the phase's decision-log lines; check with `uv lock --check`.
- **After the tag:** a fix is a new tag. Docling's names are under semver from `v0.3.0` (D9),
  so removing one needs a major version. `scanscribe-mcp` changes only if its owner moves to `v0.3.0`; it
  needs the three-extra rule only if it offers Docling (ADR-0003, notes.md#downstream). Undoing
  that means pinning the earlier tag, a step for that owner, outside this plan.
- **Model weights:** removing the extra or reverting leaves the weights in the Hugging Face cache;
  `uv run hf cache rm model/ibm-granite/granite-docling-v2-500m` removes them. Deleting the model's
  folder may not: recent `huggingface_hub` keeps weights in a shared store (notes.md#downstream).

## Open questions

None.

## Impact

- Packages / directories: `src/scanscribe/` (new `docling_engine.py`, `results.py`; changes to
  `api.py`, `engine.py`, `output.py`, `cli.py`, `__init__.py`), `tests/`, `pyproject.toml`,
  `uv.lock`, `AGENTS.md`, `README.md`, `CHANGELOG.md`, `docs/demos/`, `docs/decision-log.md`,
  `docs/adrs/`.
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
| 01 | Prototype and benchmark kit | (evidence for D4, D6, D7, R17) | done | 9/9 |
| 02 | Docling engine, selection and text output | R1–R4, R9–R13, R18, R21–R23 | done | 12/12 |
| 03 | Structured exports and docs | R5–R8 | done | 8/8 |
| 04 | Evaluation and release | R14–R17, R19, R20 | in-progress | 7/8 |

## Decision log

- 2026-12-08 · phase 01 task 1.1 · The model emits DocLang, not DocTags; D4 decodes it with
  `DocLangDocDeserializer`, runs the density router per page and loads with `.to(device)`. D5 adds
  `torchvision`; PyPI's PyTorch is CUDA 13.2. R9 covers `torchvision`. Task 3.2 compares the
  converter only if a Docling release supports the model. The self-made set gains a PDF.
- 2026-12-08 · phase 01 task 3.1 · Docling is GPU-only (owner's choice): new R22, D8 drops the CPU
  fallback, R17 drops its CPU limit, D5 and D6 follow. An exception to `AGENTS.md`'s GPU-else-CPU
  rule, for Docling only.
- 2026-12-08 · phase 01 task 3.1 · D6 adopts batches of 4 grouped by route (owner's choice; R17's
  warm rate failed one page at a time); cancellation is per batch (D11). R16 scores headings by
  kind, since the model gives every heading level 1. Phase 01 measures on the self-made set; the
  local chapter checks move to phase 04 (owner's choice).
- 2026-12-08 · design review round 3 · `DocumentEngine.read_pages` with `batch_size` replaces
  `read_page`, and `extract_source` feeds it runs of pages (D1, D3, D6). `PageResult` gains
  `decode_error` for output that won't decode under the cap (R23, R18), and each JSON page gains it.
- 2026-12-08 · phase 01 impl review · R20 also counts a run of 3 to 20 words repeated more than
  twice in a row, since Docling writes a paragraph per line. `score.py` counts R15's inserted words
  one for one against the page's truth, as Terms define them. The self-made set's PNGs and PDF are
  committed, so R1's baselines don't depend on system fonts.
  The warm rate is all pages over (wall − cold load) (R17).
- 2026-12-08 · phase 02 impl review (F111, F117) · D8: `--device gpu` means `gpu:0`, and any name
  but `gpu` or `gpu:N` is a usage error. D1: `extract_source` refuses a `batch_size` below 1 and
  results that don't match the pages asked for.
- 2026-12-08 · phase 03 before task 1.1 · The adapter never filled `markdown` and `html`: new task
  1.1 renders them with docling-core, page headers and footers included, `html` as a body
  fragment, and a render failure is a `decode_error` (D2, notes.md#d2). A page without them exports
  as its page marker only (R8). Owner's choice: phase 03 stays approved without a new design review.
- 2026-12-08 · phase 03 task 2.4 · A dependent project needs the three-extra `conflicts` rule only
  if it offers Docling; a Paddle-only one keeps its two-extra rule. `hf cache rm`, not deleting the
  model's folder, removes the weights. ADR-0004's consequence, Rollout and task 2.1 follow
  (notes.md#downstream). No requirement or decision changes.
- 2026-12-09 · phase 03 impl review (F134, F135, F140) · A page that decodes but won't render keeps
  its blocks, with `markdown` and `html` `None` (it was a `decode_error`), and the HTML body tag
  may carry attributes; Markdown and HTML runs name such a page on stderr, beside R18's lines. The
  real-docling-core tests run with the model tests, since R9's check fails any other run that
  imports docling-core. The Ctrl-C stub and `pages_never_read` move in phase 03 change no
  assertion (R1). No requirement or decision changes.
- 2026-12-09 · phase 04 before task 1.1 · The local set and the 9-page chapter are dropped (owner's
  choice): R14, R15, R17, R19 and R20 are judged on the self-made set only, and Docling becomes
  supported if they pass (D9). Real pages are a Risk. Owner's choice: no new design review (waiver
  in reviews.md).
