---
phase: 2
title: Docling engine, selection and text output
status: draft
branch: null
base: null
delivers: [R1, R2, R3, R4, R9, R10, R11, R12, R13]
design_review: { status: changes-requested, rounds: 1, last: 2026-12-08 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 02 · Docling engine, selection and text output

## Goal

`scanscribe --engine docling book.pdf` writes page-marked text using the real model. The typed
results exist, the fake engine covers every behavior in CI, and Paddle runs are byte-identical to
before.

## Tasks

### 1. Packaging

- [ ] 1.1 Add the `docling` extra and extend `[tool.uv] conflicts` to all three extras (D5).
  Re-lock. Verify: `uv lock --check`; `uv sync --extra docling` and `--extra gpu` each install
  on their own; combining them is refused.

### 2. Types and protocol

- [ ] 2.1 Add `results.py` with `DocumentResult`, `PageResult`, `Block`, `BBox` (D2) and the
  `DocumentEngine` protocol (D1). Verify: unit tests for construction and immutability; mypy.
- [ ] 2.2 Add `FakeDocumentEngine` to `tests/conftest.py`, reusing `FakeEngine`'s colour scheme,
  with options for blocks, truncation and a model-build counter. Extend the session-end check to
  `torch`, `transformers` and `docling_core` (R9). Verify: the inner-session leak test in
  `tests/test_entry_point.py` covers one of the new modules.

### 3. Adapter and loader

- [ ] 3.1 Add `docling_engine.py`: device resolution (D8), the pinned model load (D7), per-page
  generation with the cap (D6, R11), DocTags decoding and `PageResult` building (D4), and
  `recognize` returning block texts (D1). Verify: unit tests with fake `torch`, `transformers` and
  `docling_core` modules, like `fake_paddle`.
- [ ] 3.2 Add `load_document_engine` to `engine.py`, with the R3 error for a missing extra.
  Verify: tests for the missing-extra error, `on_device` and one build per engine (R10).
- [ ] 3.3 Add `extract` to `api.py` (D3). It uses the existing `open_source` checks and
  `on_page`. Verify: tests for page order, progress, raising from `on_page`, and a bad page failing
  before the engine loads (R13).

### 4. CLI

- [ ] 4.1 Add `--engine`, change `--lang` to an internal `None` default, and add the R4 checks
  before the engine loads. Verify: tests for R2, R4; all existing `tests/test_cli.py` tests pass
  unchanged (R1).
- [ ] 4.2 Add the new public names to `__all__` and the pinned list in `tests/test_api.py`, and add
  the new modules to the import test in `tests/test_entry_point.py`. Verify: full check suite from
  AGENTS.md.

### 5. Real-model checks

- [ ] 5.1 Add integration tests marked `model`, skipped unless `SCANSCRIBE_MODEL_TESTS=1`, on 2
  self-made pages: text, truncation flag, offline run (R11, R12). Re-run the Paddle self-made set
  and diff it against the pre-plan output (R1). Verify: GPU and CPU runs recorded in the demo
  README with the device for each; Paddle diff empty.
