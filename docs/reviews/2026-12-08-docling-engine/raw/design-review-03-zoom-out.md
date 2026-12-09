## Review of docs/plans/2026-12-08-docling-engine (plan.md, phases 01-04, notes.md)

Overall: the plan treats the real cause. Paddle returns no structure and `--columns` is a fixed split, so it adds an engine that returns structure. It does not patch the flat text. Placement mostly matches the codebase: `load_document_engine` goes in `engine.py` beside `load_engine` (src/scanscribe/engine.py:59), `extract_source` and `extract` go in `api.py` beside `ocr_source` and `transcribe` (api.py:21-56), `export_document` goes in `output.py` beside `format_pages` (output.py:10), and device resolution goes in the adapter, as with `paddle_engine.resolve_device` (paddle_engine.py:20). Rollout and rollback are covered and there is no data migration. The main problem is that the batching adopted late in phase 01 (D6) was never carried into the interface or the measurement method.

### Blocker

**B1. The `DocumentEngine` protocol and `extract_source` loop cannot express D6's batches of 4**
- **Where:** plan.md Decisions › D1, D3 and D6; phase 02 tasks 2.2, 3.1 and 3.3.
- **What is wrong:** the D6 change touched D6 and phase 02 task 3.1 only. The public protocol and pipeline still work one page at a time:
  - D1: "`DocumentEngine` ... has one method, `read_page(image, page_number) -> PageResult`".
  - D3: "`extract_source(source, engine, *, on_page)` reads an open page source page by page".
  - D6, by contrast: "The engine renders pages one at a time and generates them in batches of up to 4, grouped by the density router's route ... `on_page` is still called once per page, as the page joins a batch ... A cancel raised from `on_page` stops before the next batch is generated".
- A `read_page` that must return a finished `PageResult` for one image can't batch. Holding pages back would need a different method shape. Calling `on_page` "as the page joins a batch" also needs `extract_source` to know where batches start and end. The prototype does exactly that in the caller's loop (docs/demos/2026-12-08-docling-check/prototype.py:203-207: it calls `log("Processing page ...")` and appends `(number, image, engine.route(image))` to a group). Under D1 that loop belongs to `extract_source`, not the engine.
- "Grouped by route" is also undefined. It could mean splitting each run of 4 consecutive pages into up to 2 `generate` calls, or waiting until 4 pages share a route. The second option breaks "waits for at most one batch" and "A job holds only its finished `PageResult`s", because pending images pile up.
- **Why it matters:** this is a public (if experimental) protocol, and the fake engine (task 2.2), R2's "each page is read once, whole", R10 and R13's cancellation scenario all get built against it. D6 itself says one page at a time "misses R17's warm rate". So implementing D1 as written either fails R17 or forces the implementer to redesign the public API mid-phase.
- **Fix:** before phase 02, change D1, D3 and notes.md#d2 to a batch method, for example `read_pages(images: Sequence[tuple[int, PageImage]]) -> list[PageResult]`, or `route` plus `read_batch`. Say which layer groups pages, how routes are grouped (within each run of up to 4 consecutive pages), and give the fake engine a batch-size option so the R13 cancellation test can check "at most one batch".

### Major

**M1. Phase 04's R17 warm-rate measurement uses a method the phase 01 results show is invalid with batches**
- **Where:** plan.md R17; notes.md › Benchmark kit (`measure.py`); phase 04 task 1.2.
- **What is wrong:**
  - The method: notes.md defines the warm rate as "pages 2 to N over the time from page 2's line to the end". Phase 04 task 1.2 runs `measure.py` for R17 on the local chapter.
  - The evidence against it: the phase 01 results say "with batches the progress lines arrive in groups, so `measure.py`'s per-line warm rate isn't comparable" (docs/demos/2026-12-08-docling-check/README.md:104). Phase 01 instead reported "12 pages over (wall − cold load)", which includes page 1, unlike R17's "pages after the first".
- **Why it matters:** the R17 pass/fail line in phase 04 task 1.3 would come from a measure the plan's own evidence calls not comparable.
- **Fix:** redefine the warm rate in R17 and notes.md (for example, all pages over wall minus cold load, or time to the "written to" line). Update `measure.py` in phase 04 task 1.2 to match.

**M2. The R17 risk's mitigation is stale and can't work for the phase 04 case**
- **Where:** plan.md › Risks, second bullet.
- **What is wrong:** the bullet reads "The VRAM or speed limits fail ... on the local chapter in phase 04 → the plan goes back to `update` before phase 02. The options are: allow batching (D6), relax R17 with the owner, or stop the plan."
  - Batching is already adopted (D6), so it is no longer an option.
  - A phase 04 miss can't return the plan to before phase 02, because phases 02 and 03 have already merged.
  - The phase 01 VRAM figure (4.3 GB at batch 4) was measured with at most 269 new tokens per page (demo README: "the densest page used 269 new tokens of 8,192"). So peak VRAM for a batch with a page at the cap is unmeasured, and the remaining lever after batching is unstated.
- **Fix:** split the bullet. Phase 01 is done. For phase 04, an R17 miss follows the third bullet (ship as experimental, then `update`). Name the real remaining options: batch size or cap, or relaxing R17.

### Nits

- **plan.md R1 vs phase 02 task 4.1:** the CLI adds the `--engine docling` hint whenever it catches `EngineMissingError` on the Paddle path. That includes a plain base install, so a run without `--engine` or `--format` no longer behaves "exactly as before". Only substring tests exist (tests/test_engine.py:16-17), so nothing catches this. Add it to R1 as a named exception.
- **plan.md › Phases table:** phase 01 shows "draft | 0/9", but phases/01-prototype.md has status `in-progress` and all 9 tasks ticked. The table is stale.
- **Phase 03 task 2.1 / Rollout "After the tag":** README.md:152 and ADR-0003 tell dependents to copy "the two extras" and the conflicts rule. Task 2.1 should explicitly update that README sentence to the three-extra rule, since `scanscribe-mcp` will copy from it.
- **plan.md › Rollout & rollback:** reverting phase 02 also removes the proposed ADR-0004 and its decision-log lines. Listing them avoids a dangling `supersedes` link if only part of the work is reverted.

### Files relevant to this review
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/02-engine.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/04-evaluation.md
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/README.md
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/prototype.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/README.md
