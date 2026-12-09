---
phase: 1
title: Prototype and benchmark kit
status: in-progress
branch: docs/19-docling-engine-plan
base: 08963f7fcbba9f68867361dba34449de69f4fbb4
delivers: []
design_review: { status: passed, rounds: 3, last: 2026-12-08 }
impl_review: { status: changes-requested, rounds: 1, last: 2026-12-08 }
approved: 2026-12-08
---

# Phase 01 · Prototype and benchmark kit

## Goal

The model's identity, license, revision, prompt, language coverage and resource use are verified
on this machine. A committed kit generates self-made pages and scores any engine's output, and
Paddle's pre-plan output on those pages is stored. No package code changes; whatever the
findings change goes back into the plan through `update`.

## Tasks

### 1. Verify upstream

- [x] 1.1 Check every fact in notes.md#upstream-facts-to-verify against the model card and the
  installed packages, in a throwaway environment outside `uv.lock`. Record the license, the revision
  hash (D7), the prompt and chat template, Python 3.11 and 3.12 support, whether loading needs
  `trust_remote_code` (D7), and the `docling-core` calls that decode DocLang and render one page
  (D4). Verify: notes.md updated, each item marked verified or changed.

### 2. Benchmark kit

- [x] 2.1 Add `docs/demos/2026-12-08-docling-check/make_pages.py` and its `truth.json` format
  (notes.md#benchmark-kit). Reuse the sentences and fonts from the 2026-11-16 generator. It also
  writes the same pages as one image-only PDF. Verify: it generates the set twice with identical
  bytes; a spot check of 3 pages against `truth.json` by eye; the PDF opens with `open_source`
  and has as many pages as the set.
- [x] 2.2 Freeze the JSON export shape (`schema_version: 1`, notes.md#d2) in notes.md. Verify:
  `truth.json` uses the same block fields.
- [x] 2.3 Add `score.py` (notes.md#benchmark-kit). It scores text-format output for WER, CER,
  inserted words and repeated lines (R14, R15, R19, R20), and JSON-format output for the R16
  measures. It prints counts only. Verify: hand-made outputs in both formats, scored perfect
  and with known errors, give the expected numbers.
- [x] 2.4 Add `measure.py` for cold load, warm pages/s and peak RAM and VRAM (R17). Verify: it
  runs on Paddle, and its whole-run wall time for the 14-page 2026-11-16 colour set is within 20% of
  that day's GPU figure (5.7 s). The 9-page English chapter check moves to phase 04 task 1.2.
- [x] 2.5 Run today's `main` with `--extra gpu` and with `--extra cpu` on the self-made set and
  store each extra's default output as its Paddle baseline in the demo folder (R1), since the two
  builds differ slightly. Verify: files committed; the device recorded for each.

### 3. Prototype runs

- [x] 3.1 Run the model through Transformers (D4) on the self-made set, on the GPU only (D8).
  R17 is measured on this set; the local chapter waits for phase 04 (owner's choice). A
  prototype script writes text and JSON in the frozen shapes. Record the R17 measures, whether the
  real `docling-core` decodes a cap-truncated output or raises (R11), the
  densest page's token count and the GPU time for a page that hits the cap (D6), and whether
  batching 2 to 4 pages reaches 1.5× the warm rate (D6). Verify: numbers in the demo README with
  the device for each.
- [x] 3.2 If a Docling release supports this model, run its `DocumentConverter` VLM pipeline on the
  same set and compare (notes.md#d4); otherwise record the Docling version checked. Verify:
  comparison table, or the version and the reason, in the demo README.
- [x] 3.3 Confirm offline operation: a cached run with `HF_HUB_OFFLINE=1` and the network
  disabled (R12), and the error from an empty cache (R21). Verify: commands and results recorded. If
  any R17 limit on the self-made set or the D4 comparison fails, stop and propose `update` before
  phase 02.
