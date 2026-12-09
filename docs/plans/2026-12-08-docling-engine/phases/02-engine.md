---
phase: 2
title: Docling engine, selection and text output
status: impl-reviewed
branch: docs/19-docling-engine-plan
base: 647d1fec64145f5b11368a92d177daafb0041b7c
delivers: [R1, R2, R3, R4, R9, R10, R11, R12, R13, R18, R21, R22, R23]
design_review: { status: changes-requested, rounds: 3, last: 2026-12-08 }
impl_review: { status: passed, rounds: 1, last: 2026-12-08 }
approved: 2026-12-08
---

# Phase 02 · Docling engine, selection and text output

## Goal

`scanscribe --engine docling book.pdf` writes page-marked text using the real model, through
`extract` and `export_document`. The typed results exist, the fake engine covers every behavior
in CI, the Docling API is documented as experimental, and Paddle runs are byte-identical to
before.

## Tasks

### 1. Packaging

- [x] 1.1 Add the `docling` extra and extend `[tool.uv] conflicts` to all three extras (D5).
  Add `torch`, `torch.*`, `torchvision`, `torchvision.*`, `transformers`, `transformers.*`,
  `docling_core` and `docling_core.*`
  to the mypy `ignore_missing_imports` override. Re-lock. Verify: `uv lock --check`; `uv sync
  --extra docling` and `--extra gpu` each install on their own; combining them is refused;
  `uv run mypy` passes on the base install; the PR's `licenses` job result is recorded, and if it
  fails on `nvidia-*` or `triton` licenses the owner decides the allowlist (issue #1) before merge.

### 2. Types and protocol

- [x] 2.1 Add `results.py` with `DocumentResult`, `PageResult`, `Block`, `BBox` (D2), and the
  `DocumentEngine` protocol (`batch_size`, `read_pages`) to `engine.py` beside `OcrEngine` (D1).
  `PageResult` has `truncated` and `decode_error` (D2). Verify: unit tests for construction and
  immutability; mypy; no import cycle.
- [x] 2.2 Add the fake Docling engine to `tests/conftest.py`, reusing `FakeEngine`'s colour
  scheme, with options for blocks, truncation, decode errors, a batch size, an error on a chosen
  batch and a model-build counter. Extend the session-end
  check to `torch`, `torchvision`, `transformers` and `docling_core` (R9). Verify: the inner-session
  leak test in `tests/test_entry_point.py` covers one of the new modules.

### 3. Adapter, loader and library calls

- [x] 3.1 Add `docling_engine.py`: device resolution, GPU only (D8, R22), the pinned model load
      (D7), per-page
  density routing, batches of 4 grouped by route and generation with the cap (D6, R11), DocLang
  decoding and `PageResult` building (D4). A page whose cut-off output won't decode gets no blocks
  and stays `truncated`; one that won't decode under the cap gets no blocks and `decode_error`
  (R23). Model calls send stdout to stderr, as `paddle_engine.py` does
  (ADR-0001). Verify: unit tests with fake `torch`, `transformers` and `docling_core` modules, like
  `fake_paddle`, including a decoder that raises with and without the cap, and a run whose pages
  take different routes coming back in page order.
- [x] 3.2 Add `load_document_engine` to `engine.py`, with the R3 error for a missing extra and
  the R21 error for an uncached model offline and the R22 error with no CUDA GPU. Make
  `EngineMissingError`'s docstring engine-neutral; `ENGINE_MISSING_MESSAGE` stays as it is (R1).
  Verify: tests for the missing `docling` extra, R21, R22's first scenario, `on_device` and one
  build per engine (R10).
- [x] 3.3 Add `extract_source` and `extract` to `api.py` (D3): `extract_source` gathers runs of
  `engine.batch_size` pages, calling `on_page` as each joins, and passes each run to `read_pages`;
  `extract` opens the source with `open_source` and calls `extract_source`. Verify: the R13
  scenarios for page order, progress, `on_page` raising and the engine raising on a later batch.
- [x] 3.4 Add `export_document` to `output.py` with the text format only, reusing
  `format_pages` (D3). Verify: golden test on a fake result.

### 4. CLI

- [x] 4.1 Add `--engine`, the `--lang` sentinel default (D10) and the R4 checks before the engine
  loads. Add the keyword-only `document_engine_factory` to `run` and `convert` (D1). The Docling
  path opens the source, builds the engine with `document_engine_factory`, calls `extract_source`,
  then `export_document(result, "text")`, then prints the R18 line for each truncated or
  undecodable page. On the
  Paddle path, the CLI adds the `--engine docling` hint when it catches `EngineMissingError` (R3).
  Verify: tests for R2, both R3 scenarios, R4, R22's second scenario, R18, and the R13 check-first
  (the factory is never called on a bad page) and atomic-write scenarios; all existing
  `tests/test_cli.py` tests pass unchanged (R1).
- [x] 4.2 Add a test that the CLI's Docling output equals `export_document(extract(...), "text")`
  on the same fake engine (ADR-0002). Verify: the test passes.
- [x] 4.3 Add the new public names to `__all__` and the pinned `PUBLIC_API` list in
  `tests/test_entry_point.py`, add the new modules to `NO_PADDLE_SCRIPT`'s imports and `torch`,
  `torchvision`, `transformers`, `docling_core` and `scanscribe.docling_engine` to its leaked list,
  and update the README's "Use as a library" section in the same commit (ADR-0002), marking the
  Docling names experimental (D9). Verify: full check suite from AGENTS.md.
- [x] 4.4 Add decision-log lines for `--engine`, the third extra, the new public names and their
  experimental status (D9). Update `AGENTS.md`: the hard constraint becomes "exactly one of the
  `gpu`, `cpu` or `docling` extras", and the project description names both engines and says Docling
  is GPU-only (D8), and the GPU-else-CPU constraint names Paddle; the `description` in `cli.py`'s
  parser says the same. Draft ADR-0004 as `proposed`, superseding ADR-0001 and amending ADR-0002
  (D11). Verify: links resolve; `uv run .agents/sync_agents.py --check`.

### 5. Real-model checks

- [x] 5.1 Add integration tests marked `model`, skipped unless `SCANSCRIBE_MODEL_TESTS=1`, on 2
  self-made pages: text, truncation flag, offline run (R11, R12). Re-run the Paddle self-made set
  with each extra and diff it against that extra's phase 01 baseline (R1). Verify: the model tests'
  GPU run and each extra's Paddle diff recorded in the demo README with the device for each; Paddle
  diff empty.
