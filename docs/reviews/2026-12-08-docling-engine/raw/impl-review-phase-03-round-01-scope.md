## Phase 03 implementation review, scope lens (diff 8e4c975..4ca6c14)

There are no Blocker or Major findings. Each mechanism holds at the scope the plan promises:

- **R5 check:** it runs in `check_engine_options` before `resolve_output` and before `open_source`. `pages_never_read` tests it for all three structured formats.
- **R6 suffix:** it is computed once per run from `SUFFIXES[format]`, so the existing folder-page check now applies to every suffix. Tests cover every format, a folder sibling and the `-o` page-name case.
- **R7 markers:** they are emitted per `PageResult` while iterating `result.pages`. That makes them independent of the 4-page batching (D6). The CLI-vs-library equality test runs 5 pages, which is 2 batches, in every format.
- **R8:** markdown and html are only ever taken from docling-core. A page whose markdown or html is `None` or empty emits its marker only.
- **Rendering vs blocks:** rendering and `blocks_from` use the same `_LAYERS` set, so the two stay aligned.
- **Pages flagged `truncated` that still decode** keep their markdown and html. Tests cover both that and the render-failure-is-decode_error path.

### Nits (each is a mismatch I'd accept or couldn't fully verify)

- **/home/geo/develop/projects/scanscribe/src/scanscribe/docling_engine.py:159-169 and 172-184 (task 1.1, R23, D3).** Rendering now gates the blocks.
  - **Scenario:** a docling-core release inside the allowed `>=2.110.0,<3` range writes `<body class=...>` or no `<body>`. Then `page.index("<body>")` raises on every page, every page becomes `decode_error`, and its already-decoded blocks are dropped. The text and JSON exports go empty because of a change that affects HTML only.
  - **Why it's only a Nit:** task 1.1 requires this behavior, and the repo's `uv.lock` pins one version. A dependent project such as `scanscribe-mcp` resolves its own lock, though.
  - **Tests:** the fake `no_body` case covers the mechanism. Only `test_model.py`, run with the real docling-core, would catch the version drift.
- **/home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md (D2 "Rendering" bullet).** It says the adapter passes `included_content_layers=set(ContentLayer)`. The code passes `{BODY, FURNITURE}` (`docling_engine.py:66`). The code matches D2 and `blocks_from`; the note is wrong.
- **/home/geo/develop/projects/scanscribe/tests/test_model.py:674-695 (R8).** Coverage of the real docling-core check:
  - The HTML check covers `<h1`..`<h4`, `<table` and `<img`, but not `<h5`/`<h6`/`<th`/`<td`.
  - The Markdown check covers only lines starting with `#` or `|`, not setext headings.
  - "Box" is shown only through `block.bbox is None`. Nothing checks for a box representation in the rendered HTML.
  - I can't confirm the test was "run once in a docling environment" as task 1.2 asks: it is skipped in CI and the diff holds no evidence of the run.
- **/home/geo/develop/projects/scanscribe/tests/test_score.py:931-941 (task 1.4, R23).** `fake_result` marks page 3 `decode_error` but still gives it the truth's blocks. Real decode_error pages have no blocks (R23), so the full-score assertion is reached with output the engine can never produce. The test still shows the JSON is read unchanged.
- **/home/geo/develop/projects/scanscribe/src/scanscribe/cli.py:223 (R6, cosmetic).** The progress line still says "Extracted text written to …" for json, html and markdown outputs.
- **/home/geo/develop/projects/scanscribe/tests/test_cli_docling.py:505-520 (R7).** The every-format CLI test compares the CLI against `export_document(extract(...))`, which is the same code path. A page-order bug in both would pass it. Marker order at the multi-batch scope rests on phase 02's `extract` order test plus `_document()`, which has 3 synthetic pages and no batching. That is acceptable because the exporter has no batch dependence.
- **/home/geo/develop/projects/scanscribe/tests/test_cli_docling.py:530-545 (R5).** The R5 test never passes `--engine paddle` explicitly; only the default engine is exercised. The code branch is `args.engine != "docling"`, so behavior is identical either way.
