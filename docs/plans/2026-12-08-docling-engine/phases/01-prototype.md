---
phase: 1
title: Prototype and benchmark kit
status: draft
branch: null
base: null
delivers: []
design_review: { status: changes-requested, rounds: 1, last: 2026-12-08 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 01 · Prototype and benchmark kit

## Goal

The model's identity, license, revision, prompt, language coverage and resource use are verified
on this machine. A committed kit generates self-made pages and scores any engine's output. No
package code changes; whatever the findings change goes back into the plan through `update`.

## Tasks

### 1. Verify upstream

- [ ] 1.1 Check every fact in notes.md#upstream-facts-to-verify against the model card and the
  installed packages, in a throwaway environment outside `uv.lock`. Record the license, the
  revision hash (D7), the prompt and chat template, and the `docling-core` calls that decode
  DocTags and export one page (D4). Verify: notes.md updated, each item marked verified or
  changed.

### 2. Benchmark kit

- [ ] 2.1 Add `docs/demos/2026-12-08-docling-check/make_pages.py` and its `truth.json` format
  (notes.md#benchmark-kit). Reuse the sentences and fonts from the 2026-11-16 generator.
  Verify: it generates the set; a spot check of 3 pages against `truth.json` by eye.
- [ ] 2.2 Add `score.py` with WER, CER, inserted words, repeated lines and the R16 measures
  (R14, R15, R16). It prints counts only. Verify: hand-made outputs, scored perfect and with
  known errors, give the expected numbers.
- [ ] 2.3 Add `measure.py` for cold load, warm pages/s and peak RAM and VRAM (R17). Verify: it
  runs on Paddle and reproduces the 2026-11-16 GPU timing within 20%.

### 3. Prototype runs

- [ ] 3.1 Run the model through Transformers (D4) on the self-made set, on the GPU and on the CPU.
  Record the measurements, the longest page's token count (to confirm the D6 cap) and whether
  batching 2 to 4 pages helps (D6). Verify: numbers recorded in the demo README with the device
  for each.
- [ ] 3.2 Run Docling's `DocumentConverter` VLM pipeline on the same set and compare (notes.md#d4).
  Verify: comparison table in the demo README.
- [ ] 3.3 Confirm offline operation: a cached run with `HF_HUB_OFFLINE=1` and the network
  disabled (R12). Verify: the command and its result recorded.
