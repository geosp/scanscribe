---
phase: 3
title: Structured exports and docs
status: in-progress
branch: feat/19-docling-exports
base: 8e4c97538b96692f459c5c40d03a7a88cd0f80fe
delivers: [R5, R6, R7, R8]
design_review: { status: passed, rounds: 3, last: 2026-12-08 }
impl_review: { status: changes-requested, rounds: 1, last: 2026-12-09 }
approved: 2026-12-08
---

# Phase 03 · Structured exports and docs

## Goal

`--format markdown|json|html` works with Docling and is rejected for Paddle. The JSON schema, the
engines' capabilities, installation and offline use are documented, along with the contract for
downstream tools.

## Tasks

### 1. Exports

- [x] 1.1 Fill each page's `markdown` and `html` in the Docling adapter: render the decoded page
  with docling-core, page headers and footers included, and keep only the fragment inside
  `<body>` for `html` (D2, notes.md#d2). A page that decodes but won't render keeps its blocks,
  with `markdown` and `html` left `None`, and a Markdown or HTML run names it on stderr (impl
  review F134). Verify: fake-Docling tests that both strings reach the page's `PageResult` and
  that a render failure keeps the blocks.
- [x] 1.2 Extend `export_document` in `output.py` with markdown, json and html (D3), using each
  page's `markdown` and `html` from `docling-core` and page markers between pages (R7, syntax in
  notes.md#d2). JSON follows the shape frozen in phase 01 (notes.md#d2), with each block's page
  number. A page whose `markdown` or `html` is `None` exports as its page marker only (R8).
  Verify: golden tests on fake results, including a paragraphs-only page that gains no
  structure (R8); a test, gated with the model tests on `SCANSCRIBE_MODEL_TESTS=1` because R9's
  session-end check fails any other run that imports docling-core, that decodes a hand-written
  paragraphs-only DocLang page through the adapter's `decode` with the real `docling-core` and
  checks its Markdown and HTML gain no heading, table or box (R8), run once in a `docling`
  environment.
- [x] 1.3 Add `--format`, the R5 check and suffix-by-format output names (R6). The existing output
  path checks apply unchanged. Extend the CLI-vs-library test (phase 02, 4.2) to every format.
  Verify: tests for R5, R6 and an output that would land inside a folder input.
- [x] 1.4 Confirm `score.py` reads the exporter's JSON unchanged. Verify: it scores one fake
  export.

### 2. Documentation

- [x] 2.1 README: engines and what each supports, the `docling` extra and why it can't be combined
  with Paddle, model caching and offline use, the GPU worst case per capped page (D6), that Docling
  needs an NVIDIA GPU on Linux (D8), where the model weights are cached and how to delete them, and
  the new options. Replace the "two extras" sentence in "depend on scanscribe from another uv
  project" with the settings to copy, adding the three-extra `conflicts` rule for a project that
  offers Docling (notes.md#downstream). Verify: every command in the README run once and
  its device noted.
- [x] 2.2 Document the JSON schema (`schema_version: 1`) in the README. Verify: one export from a
  self-made page validated against it by hand.
- [x] 2.3 Add `CHANGELOG.md` with an Unreleased entry for this change, and a decision-log line for
  `--format` and the JSON contract. Verify: links resolve.
- [x] 2.4 Add `docs/integration.md`: what `scanscribe-mcp` and `mx-knowledge` call, which uv
  settings they must copy (ADR-0003), one job per process, and which format `study-book-chapter`
  should read (markdown, with page markers). Verify: read by the owner.
