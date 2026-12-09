---
phase: 4
title: Evaluation and release
status: in-progress
branch: feat/19-docling-evaluation
base: 09d6ab045b0e471200dc8288cb7835ae67ee24e5
delivers: [R14, R15, R16, R17, R19, R20]
design_review: { status: waived, rounds: 3, last: 2026-12-08 }
impl_review: { status: none, rounds: 0, last: null }
approved: 2026-12-08
---

# Phase 04 · Evaluation and release

## Goal

Docling and Paddle are scored on the self-made and local sets with the approved thresholds. The
results decide whether the README calls Docling supported or experimental (D9). The release is
prepared and ADR-0004 settled.

## Tasks

### 1. Runs

- [ ] 1.1 The owner writes and checks the local set's ground truth in `in/`
      (notes.md#benchmark-kit).
  Verify: page count and languages listed in the demo README, with no book text.
- [ ] 1.2 Run both engines, each in its own `uv sync --extra` environment, on both sets on the GPU,
      with `score.py` and
  `measure.py`. Include the 9-page English chapter timing against 2026-11-16 (from phase 01 task
  2.4). Verify: tables in `docs/demos/2026-12-08-docling-check/README.md`, with the
  device for each row.
- [ ] 1.3 Check each of R14 to R17, R19 and R20 against its threshold. Verify: a pass or fail line
  per requirement in the demo README.

### 2. Outcome and release

- [ ] 2.1 If all pass, mark Docling as supported in the README and bring its names under semver
  (D9), with a decision-log line. If any fail, keep it experimental, record the findings, and
  propose an `update`. Verify: README states the status and links the results.
- [x] 2.2 Confirm the base install and CI pull no model weights and no engine extra. Verify: a
  clean `uv sync --locked`, then `uv run pytest` with the network blocked, passes.
- [x] 2.3 Confirm both Paddle extras install and run unchanged (R1). Verify: `--extra gpu` and
  `--extra cpu` runs on the self-made set are each byte-identical to that extra's phase 01
  baseline.
- [ ] 2.4 Finish ADR-0004 (drafted in phase 02), which supersedes ADR-0001 and amends ADR-0002,
  with the phase 04 outcome for the experimental names (D11). Verify: listed in
  `docs/adrs/README.md`; the owner reviews and accepts it.
- [ ] 2.5 Bump the version to `0.3.0` in `pyproject.toml` and `src/scanscribe/__init__.py`, and
  date the CHANGELOG entry. Verify: `tests/test_entry_point.py` passes; full check suite.
- [ ] 2.6 Give the owner the `v0.3.0` tag command. Verify: the command in the PR description.
