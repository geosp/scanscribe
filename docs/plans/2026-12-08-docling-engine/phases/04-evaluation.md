---
phase: 4
title: Evaluation and release
status: impl-reviewed
branch: feat/19-docling-evaluation
base: 09d6ab045b0e471200dc8288cb7835ae67ee24e5
delivers: [R14, R15, R16, R17, R19, R20]
design_review: { status: waived, rounds: 3, last: 2026-12-08 }
impl_review: { status: passed, rounds: 1, last: 2026-12-09 }
approved: 2026-12-08
---

# Phase 04 · Evaluation and release

## Goal

Docling and Paddle are scored on the self-made set with the approved thresholds. The results
decide whether the README calls Docling supported or experimental (D9). The release is prepared and
ADR-0004 settled. The local set and the 9-page chapter were dropped on 2026-12-09 (owner's choice;
plan Decision log).

## Tasks

### 1. Runs

- [x] 1.1 Run both engines, each in its own `uv sync --extra` environment, on the self-made set
      (folder and PDF) on the GPU, with `score.py` and `measure.py`. Verify: tables in
      `docs/demos/2026-12-08-docling-check/README.md`, with the device for each row.
- [x] 1.2 Check each of R14 to R17, R19 and R20 against its threshold. Verify: a pass or fail line
  per requirement in the demo README.

### 2. Outcome and release

- [x] 2.1 If all pass, mark Docling as supported in the README and bring its names under semver
  (D9), with a decision-log line; the README says the results come from self-made pages. If any
  fail, keep it experimental, record the findings, and propose an `update`. Verify: README states
  the status and links the results.
- [x] 2.2 Confirm the base install and CI pull no model weights and no engine extra. Verify: a
  clean `uv sync --locked`, then `uv run pytest` with the network blocked, passes.
- [x] 2.3 Confirm both Paddle extras install and run unchanged (R1). Verify: `--extra gpu` and
  `--extra cpu` runs on the self-made set are each byte-identical to that extra's phase 01
  baseline.
- [x] 2.4 Finish ADR-0004 (drafted in phase 02), which supersedes ADR-0001 and amends ADR-0002,
  with the phase 04 outcome for the experimental names (D11). Verify: listed in
  `docs/adrs/README.md`; the owner reviews and accepts it.
- [x] 2.5 Bump the version to `0.3.0` in `pyproject.toml` and `src/scanscribe/__init__.py`, and
  date the CHANGELOG entry. Verify: `tests/test_entry_point.py` passes; full check suite.
- [ ] 2.6 Give the owner the `v0.3.0` tag command. Verify: the command in the PR description.
