---
phase: 4
title: Evaluation against thresholds
status: draft
branch: null
base: null
delivers: [R14, R15, R16, R17]
design_review: { status: changes-requested, rounds: 1, last: 2026-12-08 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 04 · Evaluation against thresholds

## Goal

Docling and Paddle are scored on the self-made and local sets with the approved thresholds. The
results decide whether the README calls Docling supported or experimental.

## Tasks

### 1. Runs

- [ ] 1.1 The owner writes and checks the local set's ground truth in `in/` (notes.md#benchmark-kit).
  Verify: page count and languages listed in the demo README, with no book text.
- [ ] 1.2 Run both engines on both sets on the GPU, and Docling on the CPU, with `score.py` and
  `measure.py`. Verify: tables in `docs/demos/2026-12-08-docling-check/README.md`, with the
  device for each row.
- [ ] 1.3 Check each of R14 to R17 against its threshold. Verify: a pass or fail line per
  requirement in the demo README.

### 2. Outcome

- [ ] 2.1 If all pass, mark Docling as supported in the README. If any fail, mark it experimental,
  record the findings, and propose an `update`. Verify: README states the status and links the
  results.
- [ ] 2.2 Confirm the base install and CI still pull no model weights and no engine extra.
  Verify: a clean `uv sync --locked` followed by `uv run pytest` with the network blocked passes.
- [ ] 2.3 Confirm both Paddle extras install and run unchanged next to this release (R1).
  Verify: `--extra gpu` and `--extra cpu` runs on the self-made set are byte-identical to before.
