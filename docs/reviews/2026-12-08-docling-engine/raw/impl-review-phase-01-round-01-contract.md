## Phase 01 implementation review (contract lens): diff 08963f7..93bd539

Phase 01 has no requirement IDs, so I checked it against the plan's Decisions D2, D3, D4, D6, D7 and D8, the R14 to R17 and R20 definitions the kit has to measure, and tasks 1.1 to 3.3. The diff touches nothing outside `docs/`, so the phase keeps its "No package code changes" promise. I only read the code and ran no scripts. That means none of the numbers in the README were reproduced.

### Major

**M1. `set/pages.pdf` is not committed. It is gitignored, but the README says it is committed and links to it** (tasks 2.1 and 2.5, R1 baselines, Terms "Self-made set")
- **Evidence:**
  - `.gitignore:18` has `*.pdf`, and `git check-ignore` confirms it matches `docs/demos/2026-12-08-docling-check/set/pages.pdf`.
  - `git ls-files` lists only `set/truth.json`.
  - README:29 says "[set/pages.pdf](set/pages.pdf) holds the same 12 pages … Both are committed."
  - README:33 runs `cmp … set/pages.pdf`, and README:117 and :134 run against `set/pages.pdf`.
  - plan.md:88-89 says the set is "committed with their generator, as page images and as one image-only PDF". The PNGs are not committed either (README:29 says so). That contradicts the Terms definition too.
- **Failure scenario:** a fresh checkout, or a phase 02 or 04 reviewer, runs README:33's `cmp`. It fails because the file doesn't exist and the link is dead.
  - The R1 PDF baselines (`baseline/paddle-*-pdf.txt`) can then only be checked against a regenerated PDF.
  - `make_pages.py:24-31` hardcodes Fedora font paths under `/usr/share/fonts`, and the output depends on the locked Pillow version.
  - Phase 02 rewrites `uv.lock` to add the `docling` extra. If that moves Pillow, the regenerated pages differ. Paddle's output then differs from the baseline although Paddle didn't change, and R1's byte-identity check gives a false failure (or forces a re-baseline that hides a real change).
- **Test that would expose it:** run `cmp` (README:33) from a clean checkout. Fixes: un-ignore the file (`!docs/demos/**/set/pages.pdf`, as `!tests/fixtures/**` does) and commit it, or correct the README and the Terms definition.

**M2. score.py's "inserted-word rate" counts alignment insertions, not "output words absent from the ground truth"** (R15, Terms `score.py`)
- **Evidence:**
  - plan.md:93-94 defines the measure as "the inserted-word rate (output words absent from the ground truth)".
  - R15 says "words in Docling's output that aren't in the ground truth must be ≤ 0.5%".
  - `score.py:169` computes `"inserted_rate": word_edits.ins / out_words`, where `ins` comes from a Levenshtein path (`score.py:74-95`).
- **Failure scenario 1 (false failure):** an output that swaps two paragraphs, or interleaves columns, invents no word. The alignment still scores the moved words as insertions plus deletions. The README's Paddle row shows this: 165 of 1,291 "inserted" words (12.78%), all of them words that do appear in the truth.
- **Failure scenario 2 (false pass):** the model writes "eleven" in place of the truth's "seven". The invented word is a substitution, so the inserted-word rate stays 0%. That is the "invented text" R15 is meant to catch.
- **Test that would expose it:** `check_score.py` makes this exact substitution (`check_score.py:503`, `seven`→`eleven`) but only checks the `ins` count. It never checks that an invented substituted word counts toward R15, or that a reorder doesn't.

**M3. The R16 equation score counts equation blocks without matching their content** (R16 "≥ 80% come out as equation blocks")
- **Evidence:** `score.py:253-255` does `eq_ok += min(want_eq, sum(1 for x in blocks if x["kind"] == "equation"))`. Headings, by contrast, are matched by text through `best_match` (`score.py:211`).
- **Failure scenario:** on page 9 the engine labels real equation 1 as a paragraph and labels one intro sentence ("The first rule relates…") as an equation. The page still scores 3/3, so R16 can pass on wrong structure.
- **Test that would expose it:** a `check_score.py` case that relabels one equation as a paragraph and one paragraph as an equation, expecting (5, 6). It would get (6, 6) today.

### Nits

- `prototype.py:218-224` and `check_score.py:468-472`, and `score.py:265` in phase 04 scoring: no phase-01 script writes or reads `decode_error`. notes.md#d2 has frozen it into every JSON page, and task 3.1 asks for "the frozen shapes". A page that fails to decode under the cap comes out as `truncated: false` with `blocks: []` and no stderr line (`prototype.py:173-174`, `:220-221`), so it can't be told apart from an empty page. This is a Nit because every page decoded in the recorded runs.
- `prototype.py:240-243`, `converter.py:295-298` and `check_score.py:465` each rebuild the page-marked text format by hand, while `src/scanscribe/output.py:12` `format_pages` already does it. D3 says the text format "reuses `format_pages`", and prototype.py already imports scanscribe. If `format_pages` changes, the three copies drift and phase-01 scores stop being comparable with phase-04 output. They are byte-equivalent today.
- `prototype.py:181`: `--device` accepts `cpu`, although D8 makes Docling GPU-only. This is a Nit because the README says no CPU run is reported.
- `prototype.py:173`: only `ValueError` is treated as undecodable. Any other exception from `docling-core` kills the run, while R11 and R23 expect the run to go on. This is phase-01 evidence only, but phase 02 should not copy it.
- `prototype.py:38-51`: `KINDS` drops unmapped labels such as `code`, `reference` and `checkbox_*`. Their text disappears from the text output and counts as WER deletions. D2's kind list doesn't cover them. This is a Nit because no such labels appear on the self-made set.
- Cold load is measured to different points for the two engines (R17). `measure.py:328-329` says cold load includes "the first render". prototype.py logs `Processing page N...` before rendering (`prototype.py:205-206`), while Paddle's `on_page` fires after rendering (`src/scanscribe/api.py:31-33`). The difference is small.
- `measure.py:421`: peak RAM is `RUSAGE_CHILDREN` `ru_maxrss`. That includes the poller's own `nvidia-smi` children (not part of the measured tree) and leaves out grandchildren nobody waited for. notes.md says "the largest process in the tree". The figures are probably unaffected.
- Task 2.3 coverage in `check_score.py:511-518`: it checks WER and the S, D and I counts, but not CER under errors, the `inserted_rate` value or the per-page rates. The task asks for "expected numbers" for WER, CER and inserted words.
- `make_pages.py:24-31`, `:40-165` copies the 2026-11-16 sentences and font paths (`docs/demos/2026-11-16-ocr-check/make_pages.py:19-37`) instead of importing them. Task 2.1 says "Reuse". `score.py` is a rewrite, not an extension of `docs/demos/2026-11-16-ocr-check/score.py` as notes.md#benchmark-kit says. Both are frozen demo artifacts, so drift does little harm.
- Baseline files end without a trailing newline (for example, the tail of `baseline/paddle-gpu-pdf.txt`). I couldn't confirm from the diff that they are exactly what the CLI writes. Phase 02's R1 check should compare against the CLI's own `-o` output, not stdout.

### Promise to enforcement map

| Promise | Where it's met | How it's checked |
| --- | --- | --- |
| D7 revision pin, no `trust_remote_code` | `prototype.py:36`, `:63-67` | No test; README run evidence only |
| D4 Transformers route: density router, `<doclang>` prompt, `.to(device)`, `DocLangDocDeserializer` | `prototype.py:68`, `:77`, `:93-100`, `:172` | Run evidence only |
| D6 batches by route, 8,192 cap, page order | `prototype.py:182`, `:201-236` | Run evidence only; batch 4 isn't the script's default (`--batch 1`), which is fine for a prototype |
| D2 block shape | `prototype.py:155-165`, `make_pages.py:321-323` | Same field order in both; `decode_error` missing (Nit) |
| R17 measures | `measure.py` | Task 2.4 Paddle timing cross-check |
| R20 repeat count | `score.py:98-105`, `:161` | `check_score.py:515` |
| R16 measures | `score.py:189-266` | `check_score.py:520-558`; equations weak (M3) |
| R14 and R19 WER | `score.py:167` | `check_score.py:517` |
| R15 | `score.py:169` | Definition mismatch (M2) |
| No package code changes | `git diff --name-only` shows only `docs/` | — |

### Files relevant to the findings
- /home/geo/develop/projects/scanscribe/.gitignore
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/README.md
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/score.py
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/check_score.py
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/prototype.py
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/converter.py
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/measure.py
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/make_pages.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/output.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
