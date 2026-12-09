## Scope review: phase 02 of the docling-engine plan (647d1fec..41302bcd)

I found no Blockers and no Majors. Each mechanism is created, reset and checked at the scope the plan sets for it:

- **Token cap (D6, R11):** it applies per page. `max_new_tokens` is set once per `generate` call. Because inputs are padded on the left, every row's new tokens start at the same index (`docling_engine.py` `_generate`). `truncated` is computed per row as `count >= TOKEN_CAP`.
- **Batches (D6):** a run of `batch_size` pages is gathered in `extract_source` (`api.py`). `batch` is reset after each `read_pages` call, and a short final run is flushed. `read_pages` splits each run by route into at most two `generate` calls of 4 pages or fewer, and returns results in page order. Tests cover a 6-page, 2-batch run and a mixed-route batch.
- **Cancellation (D6):** `on_page` runs before a page joins its batch, so a raise on page 2 stops before any batch is generated. `test_on_page_raising_stops_before_its_batch_and_closes_the_source` checks `batches == []`.
- **Model load (R10):** the model is held on the `DoclingEngine` instance, and neither `extract_source` nor `extract` builds an engine. The CLI calls the factory once per run.
- **Check-first and atomic write (R13):** the CLI opens the source before calling `document_engine_factory`, and `write_atomic` runs only after `extract_source` returns. Both are tested.
- **R22 order:** `resolve_device` runs before `DoclingEngine(...)` and before `on_device`. This is tested at the loader level.

### Nits (one line each)

1. `tests/test_docling_engine.py` fake `Model.generate` (around line 140) · R11, D6 · The fake puts the PAD filler before a finished row's tokens (`[PAD]*(width-len)+row`). Real HF `generate` puts it after EOS. The adapter strips PAD anywhere, so both layouts pass, but the fake never models the real one. The case where the post-EOS filler matters for the count is one capped page plus early-finishing pages in the same batch, and it has never been run on the real model. Phase 01 forced all 4 pages to the cap, and the cap-24 model test truncates both pages. Phase 01's "batch 4 output identical to batch 1" suggests the real filler is the tokenizer's pad, so this is likely fine. It is unverified at that scope.
2. `docling_engine.py` `_generate` · R11 · The count `len([t for t in row if t != pad])` would also drop a real token whose id equals the pad id. And if the generation config's pad differs from `tokenizer.pad_token_id`, early-finished rows would count as full width. A page that finished early in a batch with a capped page would then be wrongly marked `truncated`. This is unverified; counting up to the first EOS would not depend on the pad id.
3. `api.py` `extract_source` · R10 · The R10 scenario ("one engine and two `extract` calls, model built once") is only covered in pieces. `test_one_engine_serves_two_extract_calls` uses `FakeDocumentEngine`, which has no build counter (task 2.2 asked for one). The real adapter's load count (`test_one_engine_builds_its_model_once`) is checked over two `read_pages` calls, not two `extract` calls. The property holds by construction, so this is a test-scope gap only.
4. `cli.py` `check_engine_options` and `docling_engine.py` `resolve_device` · D8, R22 · The CLI lets any `--device` starting with `gpu` through, but the adapter accepts only `gpu:N`. Bare `--device gpu`, which Paddle accepts (its `resolve_device` passes it through), therefore fails with exit 1 instead of mapping to `cuda:0` or being a usage error. `gpux` also gets exit 1 rather than 2.
5. `tests/conftest.py` `pytest_sessionfinish` · R9 · With `SCANSCRIBE_MODEL_TESTS=1` the whole leak check is skipped for the entire session, Paddle included, not just for `tests/test_model.py`. CI never sets the variable, so it is acceptable, but the exemption is wider than the one file that needs it.
6. `docling_engine.py` `DoclingEngine.__init__` · R21 · Every `OSError` from either `from_pretrained` call becomes "not in the local cache … run once with network access". A permission error or a corrupt cache file would get a misleading message.
7. `tests/test_cli_docling.py` · R21, R22 · Two CLI-level scenarios are only tested at the loader level, through fake modules. R21's "exits 1 with that line and writes no output" is never run through `run()` with a factory that raises `MODEL_MISSING_MESSAGE`. The same is true of R22's first scenario. The generic error path makes both very likely to hold.
8. `tests/test_cli_docling.py` `test_truncated_and_undecodable_pages_are_named_on_stderr` and `test_flags_pass_through_untouched` · R18, R11 · The flags are tested only within one batch (3 pages, batch size 4). Nothing checks that flags and "the run continues with the next page" carry across a batch boundary. The code has no batch-scoped state that would break this.
9. `tests/test_cli_docling.py` `test_a_failure_on_page_2_leaves_an_existing_output_unchanged` · R13 · This uses `batch_size=1`, so the failure is per page. With the shipped batch size of 4, a failure on page 2 fails the whole first batch. The output stays unchanged either way, so the default batch size is just not exercised.
10. `api.py` `extract_source` · D1, R13 · The code does not check `batch_size >= 1`, or that `read_pages` returned one result per page with matching numbers. An engine with `batch_size` 0 would get every page in one call. An engine that returns fewer results would silently drop pages from the `DocumentResult`, breaking the page-order contract without any error.

### Relevant files
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/docling_engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/tests/test_docling_engine.py
- /home/geo/develop/projects/scanscribe/tests/test_extract.py
- /home/geo/develop/projects/scanscribe/tests/test_cli_docling.py
- /home/geo/develop/projects/scanscribe/tests/conftest.py
