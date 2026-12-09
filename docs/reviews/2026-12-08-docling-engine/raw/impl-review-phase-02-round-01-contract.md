## Phase 02 implementation review (contract lens)

Diff reviewed: 647d1fec..41302bcd. I read the code and tests only. I ran nothing and did not open the upstream packages, which live outside the repository, so claims about docling-core and Transformers behaviour are marked unverified.

**Overall:** no Blockers. One Major finding, which is about what the tests can observe rather than a confirmed bug. The rest are Nits.

### Promise map (enforcing code, then the test that would fail without it)

- **R1:**
  - Paddle path unchanged: `cli.py` `convert` (Paddle branch), with `_report_page` printing the same progress text.
  - `--lang` help unchanged.
  - Byte-identical Paddle outputs for both extras are recorded in `docs/demos/2026-12-08-docling-check/README.md` (phase 02 task 5.1).
  - Tests: the existing suite, plus `test_lang_default_still_equals_en_but_an_explicit_one_is_told_apart`.
- **R2:** `cli.py` `convert` Docling branch (`open_source(args.input, args.dpi, 1)`). Test: `test_docling_reads_every_page_once_whole_and_writes_text`.
- **R3, scenario 1:** `engine.py` `load_document_engine` catches `ModuleNotFoundError` and raises `DOCLING_MISSING_MESSAGE`. Tests: `test_a_missing_docling_extra_names_its_install_command` (`no_docling`) and the CLI test `test_missing_docling_extra_names_its_install_command`.
- **R3, scenario 2:** `cli.py` `convert` re-raises with `PADDLE_MISSING_HINT`. Tests: `test_missing_paddle_names_both_builds_and_the_docling_engine` and `test_the_library_message_is_unchanged`.
- **R4 and R22 scenario 2:** `cli.py` `check_engine_options`, called in `_run` before `resolve_output` and `convert`. Test: `test_options_docling_cant_honor_are_usage_errors_before_it_loads` (columns, `--lang es`, `--lang en`, `--device cpu`).
- **R9:** `docling_engine.py` is the only module that imports torch, transformers or docling_core (checked with grep over `src/`); `load_document_engine` imports it lazily. Tests:
  - `conftest.py` `pytest_sessionfinish` with `ENGINE_PACKAGES`
  - `test_session_check_fails_a_run_that_imported_an_engine_package`
  - `NO_PADDLE_SCRIPT`'s leak list
- **R10:** the model is loaded once in `DoclingEngine.__init__`. Tests: `test_one_engine_builds_its_model_once` and `test_one_engine_serves_two_extract_calls`.
- **R11:** `truncated = count >= TOKEN_CAP` in `DoclingEngine.read_pages`, and `decode()` returns None when decoding fails. Tests:
  - `test_a_runaway_page_is_truncated_and_the_batch_goes_on`
  - `test_a_truncated_page_that_decodes_keeps_its_blocks`
  - the real-model test `test_a_page_cut_at_the_cap_is_flagged_and_the_run_goes_on`
- **R23:** `decode_error=blocks is None and not truncated`. Tests: `test_output_that_wont_decode_under_the_cap_is_a_decode_error` and `test_any_error_reading_a_decoded_page_is_a_decode_error`.
- **R18:** `cli.py` `_report_flags`; the library prints nothing. Test: `test_truncated_and_undecodable_pages_are_named_on_stderr`.
- **R12:** `REVISION` pinned, and loading is local only. Test: `test_model.py::test_the_cli_runs_offline_with_the_cached_model` (GPU, recorded in the demo README).
- **R21:** `DoclingEngine.__init__` turns an `OSError` into `MODEL_MISSING_MESSAGE`. Tests: `test_a_model_missing_offline_is_one_input_error` and `test_a_model_missing_offline_fails_in_one_line`.
- **R22, scenario 1:** `resolve_device` raises `NO_GPU_MESSAGE` before `DoclingEngine` is built. Test: `test_no_gpu_fails_before_the_model_loads`.
- **R13:** `api.py` `extract_source` / `extract`, and `convert`, which opens the source before calling the factory. Tests:
  - `test_a_bad_page_fails_before_the_document_factory_is_called`
  - `test_pages_come_back_in_order_with_progress_per_page`
  - `test_on_page_raising_stops_before_its_batch_and_closes_the_source`
  - `test_the_engine_raising_on_a_later_batch_propagates_and_closes_the_source`
  - `test_a_failure_on_page_2_leaves_an_existing_output_unchanged`
- **D1:** protocol in `engine.py` (`DocumentEngine`); keyword-only factory on `run` and `convert`.
- **D2:** `results.py`; covered by the `test_results.py` construction and immutability tests.
- **D3:** `api.py` (`extract_source`, `extract`) and `output.py` (`export_document` reuses `format_pages`). Tests: `test_export_text_is_page_marked_block_text_in_reading_order`, `test_export_text_is_the_default_and_reuses_format_pages`, `test_cli_text_equals_the_library_export`.
- **D4, D6, D7, D8:** `docling_engine.py`. Tests: `test_a_batch_is_grouped_by_route_and_returned_in_page_order`, `test_loads_the_pinned_revision_onto_the_gpu`, `test_default_device_is_the_first_gpu`, `test_without_on_device_the_device_is_printed_to_stderr`.
- **D5:** `pyproject.toml` `conflicts` and the `docling` extra.
- **D9:** `__init__.py` `EXPERIMENTAL`, the README and the decision log. Test: `test_experimental_names_are_public_docling_names`.
- **D10:** `cli.py` `_DefaultLang` / `DEFAULT_LANG`.
- **D11:** `docs/adrs/0004-second-engine-and-experimental-api.md`, status `proposed`.

### Major

**M1 · Batch padding and end-of-text handling are only tested against a fake tokenizer (D6, R11, R23, observability)**
- **Location:** `/home/geo/develop/projects/scanscribe/src/scanscribe/docling_engine.py`, `DoclingEngine._generate`:
  ```python
  tokens = [token for token in row.tolist() if token != pad]
  if tokens and tokens[-1] == eos: tokens = tokens[:-1]
  ```
  The fake in `/home/geo/develop/projects/scanscribe/tests/test_docling_engine.py` sets `EOS, PAD, BAD = 99, 98, 50`, so PAD and EOS always differ and every row ends exactly with `tokenizer.eos_token_id`.
- **Failure scenario:** a batch of 2 or more pages on the same route, where one page is short and another is long or hits the cap. If the real tokenizer's `pad_token_id` is None, generate fills finished rows with the generation config's pad, which is usually the EOS. The same happens if the model stops on a token other than `tokenizer.eos_token_id`, such as an end-of-utterance token listed in `generation_config.eos_token_id`. Either way the short page's row keeps trailing stop or pad tokens. They are decoded with `skip_special_tokens=False`, the strict XML deserializer rejects them, and the page is wrongly marked `decode_error` with no text. The count could also be off by these tokens near the cap.
- **Why the tests can't see it:**
  - `test_model.py` runs only `page01.png` (one column) and `page03.png` (two columns). These may land on different routes, which would make each batch a single page with no padding.
  - The cap test sets `TOKEN_CAP=24`, so both rows hit the cap and no padding happens.
  - The phase 01 "identical output in batches of 4" evidence came from the prototype, not this adapter.
- **Test that would expose it:** a real-model test that reads 4 self-made pages known to share a route and to differ in length in one `read_pages` call, and asserts none is `decode_error` and each text matches its single-page run. Also a fake-tokenizer case where `pad_token_id is None` or PAD equals EOS.
- **Status:** unverified against the real tokenizer. It may well be correct.

### Nits

- **conftest session check (R9):** `/home/geo/develop/projects/scanscribe/tests/conftest.py` `pytest_sessionfinish` returns early whenever `SCANSCRIBE_MODEL_TESTS=1`. That switches off the whole leak check, Paddle included, for any session with the variable set, so a unit test that leaks real `paddle` or `torch` goes unnoticed there. Running the model tests in a subprocess, or exempting only the Docling packages, would keep R9's "the test session's end-of-session check enforces it" true.
- **R10 scenario (R10):** no single test matches the scenario "one engine and two `extract` calls, then the model was built once". `test_one_engine_builds_its_model_once` (`test_docling_engine.py`) uses `read_pages` twice, not `extract`. `test_one_engine_serves_two_extract_calls` (`test_extract.py`) uses a fake with no build counter. Together they cover it.
- **Fake build counter (task 2.2):** `FakeDocumentFactory.builds` (`conftest.py`) is never used by any test. The fake engine itself has no model-build counter, which task 2.2 lists ("a model-build counter").
- **R22 at the CLI (R22, scenario 1):** no test runs the CLI with the real `load_document_engine` and the fake torch at `cuda=False` to show exit 1, one line naming Paddle and no output file. Only the loader is tested, in `test_no_gpu_fails_before_the_model_loads`. The CLI side relies on the generic `InputError`-to-exit-1 path.
- **R21 at the CLI (R21):** likewise, the CLI's exit 1 and "writes no output" aren't tested with the R21 error. It is tested only at loader and adapter level.
- **R3 scenario 2 (R3):** the CLI test fakes a factory raising `ENGINE_MISSING_MESSAGE` instead of using the existing `no_paddle` fixture with the real `load_engine`. So the real "only the docling extra installed" path is never exercised end to end.
- **`docling_engine.py` `__init__` (R21):** it catches every `OSError` from `from_pretrained` as "not in the local cache". A permission error or a full disk in the cache would then show the misleading "run once with network access" line. The `OSError` type rests on the phase 01 evidence only.
- **`docling_engine.py` `blocks_from` (R8):** it uses `set(ContentLayer)`, but the fake's `ContentLayer=["body","furniture"]` makes the `included_content_layers == {"body","furniture"}` assertion tautological. If the real enum has more layers (background, invisible, notes), their text would reach the output, contrary to the docstring ("body and furniture … alike"). Unverified, because the docling-core source is outside the repository.
- **`cli.py` `check_engine_options` (D8, R22):** `startswith("gpu")` lets `--device gpu` and `--device gpufoo` through to `resolve_device`, which then fails with exit 1 instead of 2. `--device gpu` (accepted by Paddle) is rejected even with a GPU present. `--device GPU:0` gets a misleading exit-2 message. D8 doesn't define the bare `gpu` form.
- **`api.py` `extract_source` (D1, R13):** it never checks what `read_pages` returns, neither the count nor the page numbers. A public-protocol engine that returns fewer results, or returns them out of order, would silently drop or misplace pages. A `batch_size` below 1 makes the whole input one batch.
- **`cli.py` `_report_flags` (R18):** it uses `elif`, so a `PageResult` from another `DocumentEngine` with both flags set gets only the truncated line. The real adapter never sets both.
- **`api.py` `extract_source` (D3):** D3 says "an exception from either stops the job and closes the source". `extract_source` itself never closes the source; only `extract` and the CLI do, through `with`. This matches `ocr_source`'s existing behaviour, so it is probably intended, but the wording differs.
- **R1 wording (R1):** R1's scenario says "only the pinned lists in `tests/test_entry_point.py` … gain entries". The diff also renames and parametrizes the existing `test_session_check_fails_a_run_that_imported_paddle`. Task 2.2 sanctions this.
- **`test_model.py` offline test (R12):** without `unshare` the test runs with the network up and still passes, so R12's "network disabled" goes unobserved on such a machine. The demo README records that `unshare` was used.
- **Plan status (tracking):** `/home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md`'s phase table still says `0/12` for phase 02, while every task in `phases/02-engine.md` is ticked.

### Reuse and placement (Nits)

- **`_forget_adapter` (task 3.1):** `tests/test_docling_engine.py` defines its own `_forget_adapter`, beside conftest's Paddle `_forget_adapter`. The `fake_docling` and `no_docling` fixtures live in that test file rather than in conftest next to `fake_paddle` and `no_paddle`. If the clean-up rule changes in one copy, the other goes stale and a test can see a module bound to another test's fakes.
- **Close spy (task 3.3):** the spy that wraps `pages.PdfSource.close` is copied twice in `tests/test_extract.py` (the `on_page`-raising and engine-raising tests) and already exists in `tests/test_api.py` around line 148. A shared fixture would remove the three copies.
- **Loader duplication (D1):** `engine.py` `load_document_engine` repeats `load_engine`'s import, map-to-`EngineMissingError`, resolve, report and build sequence, and the two already differ. Docling matches `exc.name.split(".")[0]`; Paddle matches `exc.name in _ENGINE_MODULES` exactly. A shared helper would keep R3 handling the same for both engines.
- **Device resolution (D8):** `resolve_device` in `docling_engine.py` and in `paddle_engine.py` duplicate the default-`gpu:0` logic with different validation. That is acceptable, since D8 makes the rules differ.
- **Already reused:** `export_document` reuses `format_pages`; `FakeDocumentEngine` reuses `nearest_color` and the palette; `load_document_engine` reuses `_print_device`. The CLI reuses `_progress`, `write_atomic` and `open_source`.

Files: `/home/geo/develop/projects/scanscribe/src/scanscribe/docling_engine.py`, `/home/geo/develop/projects/scanscribe/src/scanscribe/cli.py`, `/home/geo/develop/projects/scanscribe/src/scanscribe/api.py`, `/home/geo/develop/projects/scanscribe/src/scanscribe/engine.py`, `/home/geo/develop/projects/scanscribe/src/scanscribe/output.py`, `/home/geo/develop/projects/scanscribe/tests/conftest.py`, `/home/geo/develop/projects/scanscribe/tests/test_docling_engine.py`, `/home/geo/develop/projects/scanscribe/tests/test_cli_docling.py`, `/home/geo/develop/projects/scanscribe/tests/test_extract.py`, `/home/geo/develop/projects/scanscribe/tests/test_model.py`, `/home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md`.
