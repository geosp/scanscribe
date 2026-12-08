# Reviews · Granite Docling 500M as a second, selectable engine

## 2026-12-08 · design-review · plan · round 1 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅, but it read the saved codebase-fit report (rule 3 breach; its findings cite their own code evidence) (commit 6da95bf; summary in docs/reviews/2026-12-08-docling-engine/design-review-01.md; reports in raw/, the zoom-out one re-typed after save-report refused it).

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F1 | Major | zoom out, codebase fit, fresh reader | Docling text path undecided: D1's `recognize` goes through `ocr_source`, which drops `truncated`, has no home for R11's stderr report and lets `transcribe(columns=2)` feed half-pages; `export_document` text arrives only in phase 03; Summary diagram disagrees with D1 (D1, D3, R4, R11, Summary) | open |
| F2 | Major | codebase fit, zoom out | Phase 02 Task 4.1's `--lang` `None` default breaks `tests/test_cli.py:36-44` `test_defaults`, yet its Verify says all tests pass unchanged (Task 4.1, R1) | open |
| F3 | Major | codebase fit, zoom out | How the CLI gets a Docling engine and how tests inject a fake is undecided: `run(argv, engine_factory)` takes one Paddle-shaped `EngineFactory` (public) (D1, Task 4.1, R2, R4) | open |
| F4 | Major | codebase fit, zoom out | JSON needs engine name, model revision and per-block page number, which `DocumentResult`/`Block`/`export_document` don't hold; types freeze in phase 02 (D2, D3, R7, notes#d2) | open |
| F5 | Major | codebase fit, zoom out | A second protocol and a third install command contradict ADR-0001 without an Open question or superseding ADR (D1, R3, Open questions) | open |
| F6 | Major | codebase fit, zoom out | No task adds the mypy `ignore_missing_imports` override for torch, transformers, docling_core; strict CI mypy fails (Phase 02 Tasks 1.1/3.1, pyproject.toml:73-76) | open |
| F7 | Major | codebase fit | `score.py`'s input format for R16 structure checks is undefined; phase 01 builds it before any export format exists (Phase 01 Task 2.2, R16) | open |
| F8 | Major | zoom out | Two Risks are only detected, not mitigated: no response if speed/VRAM fail in phase 01; token cap bounds tokens not time, and no runtime repeat check (Risks, D6, R11, R17) | open |
| F9 | Major | zoom out, fresh reader | Public Docling names are semver-frozen in phase 02 before phase 04 decides support; `v0.3.0` tagged either way; no version-bump task; rollback omits revert order, re-lock, `conflicts` rule and scanscribe-mcp (Rollout & rollback, Summary, Risks) | open |
| F10 | Major | fresh reader | Summary omits the R4 restriction (`--columns` > 1 and explicit `--lang` rejected with Docling) (Summary, R4) | open |
| F11 | Major | fresh reader | Undefined load-bearing terms: check-first, the fake Docling engine, the `update` state, `recognize`/`transcribe` (Terms, D1, D3, R2, R11, R13, Risks) | open |
| F12 | Major | fresh reader | In a docling-only environment the default `paddle` engine is absent, so a bare run fails; unaddressed (D5, R2, R3) | open |
| F13 | Major | fresh reader | R14 "below 3% overall" is ambiguous (per set or pooled) and Paddle's baseline isn't given (R14) | open |
| F14 | Major | fresh reader | R12 "never sends page data off the machine" has no mechanism or test; first download and offline cache miss unstated (R3, R12) | open |
| F15 | Major | fresh reader | R13 names seven contracts but tests only check-first (R13) | open |
| F16 | Nit | structure | plan.md has 302 body lines (budget 250); move evidence to notes.md | open |
| F17 | Nit | codebase fit, zoom out, fresh reader | Assumption "3.11 floor from #12 merged before phase 02" is stale: already in main via #13 (Assumptions) | open |
| F18 | Nit | codebase fit, zoom out | Decision-log line and README "Use as a library" update come in phase 03, after phase 02 adds the CLI options and public names (Phase 03 Tasks 2.1/2.3) | open |
| F19 | Nit | zoom out | `DocumentEngine` belongs beside `OcrEngine` in engine.py, not results.py (circular-import risk) (Phase 02 Task 2.1) | open |
| F20 | Nit | zoom out | New export.py splits formatting from `format_pages` in output.py; colocate or justify (Phase 03 Task 1.1) | open |
| F21 | Nit | zoom out | No task captures the Paddle pre-plan baseline that Phase 02 Task 5.1 and Phase 04 Task 2.3 compare against | open |
| F22 | Nit | zoom out | No Docling CLI-vs-library equality test, which ADR-0002 expects (Phases 02/03) | open |
| F23 | Nit | zoom out | Nothing says how `study-book-chapter`, the motivating consumer, adopts structured output (Why, Phase 03 Task 2.4) | open |
| F24 | Nit | codebase fit | Phase 04 Task 2.2 blocks the network for `uv sync --locked` too; block it only for pytest | open |
| F25 | Nit | fresh reader | Summary cites R6/R7 for "Docling only" (rule is R5), omits `export_document`/`DocumentEngine` and phases 02/03 (Summary) | open |
| F26 | Nit | fresh reader | Minor terms undefined: `InputError`, `on_device`, `PageSource`, `open_source`/`ocr_source`/`format_pages`, local English chapter, `score.py` path, `study-book-chapter`, `mx-knowledge`, gpu/cpu as Paddle builds, `Using device:` line (Terms) | open |
| F27 | Nit | fresh reader | R15 set unnamed; R17 CPU "completes" unbounded; D4/D6 comparisons lack decision criteria; `Block.level`/`rows` missing from Terms; phases not mapped to requirements in plan.md | open |
| F28 | Nit | fresh reader | Readability: long sentences in D1/D4; "runs off" with two colons in Summary; D5 "one engine build"; multi-rule R3, R4, R9, R11, R14, R15, R17; R5 and R11 scenarios miss the message/stderr; repeated "no DocTags parser" and "nothing changes for Paddle users" | open |
