## Review: docs/plans/2026-12-08-docling-engine (plan.md, phases 01 to 04, notes.md, ADRs 0001 to 0003)

**Summary:** The plan goes after the right problem. Study tools rebuild structure by hand because Paddle returns flat lines, and the plan adds an engine that returns structure. The weak points are the Docling text path, the CLI injection seam, the Risks mitigations and the rollout/semver story. I found 6 Majors and some Nits, and no Blockers. Some of these overlap with the round 1 codebase-fit review already saved in `docs/reviews/2026-12-08-docling-engine/raw/`. They are listed again here because they are still open in the plan as written.

### Major

**M1. D1's `recognize` on the Docling engine adds a second, weaker text path. Dropping it is simpler and safer (Simplicity, Failure modes; D1, D3, R4, R11).**
- **What D1 says:** "The Docling engine also implements `recognize`, returning its block texts in reading order, so `transcribe` and the text format work with it unchanged."
- **That path goes through `ocr_source`.** At `/home/geo/develop/projects/scanscribe/src/scanscribe/api.py:30-36`, `ocr_source` cuts every page with `split_columns(image, source.columns)` and keeps only `list[str]`. Three things follow:
  - (a) `PageResult.truncated` is dropped, so a looping page reaches the output with no flag. R11's protection only covers the `extract` path.
  - (b) A library call `transcribe(path, docling_engine, columns=2)` (`api.py:41-56`) feeds Docling half-pages. R4 rejects this only in the CLI.
  - (c) D3 also defines `export_document(result, "text")`, so Docling text has two implementations that can drift apart.
- **The plan never says which path phase 02's CLI uses.** Phase 02's goal is "writes page-marked text using the real model", but `export_document` only arrives in Phase 03 › Task 1.1.
- **Fix:** drop `recognize` from the Docling engine. Make the Docling CLI path always `extract`, then render text from the `PageResult`s. That means moving text rendering (or a thin `format_pages` over block texts) into phase 02, and printing the truncated-page line from the CLI there.

**M2. Phase 02 › Task 4.1 contradicts an existing test (R1, Assumptions).**
- **What the plan says:** "change `--lang` to an internal `None` default ... Verify: ... all existing `tests/test_cli.py` tests pass unchanged (R1)."
- **The test:** `/home/geo/develop/projects/scanscribe/tests/test_cli.py:36-44` (`test_defaults`) asserts `args.lang == "en"` from `build_parser().parse_args(["book.pdf"])`.
- **Fix:** either detect an explicit `--lang` without changing the parsed default (a sentinel, or scanning argv), or accept and record that one test change.

**M3. The CLI's engine-injection seam for Docling is undecided (Placement; D1, Phase 02 › Task 4.1, R2, R4).**
- **Current code:** `run(argv, engine_factory: EngineFactory)` at `/home/geo/develop/projects/scanscribe/src/scanscribe/cli.py:158`, `main` calls `run(sys.argv[1:], load_engine)` at `cli.py:193`, and `convert` calls `engine_factory(args.lang, args.device)` at `cli.py:119`.
- **Public type:** `EngineFactory = Callable[[str, "str | None"], OcrEngine]` (`/home/geo/develop/projects/scanscribe/src/scanscribe/engine.py:27`) is in `__all__`.
- **Mismatch:** `load_document_engine(device, *, on_device)` (D1) has a different shape.
- **What needs a decision:** R2 needs "the fake Docling engine" injected, and R4 needs "the engine is never built". The plan has to choose between:
  - a second keyword-only factory parameter on `run`/`convert` with a default, which keeps every existing `run(argv, factory)` call valid;
  - or a change to `EngineFactory`, which is a semver change under ADR-0002.

**M4. Two Risks have mitigations that only detect the problem (Failure modes; plan.md › Risks, D6, R11, R17).**
- **Speed and VRAM.** The Risks section says: "The VRAM or speed limits fail on the 3060 → phase 01 measures them before any adapter code."
  - Measuring finds the problem but doesn't fix it, and nothing says what happens if R17 fails.
  - D6 rejects batching, and D4 rejects vLLM. The only upstream speed figure is "about 18.5 pages/s on one H100 (press figure)" (notes.md), which is likely a batched serving setup.
  - The plan should name the response. Options: accept with Docling labelled experimental, allow batching, or stop the plan. It should also say this triggers `update` at phase 01, not only at phase 04.
- **Runaway pages.** The Risks section says: "The model loops or invents text on dense pages → D6, R11, R15."
  - The cap limits tokens, not time. On the CPU, which R17 requires to work, 8,192 tokens on a single page can take many minutes, and there's no wall-clock limit or estimate.
  - R15's repeat check runs only in the phase 04 scorer. At runtime, a page that repeats lines and then stops under the cap isn't flagged at all.
  - Either add a cheap runtime repeat check that sets the same flag as `truncated`, or say plainly that runtime protection covers only the cap.

**M5. Rollout: the public names ship before the evaluation that decides whether they're supported, and no task bumps the version (Rollout & rollback; Phase 02 › Task 4.2, Phase 04 › Task 2.1).**
- **The order:** Phase 02 puts `DocumentEngine`, `DocumentResult`, `PageResult`, `Block`, `BBox`, `load_document_engine` and `extract` into `__all__` on `main`. Then "The owner tags `v0.3.0` after phase 04" whatever the outcome.
- **The fallback:** if R14 to R17 fail, Docling becomes "experimental, not supported", yet the plan itself says "after a tag, removal is a major version". So an experimental engine's types become semver-frozen under ADR-0002.
- **What to state:** either these names are exempt from semver while Docling is experimental (which needs a decision-log line and a README note), or no tag is made until phase 04 passes.
- **Version bump:** no task bumps `0.2.0` to `0.3.0`. `/home/geo/develop/projects/scanscribe/pyproject.toml:3` and `/home/geo/develop/projects/scanscribe/src/scanscribe/__init__.py:20` both say `0.2.0`, `v0.2.0` is already tagged, and `tests/test_entry_point.py:95-98` requires the two to match.
- **Rollback:** this section should also say:
  - phase PRs must be reverted newest first;
  - reverting phase 02 means re-locking `uv.lock` and restoring the two-extra `conflicts` rule;
  - `scanscribe-mcp`'s copied `conflicts` rule (ADR-0003) has to follow any change.

**M6. The JSON contract needs data the result types don't hold (D2, D3, R7; notes.md#d2).**
- **notes.md says:** JSON carries "a top-level `schema_version: 1` and the engine and model revision used".
- **The types don't have it:** `DocumentResult(pages)` has no engine or revision field, and `export_document(result, format) -> str` takes nothing else.
- **R7 too:** R7 says "every block carries its page number", but `Block(kind, text, order, level, rows, bbox)` has no page field.
- **Why it matters now:** these become frozen public types in phase 02 (see M5), so the fields have to be settled before then.

### Nits
- Phase 02 › Task 3.1 / `pyproject.toml:73-76`: no task adds the mypy `ignore_missing_imports` override for `torch`, `transformers` and `docling_core`. CI runs strict mypy on the base install, so it fails without it.
- Phase 02 › Task 5.1 and Phase 04 › Task 2.3 compare Paddle output "against the pre-plan output", but no task in phase 01 captures and stores that baseline on the new self-made set.
- Phase 02 › Task 2.1 puts the `DocumentEngine` protocol in `results.py`, but `OcrEngine` lives in `engine.py:22-25`. The plan's `engine.py` → `results.py` → `engine.PageImage` dependencies also risk a circular import. Keep the protocol beside `OcrEngine`.
- Phase 03 › Task 1.1 adds `export.py`, but `format_pages` already lives in `/home/geo/develop/projects/scanscribe/src/scanscribe/output.py:10-18`. Put the formatting together there, or say why it's split.
- D1 / ADR-0001 conflict:
  - ADR-0001's Decision is "The CLI talks to OCR only through the `OcrEngine` protocol". D1 adds a second protocol.
  - The ADR README says accepted ADRs are never edited, so plan a superseding ADR. The plan has "Open questions: None" and `adr_review: null`.
- ADR-0002 Consequences say "a test compares [CLI and library output] directly". No task adds the Docling equivalent (CLI output vs `extract` + `export_document`).
- Why and Phase 03 › Task 2.4: the motivating consumer is `study-book-chapter`, but `docs/integration.md` covers only `scanscribe-mcp` and `mx-knowledge`. Nothing says how the root-cause consumer adopts the structured output.
- Assumptions, first bullet: the 3.11 floor is already merged (`pyproject.toml:9` `requires-python = ">=3.11,<3.13"`), so this line is stale.
- Phase 03 › Task 2.3: the decision-log line for the new CLI options, extra and public names comes a phase after they land (Phase 02). AGENTS.md and ADR-0002 require it with the change.

### Answers to the brief
1. **Root cause:** mostly yes. Structured output answers "PaddleOCR returns no structure". The one gap is downstream adoption by `study-book-chapter` (Nit).
2. **Simplicity:** M1 (drop Docling `recognize`). Otherwise the scope is lean, and the non-goals are clear.
3. **Placement:** `load_document_engine` in `engine.py` fits. The protocol and the exporter are placed off-pattern (Nits).
4. **Failure modes:**
   - Covered: memory at book scale (only small per-page results are held), Ctrl-C (between pages), overlapping runs (HF cache locks plus atomic write) and reruns (idempotent, whole-run restart).
   - Gaps: the Risk mitigations for runaway pages and speed (M4).
5. **Rollout:** it is additive and needs no data migration. The gaps are the semver timing, the missing version bump, and the revert order and lock steps (M5).

### Files
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/02-engine.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/output.py
- /home/geo/develop/projects/scanscribe/tests/test_cli.py
- /home/geo/develop/projects/scanscribe/tests/test_entry_point.py
- /home/geo/develop/projects/scanscribe/pyproject.toml
