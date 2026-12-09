# Reviews · Granite Docling 500M as a second, selectable engine

## 2026-12-08 · design-review · plan · round 1 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅, but it read the saved codebase-fit report (rule 3 breach; its findings cite their own code evidence) (commit 6da95bf; summary in docs/reviews/2026-12-08-docling-engine/design-review-01.md; reports in raw/, the zoom-out one re-typed after save-report refused it).

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F1 | Major | zoom out, codebase fit, fresh reader | Docling text path undecided: D1's `recognize` goes through `ocr_source`, which drops `truncated`, has no home for R11's stderr report and lets `transcribe(columns=2)` feed half-pages; `export_document` text arrives only in phase 03; Summary diagram disagrees with D1 (D1, D3, R4, R11, Summary) | fixed: D1, D3, R18, Summary diagram; phase 02 tasks 3.4, 4.1 |
| F2 | Major | codebase fit, zoom out | Phase 02 Task 4.1's `--lang` `None` default breaks `tests/test_cli.py:36-44` `test_defaults`, yet its Verify says all tests pass unchanged (Task 4.1, R1) | fixed: D10 (sentinel default, owner's choice); phase 02 task 4.1 |
| F3 | Major | codebase fit, zoom out | How the CLI gets a Docling engine and how tests inject a fake is undecided: `run(argv, engine_factory)` takes one Paddle-shaped `EngineFactory` (public) (D1, Task 4.1, R2, R4) | fixed: D1 (keyword-only `document_engine_factory`), notes#d1; phase 02 task 4.1 |
| F4 | Major | codebase fit, zoom out | JSON needs engine name, model revision and per-block page number, which `DocumentResult`/`Block`/`export_document` don't hold; types freeze in phase 02 (D2, D3, R7, notes#d2) | fixed: D2 (`engine`, `model_revision`, page from `PageResult`), notes#d2 JSON shape |
| F5 | Major | codebase fit, zoom out | A second protocol and a third install command contradict ADR-0001 without an Open question or superseding ADR (D1, R3, Open questions) | fixed: Open questions (ADR-0004 supersedes ADR-0001); phase 04 task 2.4 |
| F6 | Major | codebase fit, zoom out | No task adds the mypy `ignore_missing_imports` override for torch, transformers, docling_core; strict CI mypy fails (Phase 02 Tasks 1.1/3.1, pyproject.toml:73-76) | fixed: phase 02 task 1.1 |
| F7 | Major | codebase fit | `score.py`'s input format for R16 structure checks is undefined; phase 01 builds it before any export format exists (Phase 01 Task 2.2, R16) | fixed: notes#benchmark-kit (text and JSON inputs); phase 01 tasks 2.2, 2.3; phase 03 task 1.3 |
| F8 | Major | zoom out | Two Risks are only detected, not mitigated: no response if speed/VRAM fail in phase 01; token cap bounds tokens not time, and no runtime repeat check (Risks, D6, R11, R17) | fixed: Risks, D6, Non-goals (cap only at run time); phase 01 tasks 3.1, 3.3 |
| F9 | Major | zoom out, fresh reader | Public Docling names are semver-frozen in phase 02 before phase 04 decides support; `v0.3.0` tagged either way; no version-bump task; rollback omits revert order, re-lock, `conflicts` rule and scanscribe-mcp (Rollout & rollback, Summary, Risks) | fixed: D9, Rollout & rollback, Summary; phase 04 tasks 2.1, 2.5, 2.6 |
| F10 | Major | fresh reader | Summary omits the R4 restriction (`--columns` > 1 and explicit `--lang` rejected with Docling) (Summary, R4) | fixed: Summary |
| F11 | Major | fresh reader | Undefined load-bearing terms: check-first, the fake Docling engine, the `update` state, `recognize`/`transcribe` (Terms, D1, D3, R2, R11, R13, Risks) | fixed: Terms |
| F12 | Major | fresh reader | In a docling-only environment the default `paddle` engine is absent, so a bare run fails; unaddressed (D5, R2, R3) | fixed: R3 second scenario; phase 02 task 3.2 |
| F13 | Major | fresh reader | R14 "below 3% overall" is ambiguous (per set or pooled) and Paddle's baseline isn't given (R14) | fixed: R14 per set, split into R14 and R19; notes#thresholds (baseline measured per set) |
| F14 | Major | fresh reader | R12 "never sends page data off the machine" has no mechanism or test; first download and offline cache miss unstated (R3, R12) | fixed: R12, new R21, D7; phase 01 task 3.3; phase 02 task 3.2 |
| F15 | Major | fresh reader | R13 names seven contracts but tests only check-first (R13) | fixed: R13 scenarios |
| F16 | Nit | structure | plan.md has 302 body lines (budget 250); move evidence to notes.md | accepted: 352 lines after round-1 fixes split requirements and added Terms; evidence is already in notes.md |
| F17 | Nit | codebase fit, zoom out, fresh reader | Assumption "3.11 floor from #12 merged before phase 02" is stale: already in main via #13 (Assumptions) | fixed: Assumptions |
| F18 | Nit | codebase fit, zoom out | Decision-log line and README "Use as a library" update come in phase 03, after phase 02 adds the CLI options and public names (Phase 03 Tasks 2.1/2.3) | fixed: phase 02 tasks 4.3, 4.4 |
| F19 | Nit | zoom out | `DocumentEngine` belongs beside `OcrEngine` in engine.py, not results.py (circular-import risk) (Phase 02 Task 2.1) | fixed: D1; phase 02 task 2.1 |
| F20 | Nit | zoom out | New export.py splits formatting from `format_pages` in output.py; colocate or justify (Phase 03 Task 1.1) | fixed: D3 (`output.py`, no `export.py`); phase 02 task 3.4; phase 03 task 1.1 |
| F21 | Nit | zoom out | No task captures the Paddle pre-plan baseline that Phase 02 Task 5.1 and Phase 04 Task 2.3 compare against | fixed: phase 01 task 2.5; notes#benchmark-kit |
| F22 | Nit | zoom out | No Docling CLI-vs-library equality test, which ADR-0002 expects (Phases 02/03) | fixed: phase 02 task 4.2; phase 03 task 1.2 |
| F23 | Nit | zoom out | Nothing says how `study-book-chapter`, the motivating consumer, adopts structured output (Why, Phase 03 Task 2.4) | fixed: Non-goals; phase 03 task 2.4 |
| F24 | Nit | codebase fit | Phase 04 Task 2.2 blocks the network for `uv sync --locked` too; block it only for pytest | fixed: phase 04 task 2.2 |
| F25 | Nit | fresh reader | Summary cites R6/R7 for "Docling only" (rule is R5), omits `export_document`/`DocumentEngine` and phases 02/03 (Summary) | fixed: Summary |
| F26 | Nit | fresh reader | Minor terms undefined: `InputError`, `on_device`, `PageSource`, `open_source`/`ocr_source`/`format_pages`, local English chapter, `score.py` path, `study-book-chapter`, `mx-knowledge`, gpu/cpu as Paddle builds, `Using device:` line (Terms) | fixed: Terms |
| F27 | Nit | fresh reader | R15 set unnamed; R17 CPU "completes" unbounded; D4/D6 comparisons lack decision criteria; `Block.level`/`rows` missing from Terms; phases not mapped to requirements in plan.md | fixed: R15 per set, R17 CPU ≤ 30 min, D6 batching criterion, D4 links its criterion, Terms (Block), Phases table Delivers |
| F28 | Nit | fresh reader | Readability: long sentences in D1/D4; "runs off" with two colons in Summary; D5 "one engine build"; multi-rule R3, R4, R9, R11, R14, R15, R17; R5 and R11 scenarios miss the message/stderr; repeated "no DocTags parser" and "nothing changes for Paddle users" | fixed: Summary, D1, D4, D5, R5, R11/R18, R14/R19, R15/R20, R17 scenarios, Non-goals; accepted: R4 and R9 state one rule with two conditions |

## 2026-12-08 · design-review · plan · round 2 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (commit 10e6933; reviewers told not to open docs/reviews/ or reviews.md; summary in docs/reviews/2026-12-08-docling-engine/design-review-02.md; reports in raw/, all saved by save-report).

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F29 | Major | codebase fit, zoom out | CLI cannot keep check-first with Docling: `extract(path, engine)` needs a built engine; no source-level function like `ocr_source` (cli.py:117-122); R13 scenario 1 and phase 02 task 3.3 untestable (D3, R13, P02 3.3/4.1/4.2) | fixed: D3 (`extract_source`), D1, Summary diagram, R13; phase 02 tasks 3.3, 4.1 |
| F30 | Major | codebase fit, fresh reader | D9's experimental names in `__all__` contradict ADR-0002 (semver for all of `__all__`), not in Open questions; ADR-0004 only drafted in phase 04 while code departs from ADR-0001/0002 from phase 02 (D9, Open questions, P04 2.4) | fixed: D9, Open questions (ADR-0004 drafted in phase 02, amends ADR-0002); phase 02 task 4.4; phase 04 task 2.4 |
| F31 | Major | codebase fit, zoom out | Phase 01 task 2.5 stores only a GPU Paddle baseline; phase 04 task 2.3 compares the CPU run to it, and Paddle GPU/CPU outputs differ | fixed: R1; phase 01 task 2.5 (gpu and cpu baselines); phase 02 task 5.1; phase 04 task 2.3; notes#benchmark-kit |
| F32 | Major | codebase fit | R1 "existing suite runs unchanged" contradicts phase 02 task 4.3, which must edit `PUBLIC_API` and `NO_PADDLE_SCRIPT` in tests/test_entry_point.py (R1) | fixed: R1 first scenario |
| F33 | Major | zoom out, codebase fit | Phase 02 task 3.2 changes public `ENGINE_MISSING_MESSAGE` to name a CLI flag, seen by library callers; contradicts R1 (R3, P02 3.2) | fixed: R3 second scenario; phase 02 tasks 3.2, 4.1 (hint added in the CLI) |
| F34 | Major | codebase fit | AGENTS.md hard constraint "exactly one OCR engine build: gpu or cpu" and project description not updated; Impact omits AGENTS.md (D5) | fixed: Impact, Rollout & rollback; phase 02 task 4.4 |
| F35 | Major | codebase fit | Required `licenses` job (ci.yml:189-207) will likely fail on torch's nvidia-*/triton deps; phase 02 task 1.1 doesn't address it (D5, P02 1.1) | fixed: Risks; phase 02 task 1.1 |
| F36 | Major | zoom out | No defined behavior when `docling-core` can't decode a cap-truncated DocTags string; an exception would abort the whole run (R11, D4, D6, P01, P02 3.1) | fixed: R11 (fallback and scenario); phase 01 task 3.1; phase 02 task 3.1 |
| F37 | Major | zoom out | Phase 01 resource gate runs on the self-made set, R17 is judged on the local chapter; dense real pages may cost more (Risks, R17, P01 3.1/3.3) | fixed: R17, Risks; phase 01 tasks 3.1, 3.3 |
| F38 | Major | fresh reader | Summary "04 scores Docling (R14 to R20)" includes R18 and hides that R17 is also a phase-01 gate (Summary) | fixed: Summary |
| F39 | Major | fresh reader | Summary omits the phase-01 stop gate and the return to `update` after a phase-04 failure (Summary, Risks) | fixed: Summary |
| F40 | Major | fresh reader | Summary omits local/offline inference (R12, R21) (Summary) | fixed: Summary |
| F41 | Major | fresh reader | `score.py`'s measures (inserted-word rate, repeated lines, R16 structure scores) are defined only in notes; R20 "the repeat check" names no tool (Terms, R15, R16, R20) | fixed: Terms (`score.py`), R20 |
| F42 | Major | fresh reader | Terms says loaders print the device when no `on_device`; R18 says "the library never prints" (Terms, R18, D8) | fixed: Terms (Docling engine), R18 |
| F43 | Major | fresh reader | R14 compares both engines, but D5 allows only one per environment; the benchmark's switching is undescribed (R14, D5) | fixed: R14; phase 04 task 1.2; notes#benchmark-kit |
| F44 | Major | fresh reader | Non-goals exclude changes in `scanscribe-mcp`, yet rollback says it "restores its copy" of the conflicts rule (Non-goals, Rollout & rollback) | fixed: Rollout & rollback |
| F45 | Nit | codebase fit | Phase 02 task 4.3 points to `tests/test_api.py`; the pinned list is `PUBLIC_API` in tests/test_entry_point.py:41 | fixed: phase 02 task 4.3 |
| F46 | Nit | codebase fit | Markdown/HTML page-marker syntax undefined; R7 golden test and `study-book-chapter` depend on it (R7, P03 1.1, notes#d2) | fixed: notes#d2 (page markers); phase 03 task 1.1 |
| F47 | Nit | codebase fit | notes#thresholds cites 0.9998 similarity as Paddle accuracy; it compares prototype vs scanscribe | fixed: notes#thresholds |
| F48 | Nit | codebase fit | Phase 01 task 2.4 compares split cold/warm figures with 2026-11-16 whole-run times | fixed: phase 01 task 2.4 |
| F49 | Nit | codebase fit | D5: PyPI Windows torch is CPU-only; README says GPU build supports Windows | fixed: D5; notes#upstream-facts-to-verify; phase 03 task 2.1 |
| F50 | Nit | codebase fit | Phase 02 task 3.1 omits redirecting model stdout to stderr as paddle_engine.py:47,53 does (ADR-0001) | fixed: phase 02 task 3.1 |
| F51 | Nit | zoom out | notes#benchmark-kit: Paddle baseline "today's `--format text`" — `--format` doesn't exist on main | fixed: notes#benchmark-kit |
| F52 | Nit | zoom out | Rollback omits the model weights left in the Hugging Face cache | fixed: Rollout & rollback; phase 03 task 2.1 |
| F53 | Nit | zoom out | D7/phase 01 task 1.1 don't record whether `trust_remote_code` is needed (code-execution boundary) | fixed: D7, Risks; phase 01 task 1.1; notes#upstream-facts-to-verify |
| F54 | Nit | zoom out | `EngineMissingError` docstring (engine.py:43) names only Paddle; no task updates it | fixed: phase 02 task 3.2 |
| F55 | Nit | zoom out | HTML format and `PageResult.html` have no stated consumer (Summary, D2) | contested: issue #19 asks for "Markdown, JSON and HTML exports"; Summary now cites it |
| F56 | Nit | fresh reader | Summary: only an explicit `--lang` is rejected; text format and `--format` default unstated | fixed: Summary |
| F57 | Nit | fresh reader | Undefined terms: job (D6), `test_defaults` (D10), atomic output write (R13), warm rate / cached cold load (R17), `rows`/`BBox` shape (D2), decision log path, "the owner" | fixed: Terms (job, atomic output write, owner, decision log), D10 (`test_defaults`), R17 (warm rate, cold load); `rows`/`BBox` stay in notes#d2 |
| F58 | Nit | fresh reader | Unstated intents: no Docling `transcribe` counterpart (D3); text format marks truncation only on stderr (D3/R18); R9 detection via the session-end check; R8 vs `docling-core` renderers; CER unused | fixed: D3 (no Docling `transcribe`), R18, R9, R8; CER dropped from Terms |
| F59 | Nit | fresh reader | Readability: requirement IDs out of order; rereads in Terms (Docling engine), D1, D6, D10; repeats (R12/D7, D2/R7, experimental ×3); multi-rule R12, R13, R16, R17, R18 | fixed: Terms, D1, D6, D10 rewordings, D7/R12 and D2/R7 repeats; accepted: requirement ID order (renumbering ripples through every phase) and multi-condition requirements (each condition has its own scenario) |

## 2026-12-08 · approved · plan (phases 01 to 04)

## 2026-12-08 · design-review · plan · round 3 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (commit aee415b, after phase 01's runs and the owner's three decisions; reviewers told not to open docs/reviews/ or reviews.md; summary in docs/reviews/2026-12-08-docling-engine/design-review-03.md; reports in raw/, all saved by save-report).

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F60 | Blocker | codebase fit, zoom out | D1's per-page `read_page` and D3's per-page `extract_source` loop cannot express D6's batches of 4 grouped by route; order, `on_page` timing and a failure on page 2 of a batch are undefined (D1, D3, D6, R2, R10, R13) | fixed: D1 (`read_pages`, `batch_size`), D3, D6, R13, Terms; phase 02 tasks 2.1, 2.2, 3.3 |
| F61 | Major | all three | Warm rate defined inconsistently (R17, Terms, notes); `measure.py` times "Processing page" gaps, which batching makes meaningless | fixed: R17, notes#benchmark-kit, `measure.py` (all pages over wall − cold load); demo README rates recomputed |
| F62 | Major | codebase fit | A decode failure that did not hit the token cap has no defined behavior (R11, D6) | fixed: new R23 (`decode_error`), D2, R18, notes#d2; phase 02 tasks 2.1, 2.2, 3.1, 4.1 |
| F63 | Major | codebase fit | R8 is tested only against fakes, never against the real docling-core renderer (R8, P03) | fixed: R8 second scenario; phase 03 task 1.1 (real `docling-core` test) |
| F64 | Major | zoom out, fresh reader | Risks bullet on R17 still describes the old single-page rate and the local chapter in phase 01 | fixed: Risks |
| F65 | Major | fresh reader | Summary omits batching, per-batch cancellation and ADR-0004 | fixed: Summary |
| F66 | Major | fresh reader | R13 "cancellation as with Paddle" contradicts D6's per-batch cancellation | fixed: R13 |
| F67 | Major | all three | Phases table and status stale: phase 01 shown as draft 0/9 | fixed: Phases table |
| F68 | Major | fresh reader | D7 and Assumptions lack phase 01's recorded results: revision hash, `trust_remote_code` not needed, Python 3.11 and 3.12 | fixed: D7, Assumptions |
| F69 | Major | fresh reader | R7 page markers not defined in plan.md | fixed: R7 |
| F70 | Major | fresh reader | R14 does not say which Paddle baseline (gpu or cpu extra) | fixed: R14 |
| F71 | Major | fresh reader | "Density router" and "route" not in Terms | fixed: Terms (density router, route) |
| F72 | Nit | codebase fit | Open questions says "None" while D11 depends on the owner settling ADR-0004 in phase 04 | contested: D11 records the owner's decision; nothing is left to ask |
| F73 | Nit | codebase fit | AGENTS.md GPU-else-CPU rule and cli.py:34 description need updating for GPU-only Docling (P02 4.4) | fixed: phase 02 task 4.4 |
| F74 | Nit | codebase fit | `NO_PADDLE_SCRIPT` leaked-module list should add torch, transformers, docling_core and `scanscribe.docling_engine` (P02 4.3) | fixed: phase 02 task 4.3 |
| F75 | Nit | zoom out | R1 should name the CLI hint on a base install as its one exception | fixed: R1 |
| F76 | Nit | zoom out | README.md:152 "two extras" sentence not in any task (P03 2.1) | fixed: phase 03 task 2.1 |
| F77 | Nit | zoom out | Rollback omits ADR-0004 and the decision-log lines | fixed: Rollout & rollback |
| F78 | Nit | fresh reader | Minor undefined terms (DocLang, content layers, cap, gpu/cpu extras) | fixed: Terms (density router, route); accepted: DocLang, cap and the extras are defined in Terms, D6 and D5 |
| F79 | Nit | fresh reader | D11 credits the third extra to D1; it is D5 | fixed: D11 |
| F80 | Nit | fresh reader | Plan doesn't say heading levels are kept as the model gives them | fixed: D2 |
| F81 | Nit | fresh reader | D3 doesn't say which block texts become text lines (headers, footers) | fixed: D3 |
| F82 | Nit | fresh reader | Readability: D6 hard to parse; repeated facts | fixed: D6 (split into paragraphs; rejected alternatives in notes#d6) |
| F83 | Nit | fresh reader | Summary doesn't name the self-made measurement set | fixed: Summary |

Round 3 fixes applied as proposed by the owner, 2026-12-08. Every reviewer completed and no Blocker
or Major is open: `design_review` is `passed` on the plan and every phase.

## 2026-12-08 · impl-review · phase 01 · round 1 · changes-requested
Diff base: 08963f7 (phase base) .. 93bd539 (frozen). Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (told not to open docs/reviews/ or reviews.md; summary in docs/reviews/2026-12-08-docling-engine/impl-review-phase-01-round-01.md; reports in raw/, all saved by save-report).

| ID | Sev | Lens | Concerns | Finding | Resolution |
| --- | --- | --- | --- | --- | --- |
| F84 | Major | contract, failure | Task 2.1, R1 | `set/pages.pdf` is gitignored (`*.pdf`) and not committed; README says it is and its `cmp` check fails on a clean checkout | fixed: `.gitignore` exception; `set/pages.pdf` committed; README `cmp` loop over every file |
| F85 | Major | scope | Task 2.5, R1 | Folder baselines depend on PNGs regenerated from system fonts; a font update breaks R1's byte check without a code change | fixed: 12 PNGs committed in `set/`; README measure command uses `set/` |
| F86 | Major | contract, scope | R15 | Inserted-word rate counts alignment insertions; a reorder counts, an invented substitute word ("eleven" for "seven") and extra pages don't | fixed: `score.py` `inserted()`; check_score cases "inserted words", "inserted rate", "text moved" |
| F87 | Major | scope | R20 | Repeat check is per line, but Docling writes a paragraph per line; a loop inside one paragraph scores 0 | fixed: `score.py` `longest_phrase_repeat()`; check_score "loop in a paragraph"; R20 and Terms updated |
| F88 | Major | all three | D2, R23 | Prototype, converter, `score.py` and `check_score.py` ignore `decode_error`; an undecodable page looks empty, with no stderr line | fixed: prototype/converter write `decode_error` and a stderr line; `score.py` counts it; check_score "undecodable pages" |
| F89 | Major | contract, scope | R16 | Equation score counts equation blocks per page without matching content | fixed: `score.py` matches equations by words; check_score equation and paragraph swap kinds |
| F90 | Major | failure | R17 | `measure.py` prints a normal row for a failed run; the exit code goes only to stderr | fixed: `measure.py` Exit column, no rates on failure; checked with a failing command |
| F91 | Nit | contract | D8 | `prototype.py --device` accepts `cpu` | fixed: `prototype.py --device` takes only `cuda` |
| F92 | Nit | contract, failure, scope | R11, R23 | Only `ValueError` is caught and `blocks_from` sits outside the `try`; another error ends the run | fixed: `prototype.decode` catches every decode and block-building error |
| F93 | Nit | contract | D2 | `KINDS` drops unmapped labels (`code`, `reference`, `checkbox_*`), losing their text | fixed: unmapped labels with text become paragraphs (checked on a code item) |
| F94 | Nit | contract | D3 | Prototype, converter and `check_score.py` rebuild the text format by hand instead of `format_pages` | fixed: prototype, converter and check_score use `format_pages`; text output byte-identical to the earlier runs |
| F95 | Nit | contract | R17 | Cold load stops before the render in the prototype, after it for Paddle | accepted: under 0.1 s |
| F96 | Nit | contract, failure, scope | R17 | Peak RAM from `RUSAGE_CHILDREN` includes nvidia-smi and misses unreaped grandchildren; docstring says "largest process in the tree" | fixed: `measure.py` docstring and notes#benchmark-kit |
| F97 | Nit | contract | Task 2.3 | `check_score.py` doesn't check CER, `inserted_rate` or per-page rates under errors | fixed: check_score checks CER, inserted rate and per-page WER and CER under errors |
| F98 | Nit | contract | Task 2.1 | `make_pages.py` copies the 2026-11-16 sentences and fonts; `score.py` rewrites rather than extends the old scorer | accepted: frozen demo files; notes#benchmark-kit says score.py replaces the old scorer |
| F99 | Nit | contract | R1 | Baselines lack a trailing newline; unclear they match the CLI's `-o` output | contested: `format_pages` adds no trailing newline (output.py:18), so the baselines match the CLI output |
| F100 | Nit | failure | Task 3.1 | Prototype saves nothing until the end and writes three files non-atomically; `make_pages.py` doesn't clear its folder | accepted: demo-only; phase 02 uses `write_atomic` |
| F101 | Nit | failure | R17 | `measure.py` blocks while a grandchild holds stderr; overlapping runs share output paths | accepted: demo-only |
| F102 | Nit | scope | D6 | Worst case measured with an unrecorded batch size; a 4-page batch with one capped page not measured | fixed: GPU run, batch of 4 all forced to the cap: 105.4 s, 2.64 GB; README |
| F103 | Nit | scope | D6, R17 | Route per page not recorded; real pages may split batches by route and lower the rate | fixed: README records that all 12 pages took the coarse route; phase 04 records routes |
| F104 | Nit | scope | R16 | Footnote word pool rebuilt per truth footnote, so two footnotes can claim the same words | fixed: one footnote pool per page; check_score "one pool per page" |
| F105 | Nit | scope | R15, R20 | A repeated `--- Page N ---` marker overwrites the earlier page in `split_text_output` | fixed: a repeated page marker adds to that page; check_score "duplicate page" |
| F106 | Nit | scope | R16 | One output table can match several truth tables | accepted: one table per page in the set |
| F107 | Nit | scope | R17 | VRAM peak is sampled every 0.2 s, a lower bound | accepted: README and `measure.py` say the VRAM peak is a lower bound |

Fixes applied as proposed by the owner, 2026-12-08. Each scorer fix was checked by reverting it:
its check_score case then fails. Every reviewer completed and no Blocker or Major is open:
`impl_review` is `passed`. F87 changes R20's wording, so the plan and phase 04 are back to
`design_review: changes-requested`.

## 2026-12-08 · design-review waived · plan and phase 04 (R20 change)
The phase 01 impl review fix F87 made R20 stricter: a run of 3 to 20 words repeated more than twice in
a row now also counts as looping. The owner waived a new design review: "R20 only got stricter, at the
owner's request". Overrode: `design_review: changes-requested` on the plan and phase 04.

## 2026-12-08 · done · phase 01
Gate passed. Repository checks before closing: `uv sync --locked`, ruff, ruff format, mypy, pytest (175 passed), `sync_agents.py --check`, `check_score.py` (41 of 41). The phase changes no package code, so no manual OCR check is due; its GPU runs (`gpu:0`) are in the demo README.

## 2026-12-08 · impl-review · phase 02 · round 1 · changes-requested
Diff base: 647d1fe (phase base) .. 41302bc (frozen). Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (told not to open docs/reviews/ or reviews.md; summary in docs/reviews/2026-12-08-docling-engine/impl-review-phase-02-round-01.md; reports in raw/: contract and failure saved by save-report, scope re-typed after save-report refused two mistyped end snippets).

| ID | Sev | Lens | Concerns | Finding | Resolution |
| --- | --- | --- | --- | --- | --- |
| F108 | Major | contract; failure, scope (Nit) | D6, R11, R23 | Batch padding and end-of-text stripping are tested only with a fake that pads before the tokens and has pad ≠ eos; a batch with one capped page and one short page was never run on the real model | fixed: `_generate` keeps tokens up to the first stop token (tokenizer and generation-config end tokens); fake pads after the stop like `generate`; `test_a_short_page_beside_a_capped_one_keeps_its_count_and_text` (3 cases); GPU `test_a_short_page_batched_with_a_capped_page_keeps_its_text`. Pinned revision: tokenizer pad = generation pad (100256), one end token (100257) |
| F109 | Nit | all three | R21 | Every `OSError` from `from_pretrained` becomes the "not in the local cache" line, including a full disk or unwritable cache during the first download | fixed: `_model_missing` maps only errno-less errors; `test_other_load_errors_are_not_called_a_missing_model` (disk full, cache not writable) |
| F110 | Nit | failure | R3 | Partial installs miss the R3 hint: torchvision is imported lazily by Transformers; a broken torch raises `OSError`; an old docling_core is told to install | fixed: torchvision imported in `docling_engine.py`, `test_a_missing_torchvision_alone_names_the_install_command`; an old docling-core now shows its own error (`test_a_broken_docling_install_is_not_reported_as_missing`); accepted: a broken torch (`OSError`) shows its own error, as a broken Paddle does |
| F111 | Nit | all three | D8, R22 | `startswith("gpu")` lets `gpu` and `gpux` through to exit 1 instead of 2; bare `gpu`, which Paddle accepts, is rejected | fixed: CLI accepts `gpu` or `gpu:N` only, adapter maps `gpu` to `gpu:0`; usage-error cases `gpux`, `GPU:0`, `gpu:`; `test_a_bare_gpu_is_the_first_gpu`; D8 and decision log |
| F112 | Nit | all three | R9 | `SCANSCRIBE_MODEL_TESTS=1` turns off the whole session leak check, Paddle included | fixed: with the model tests on, only the Docling packages are exempt; session-check cases for `paddle` and `paddleocr` with the variable set |
| F113 | Nit | contract, scope | R10, task 2.2 | R10's scenario (two `extract` calls, one build) is split across two tests; `FakeDocumentFactory.builds` unused; fake engine has no build counter | fixed: `test_one_loaded_engine_builds_its_model_once_over_two_extract_calls` (real adapter, fake modules); unused `FakeDocumentFactory.builds` removed (its `calls` counts builds) |
| F114 | Nit | contract, scope | R21, R22 | R21 and R22 scenario 1 are tested at loader level only, not through `run()` (exit 1, one line, no output) | fixed: `test_no_gpu_exits_1_with_one_line_naming_paddle_and_no_output`, `test_a_model_missing_offline_exits_1_with_its_line_and_no_output` |
| F115 | Nit | contract | R3 | R3 scenario 2 uses a fake factory instead of `no_paddle` with the real `load_engine` | fixed: the test uses `no_paddle` with the real `load_engine` |
| F116 | Nit | contract | D2 | `set(ContentLayer)` includes background, invisible and notes in the installed docling-core, not just body and furniture (verified) | fixed: `blocks_from` passes body and furniture only; the fake `ContentLayer` has all five members |
| F117 | Nit | all three | D1, R13 | `extract_source` doesn't check `batch_size >= 1` or that `read_pages` returns one result per page with matching numbers; repeated numbers collapse in the adapter | fixed: `extract_source` raises on `batch_size` below 1 and on results that don't match the pages asked for (`_read_batch`); tests in `test_extract.py`; D1 |
| F118 | Nit | contract | R18 | `_report_flags` uses `elif`; a third-party result with both flags gets one line | fixed: two checks; `test_a_page_with_both_flags_gets_both_lines` |
| F119 | Nit | failure | R18 | Flag lines print after `write_atomic`; a stop in that window leaves truncated pages unreported | accepted: the plan sets this order and the window is tiny |
| F120 | Nit | contract | D3 | D3 says an exception "closes the source"; `extract_source` leaves that to `extract` and the CLI | accepted: matches `ocr_source`; the caller owns the source; docstring now says so |
| F121 | Nit | contract | R1 | The diff renames and parametrizes an existing test; R1 says only the pinned lists gain entries | accepted: task 2.2 sanctions the change |
| F122 | Nit | contract | R12 | Without `unshare` the offline model test runs with the network up and still passes | fixed: the offline test skips without `unshare` |
| F123 | Nit | contract | tracking | `plan.md` Phases table shows phase 02 at 0/12 | fixed: Phases table shows 12/12 |
| F124 | Nit | contract | task 3.1 | `_forget_adapter` duplicated; `fake_docling` and `no_docling` live in a test file, not conftest | fixed: `FakeDocling`, `fake_docling` and `no_docling` moved to conftest; one `_forget_adapter(name)` |
| F125 | Nit | contract | task 3.3 | The `PdfSource.close` spy is copied three times | fixed: `closed_sources` fixture in conftest, used by `test_api.py` and `test_extract.py` |
| F126 | Nit | contract | D1, R3 | `load_document_engine` repeats `load_engine`'s sequence and already matches module names differently | fixed: `_import_adapter` shared by both loaders, matching exact package names as Paddle did (`test_a_broken_paddle_install_is_not_reported_as_missing` kept passing) |
| F127 | Nit | contract | D8 | `resolve_device` duplicated between the adapters | accepted: D8 makes the rules differ |
| F128 | Nit | failure | R21, R22 | With the real loader, `Using device:` precedes the R21 error line | accepted: Paddle does the same; the error itself is one line (now tested) |
| F129 | Nit | failure | ADR-0002 | `redirect_stdout` is process-wide; threads in one process could restore the wrong stream | accepted: ADR-0002 allows one job per process; Paddle uses the same pattern |
| F130 | Nit | failure | R22 | A visible but full GPU fails with a raw CUDA out-of-memory line | accepted: R22 covers having no GPU |
| F131 | Nit | failure | R13 | SIGKILL during `write_atomic` leaves an orphan temp file (predates the diff) | accepted: predates the phase |
| F132 | Nit | scope | R18, R11 | Flags and "the run goes on" tested only within one batch, not across a batch boundary | fixed: `test_flags_and_the_run_carry_across_batches` |
| F133 | Nit | scope | R13 | The page-2 failure test uses `batch_size=1`, not the shipped 4 | fixed: the failure test also runs with the shipped batch of 4 |

Fixes applied as proposed by the owner, 2026-12-08. Each code fix was checked by reverting it: its
test then fails (12 reverts). Suite: 268 passed, 4 skipped; with `SCANSCRIBE_MODEL_TESTS=1` on
`gpu:0` (RTX 3060), 272 passed. Every reviewer completed and no Blocker or Major is open:
`impl_review` is `passed`. F111 and F117 change D8 and D1, so the plan and phase 02 are back to
`design_review: changes-requested`.

## 2026-12-08 · design-review waived · plan and phase 02 (D8 and D1 changes)
The phase 02 impl review fixes F111 and F117 changed D8 (`gpu` means `gpu:0`; any other device name
is a usage error) and D1 (`extract_source` refuses a batch size below 1 and an engine that returns the
wrong pages). The owner waived a new design review and a second impl-review round (only one Major,
F108, was raised and it is fixed and pinned by a test). Overrode: `design_review: changes-requested`
on the plan and phase 02.

## 2026-12-08 · done · phase 02
Gate passed. Repository checks before closing: `uv sync --locked`, ruff, ruff format, mypy, pytest
(268 passed, 4 skipped), `sync_agents.py --check`. Model tests on `gpu:0` (RTX 3060) pass. Manual OCR
check: a 7-page sample of a scanned Spanish book through `--engine docling` on `gpu:0`, recorded in
the demo README in general terms only; it found a Transformers warning on stderr, fixed in `faec7f6`.

## 2026-12-09 · impl-review · phase 03 · round 1 · passed (after fixes)
Diff base: 8e4c975 (phase base) .. 4ca6c14 (frozen). Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (told not to open docs/reviews/ or reviews.md; summary in docs/reviews/2026-12-08-docling-engine/impl-review-phase-03-round-01.md; reports in raw/, all saved by save-report).

| ID | Sev | Lens | Concerns | Finding | Resolution |
| --- | --- | --- | --- | --- | --- |
| F134 | Major | failure; contract, scope (Nit) | Task 1.1, D2, R23 | `render()` matches only a bare `<body>`, and any render failure is a `decode_error` that drops the decoded blocks: a docling-core 2.x release in the allowed range that writes `<body class=...>` or changes `included_content_layers` empties every page in all four formats, exits 0 and replaces a good earlier output; the fake mimics 2.110.0's exact tag, so CI can't see it | fixed: `decode` keeps an unrendered page's blocks, `_BODY` accepts attributes, `_report_flags` names unrendered pages (1b25fb3); `test_a_page_that_wont_render_keeps_its_blocks`, `test_a_body_tag_with_attributes_is_still_the_body`, `test_a_page_that_wasnt_rendered_is_named_on_stderr`; task 1.1 and decision log (faeeefc) |
| F135 | Nit | all three | Task 1.2, R8 | The real-docling-core R8 test is gated on `SCANSCRIBE_MODEL_TESTS=1`, whose skip reason names a GPU and the cached model, not "skipped without docling-core"; a docling env without the variable never runs it, and the diff holds no evidence of the one run | accepted: R9's session-end check fails any non-model run that imports docling-core; the tests passed in the docling env on 2026-12-08 and 2026-12-09; task 1.2 wording fixed (faeeefc) |
| F136 | Nit | all three | D2 | notes.md says the adapter passes `included_content_layers=set(ContentLayer)`; the code passes `{BODY, FURNITURE}`, which matches the blocks | fixed: notes.md names `{BODY, FURNITURE}` (faeeefc) |
| F137 | Nit | contract | D2 | No real-docling-core test shows page headers and footers reach `markdown` and `html`; the fake only checks the argument | fixed: `test_real_docling_core_renders_page_headers_and_footers` in test_model.py (1b25fb3), passed with docling-core 2.110.0 |
| F138 | Nit | contract | D3, R6 | `FORMATS`, `_WRITERS` and `SUFFIXES` list the same formats separately; a format added to one raises `KeyError` instead of a usage error | fixed: `FORMATS = tuple(_WRITERS)`; `test_every_format_has_a_writer_and_a_suffix` (1b25fb3) |
| F139 | Nit | contract | D2 | The benchmark kit's prototype and converter have their own `schema_version: 1` writers beside `_json`, which can drift | accepted: the prototype and converter are frozen phase 01 evidence tools; `test_score.py` pins `score.py` against the real exporter |
| F140 | Nit | contract | R1 | Existing tests were edited beyond R1's pinned lists: the Ctrl-C stub in `test_cli.py` takes `format`, and `pages_never_read` moved to `conftest.py`; no assertion changed | accepted: no assertion changed; `resolve_output`'s new argument forced the stub change; recorded in the decision log (faeeefc) |
| F141 | Nit | contract | R1 | `--help` text for `-o` changed (new options force it) | accepted: new options have to appear in `--help` |
| F142 | Nit | all three | R6 | "Extracted text written to …" is printed for markdown, json and html outputs too | fixed: Docling runs print "Extracted <format> written to"; Paddle's line unchanged (R1); `test_the_last_line_names_the_format` (1b25fb3) |
| F143 | Nit | contract | R18 | A truncated page that decodes keeps partial Markdown and HTML with no mark in the file; only stderr and the JSON flags show it, yet integration.md points study-book-chapter at the Markdown | accepted: no requirement asks for a mark in Markdown or HTML; stderr and the JSON flags report it, and integration.md tells readers to check stderr |
| F144 | Nit | contract | R7 | The HTML head has no `<title>` | accepted: a title needs the input's name as a new parameter; R7 doesn't require it |
| F145 | Nit | contract, scope | R8 | The R8 tests check different tag lists (`<h1>`–`<h3>` vs `<h1>`–`<h4>`, `<table>`, `<img>`); none checks `<h5>`, `<h6>`, `<th>`, `<td>`, lists or setext headings | fixed: `assert_no_invented_structure` in conftest.py (h1-h6, tables and cells, lists, images, pre; Markdown #, |, setext, rules, list items), used by both R8 tests (1b25fb3) |
| F146 | Nit | contract | R8 | Labels outside `_KINDS` (such as code) are paragraphs in text and JSON but may be a code fence or `<pre>` in docling-core's Markdown and HTML | accepted: the engine produced that structure, so R8 holds |
| F147 | Nit | failure | R23, D2 | README schema: `decode_error` says "couldn't be read" (also true of a render failure today), and a truncated page with no blocks isn't described ("blocks may be incomplete") | fixed: README `truncated` and `decode_error` rows and the Markdown paragraph (faeeefc) |
| F148 | Nit | failure | R7 | `ensure_ascii=False` then UTF-8 encoding raises on a lone surrogate, after the whole GPU run; unlikely and not verified; the text format has the same exposure | accepted: unlikely and unverified; the text format has had the same exposure since phase 02 |
| F149 | Nit | failure | R8 | `if page.markdown:` treats an empty render as `None`; harmless, matches "marker only" | accepted: harmless; an empty render gives the same marker-only page |
| F150 | Nit | scope | Task 1.4, R23 | `test_score.py` marks page 3 `decode_error` but gives it the truth's blocks, output the engine never produces | fixed: an undecodable page has no blocks; `test_score_counts_the_exports_flagged_pages` split out (1b25fb3) |
| F151 | Nit | scope | R7 | The every-format CLI test compares the CLI with `export_document(extract(...))`, the same code path; multi-batch marker order rests on phase 02's order test | accepted: markers don't depend on batches; golden tests pin them and phase 02's order test covers batching |
| F152 | Nit | scope | R5 | The R5 test never passes `--engine paddle` explicitly, only the default | fixed: the R5 test runs with the default engine and `--engine paddle` (1b25fb3) |
Fixes: 9 (F134 Major; F136-F138, F142, F145, F147, F150, F152), each test seen failing first and
again with its fix reverted, except the F138 drift guard and the test-only F145, F150 and F152,
checked by mutation. Accepted: 10 Nits. 310 passed, 6 skipped; the real-model tests, including
both real-docling-core tests, 6 passed on `gpu:0`. `impl_review` is `passed`.

## 2026-12-09 · done · phase 03
Gate passed. Repository checks before closing: `uv sync --locked`, ruff, ruff format, mypy, pytest
(310 passed, 6 skipped), `sync_agents.py --check`. Model tests on `gpu:0` (RTX 3060) pass (6).
Owner skipped a follow-up impl-review round (the one Major, F134, is fixed and pinned by tests).
Manual OCR check: the 7-page scanned-book sample through `--engine docling` on `gpu:0` in all four
formats, about 23 s each: 7 page markers in order in text, Markdown and HTML; 62 blocks of 5 kinds
with page numbers and boxes in JSON; 8 headings and 4 tables in both Markdown and HTML, matching the
JSON; no page cut off, undecodable or unrendered; the text output equals the JSON blocks' text.
No book text was recorded.

## 2026-12-09 · waiver · phase 04 · design review after update
The owner dropped the local set and the 9-page chapter from phase 04: R14, R15, R17, R19 and R20
are judged on the self-made set only, and Docling is called supported if they pass (D9). This
changes approved requirements, which would set the design review to `changes-requested`. Owner's
choice: no new design review, because the change narrows scope and adds no design. Overridden: a
fresh-context review of the narrowed criteria and of the real-page Risk.

## 2026-12-09 · impl-review · phase 04 · round 1 · passed
Diff base `09d6ab0`, reviewed at `dd757e1`. Summary: docs/reviews/2026-12-08-docling-engine/impl-review-phase-04-round-01.md.
Reviewers: contract ✅ · failure ✅ · scope ✅

| ID | Sev | Lens | Concerns | Finding | Resolution |
| --- | --- | --- | --- | --- | --- |
| F153 | Nit | failure, scope | 2.2, 2.3, R1 | The offline pytest run and the Paddle byte-identical runs were at `1757e34`; later commits changed `__init__.py`, CLI help, a test and `uv.lock` | fixed: offline pytest rerun at 55a9607 and Paddle `gpu` rerun byte-identical (demo README); `cpu` not rerun, since only docstrings, help, version and `EXPERIMENTAL` changed |
| F154 | Nit | all three | 2.2 | The network-blocked run maps the user to root, so 5 permission tests skipped; they passed only with the network up | fixed: rerun under `unshare -c -n` as the normal user, 310 passed, 6 skipped (model tests only) (demo README) |
| F155 | Nit | failure, scope | R17 | README and decision log say "4.3 GB"; `measure.py` reports GiB (4.29 GiB ≈ 4.6 GB) | fixed: README, decision log and demo README give 4.29 GiB (4.6 GB) (55a9607) |
| F156 | Nit | all three | R15, R19 | README and decision log quote the folder figures (0.39%) only; the PDF run is 0.46%, close to R15's 0.5% | fixed: README and decision log give both the folder (0.39%) and PDF (0.46%) figures (55a9607) |
| F157 | Nit | contract, scope | D9, D11 | The new test drops the check that every `EXPERIMENTAL` name is in `__all__`, though ADR-0004 keeps the set for future engines | fixed: `test_no_public_name_is_experimental` also checks `__all__ >= EXPERIMENTAL`; seen failing with a non-public name added (55a9607) |
| F158 | Nit | all three | D9 | Plan Summary and Rollout still read as experimental; notes.md still promises real-page WER and a local Paddle baseline in phase 04 | fixed: plan Summary and Rollout, notes.md Thresholds and Benchmark kit (55a9607) |
| F159 | Nit | contract, scope | R14 | Paddle's 30% WER comes from reading across columns, so R14's ≤ 1 pp gap tests little on this set; R19 bounds Docling alone | accepted: R14 is met as written; R19 (< 3%) bounds Docling's WER on its own |
| F160 | Nit | contract | R14–R20 | Docling's self-made outputs aren't committed, so the phase 04 scores can't be re-scored or diffed later | fixed: `baseline/docling-<folder|pdf>.<txt|json>` committed, self-made pages only (55a9607) |
| F161 | Nit | contract | D9 | README's "public API is exactly `__all__`" list still names only the Paddle API; the Docling names appear in a later section | fixed: README's public-API list names the Docling functions and types (55a9607) |
| F162 | Nit | contract | D11 | The ADR index entry for ADR-0001 doesn't say it is superseded by ADR-0004 | fixed: the ADR index marks ADR-0001 superseded by ADR-0004; the ADR itself unchanged (55a9607) |
| F163 | Nit | failure | D11 | `EXPERIMENTAL` isn't in `__all__`, so under ADR-0002 the mechanism ADR-0004 keeps is itself internal | accepted: phase 02 design; ADR-0004 defines `EXPERIMENTAL` as the mechanism |
| F164 | Nit | failure | 2.5, 2.6 | README and integration.md pin `@v0.3.0` before the tag exists; a skipped tag leaves a pin that fails to resolve | accepted: the plan's Rollout bumps, merges, then the owner tags; the tag command goes in the PR (2.6) |
| F165 | Nit | contract | 2.4, 2.5 | The diff records neither the 2.5 check-suite run nor the owner's acceptance of ADR-0004 (only the commit message) | accepted: the check suite and the owner's acceptance of ADR-0004 (2026-12-09, in the session) are recorded at `done` |
| F166 | Nit | failure | R1 | R1 lets `test_entry_point.py`'s pinned lists only gain entries; this phase replaced a test | accepted: the replaced test was added by this plan in phase 02, not a pre-existing pinned list |
| F167 | Nit | scope | process | The phase file still showed `impl_review: none` while round 1's reports were committed | accepted: `impl_review` set when the round was recorded |
| F168 | Nit | contract | 2.6 | Task 2.6 (tag command) is unticked | accepted: ticked when the PR description carries the tag command |
Fixes: 9 Nits (F153-F158, F160-F162). Accepted: 7 Nits. 310 passed, 6 skipped. `impl_review` is `passed`.

## 2026-12-09 · done · phase 04
Gate passed. Repository checks before closing: `uv sync --locked`, ruff, ruff format, mypy, pytest
(310 passed, 6 skipped), `sync_agents.py --check`; also run at the version bump (task 2.5, F165).
Model tests on `gpu:0` (RTX 3060) pass (6). The owner accepted ADR-0004 on 2026-12-09 in the
session (F165). No manual OCR check on real input: this phase doesn't change OCR behavior, and the
owner dropped real-page scoring. The `v0.3.0` tag command is in the PR description (task 2.6).
All four phases are done; the plan is `implemented`.

## 2026-12-09 · ADR review
ADRs in force reviewed: ADR-0002 (public API under semver), ADR-0003 (MCP server in its own
repository), ADR-0004 (two engine interfaces, experimental names, batch cancellation; supersedes
ADR-0001). ADR-0004 already records D1, D5, D6's cancellation, D9 and D11. Created: ADR-0005, for
D2 (own result types; the JSON export versioned by `schema_version`), confirmed by the owner. D3,
D4, D7, D8 and D10 are tactical or recorded in `AGENTS.md` and the decision log: no ADR needed.
