---
phase: 3
title: Structured exports and API docs
status: draft
branch: null
base: null
delivers: [R5, R6, R7, R8]
design_review: { status: changes-requested, rounds: 1, last: 2026-12-08 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 03 · Structured exports and API docs

## Goal

`--format markdown|json|html` works with Docling and is rejected for Paddle. The JSON schema, the
engines' capabilities, installation and offline use are documented, along with the contract for
downstream tools.

## Tasks

### 1. Exports

- [ ] 1.1 Add `export.py` with `export_document` for text, markdown, json and html (D3), using
  each page's `markdown` and `html` from `docling-core` and page markers between pages (R7).
  JSON follows notes.md#d2. Verify: golden tests on fake results, including a paragraphs-only
  page that gains no structure (R8).
- [ ] 1.2 Add `--format`, the R5 check and suffix-by-format output names (R6). The existing output
  path checks apply unchanged. Verify: tests for R5, R6 and an output that would land inside a
  folder input.
- [ ] 1.3 Add `export_document` to `__all__` and the pinned list. Verify: full check suite.

### 2. Documentation

- [ ] 2.1 README: engines and what each supports, the `docling` extra and why it can't be combined
  with Paddle, model caching and offline use, the new options, and the new library calls.
  Verify: every command in the README run once and its device noted.
- [ ] 2.2 Document the JSON schema (`schema_version: 1`) in the README. Verify: one export from a
  self-made page validated against it by hand.
- [ ] 2.3 Add `CHANGELOG.md` with an Unreleased entry for this change, and a decision-log line for
  the third extra and the structured result contract. Verify: links resolve.
- [ ] 2.4 Add `docs/integration.md`: what `scanscribe-mcp` and `mx-knowledge` call, which uv
  settings they must copy (ADR-0003), and one job per process. Verify: read by the owner.
