## Phase 02 implementation review: failure and re-run lens

**Scope:** diff `647d1fe..41302bc`, judged against plan.md and phases/02-engine.md. I didn't open docs/reviews/ or reviews.md.

**Verdict:** no Blocker or Major findings. Stopping and re-running is handled well. The source closes on every path through a context manager (pages.py:76-85). The output is written only after every page is read, and `write_atomic` deletes its temp file on any `BaseException` (output.py, `write_atomic`). The Hugging Face cache is the only other thing that persists. The findings below are mismatches I either couldn't verify or judge minor.

### The units and their side effects, in order

**CLI Docling path** (`cli.py` `_run` → `convert`):
1. `parse_args`.
2. `check_engine_options` rejects bad options with exit 2. Nothing has been touched yet.
3. `resolve_output`.
4. `open_source(input, dpi, 1)`: check-first; PDF handle open.
5. `document_engine_factory(device)`. With the real loader (engine.py, `load_document_engine`) this does:
   - imports the adapter, which imports torch, transformers and docling_core;
   - `resolve_device`, which queries CUDA;
   - prints `Using device:`;
   - `AutoProcessor.from_pretrained` and `AutoModelForImageTextToText.from_pretrained`. The first run downloads into `~/.cache/huggingface`, the only persisted side effect besides the output;
   - `.to(cuda)`.
6. `extract_source` (api.py). For each page:
   - render;
   - `on_page`, which prints progress;
   - append to the batch;
   - every 4th page, `read_pages`, which runs routing per page, then generation per route, then decoding.
7. Source closed.
8. `export_document`.
9. `write_atomic`: temp file, fsync, chmod, `os.replace`.
10. `_report_flags` (stderr).
11. "written to" line.

**What each failure leaves behind:**
- **Failure before any save:** steps 1 to 8 write nothing. A failure leaves the output unchanged and leaves no temp file. `test_a_failure_on_page_2_leaves_an_existing_output_unchanged` covers this.
- **Death mid-download:** the Hugging Face cache keeps `.incomplete` blobs, and the next online run resumes them. The next offline run gets the R21 line. The phase 01 demo README shows offline runs reading the commit-pinned cache.
- **Ctrl-C:** `run` turns `KeyboardInterrupt` into exit 130, and the `with` blocks restore stdout and close the source. In the library, a cancel raised from `on_page` stops before the pending batch is generated (api.py `extract_source`), as D6 says. `test_on_page_raising_stops_before_its_batch_and_closes_the_source` tests this.
- **Overlapping runs:** temp names are random and created with `O_EXCL`, so the last rename wins and each file is whole. Each run loads its own model on the GPU.

### Findings (all Nit)

Each Nit gives the location, what is wrong and why it is a Nit.

- **`docling_engine.py:206-214` (R11, R18, D6): a mixed batch is never tested on the real model or with a realistic fake.** The fake `generate` (tests/test_docling_engine.py:148) pads finished rows on the left of the new tokens. Real `generate` appends `generation_config.pad_token_id` after the stop token. The truncation count only removes `tokenizer.pad_token_id` and one trailing `tokenizer.eos_token_id`.
  - **Failure scenario:** a short page shares a route batch with a page that runs to the cap. If either id differs from the generation config's ids, the short page keeps up to 8,191 padding or stop tokens. It could then be decoded with junk, or be flagged `truncated`/`decode_error` when it isn't.
  - **Why only a Nit:** I couldn't check the model's `generation_config` without leaving the repository. Phase 01's "identical output" for batches of 4 is indirect evidence that it works. The model test caps both pages at 24 tokens, so neither layout tests a capped page beside an uncapped one.
  - **Test that would expose it:** a right-padding fake, plus a model test that sets `TOKEN_CAP` between the two pages' natural lengths so that one page caps and the other doesn't, then asserts the short page is not truncated and has blocks.
- **`docling_engine.py:162-163` (R21): every `OSError` from `from_pretrained` becomes the "not in cache … run once with network access" line.** That includes a full disk (ENOSPC) during the first download, or a cache directory the user can't write. A re-run online fails the same way, and the user is told to do something that won't help; the real cause is visible only with the debug variable. A test with a fake raising `OSError(errno.ENOSPC)` would show the misleading line.
- **`engine.py` `load_document_engine` (R3), first partial-install case:** any `ModuleNotFoundError` whose top-level name is in `_DOCLING_MODULES` maps to "not installed". A `docling_core` that is installed but too old, without `transforms.deserializer.doclang`, gets told to run `uv sync --extra docling` even though it is present.
- **`engine.py` `load_document_engine` (R3), second partial-install case:** a broken torch raises `OSError` or `ImportError` (for example a missing libcudnn after an interrupted `uv sync`), not `ModuleNotFoundError`. That error goes past the R3 hint as a raw error line.
- **`engine.py` `load_document_engine` (R3), third partial-install case:** torchvision is imported lazily, inside `from_pretrained`, so if it alone is missing the user gets a bare "No module named torchvision" line, not the R3 hint.
- **`cli.py` `convert`, Docling branch (R21, R22):** with the real loader, stderr shows `Using device: gpu:0` before the R21 error line. The plan says "exit 1 with one line"; this mirrors Paddle's existing behavior, and no CLI-level test checks R21's stderr line count.
- **`cli.py` `check_engine_options` (R22):** the check is `startswith("gpu")`, so `--device gpux` or `--device gpu` pass as usage-valid. They then fail in `resolve_device` with exit 1 instead of exit 2. This is only cosmetic.
- **`cli.py` `convert` (R18):** the truncated and undecodable notices print only after `write_atomic`. A Ctrl-C or death in that window leaves a replaced output whose truncated pages are never reported, because the text format marks them only on stderr. A Ctrl-C there also returns 130 although the file was written. The window is small, and the ordering is what the plan specifies.
- **`api.py` `extract_source` (D1, D3):** the length and page numbers of `read_pages`' return value aren't checked. A third-party engine that returns fewer or misnumbered results gives silently misnumbered output. A `batch_size` below 1 never flushes until the end, so the whole document goes into one batch.
- **`docling_engine.py:223-241` (D1):** `images` and `results` are dicts keyed by page number. A direct `read_pages` call with a repeated number drops one image and returns the same result twice. `extract_source` never repeats a number; the protocol doesn't forbid it.
- **`docling_engine.py:156, 224` (ADR-0001, ADR-0002):** `contextlib.redirect_stdout` changes `sys.stdout` for the whole process. Two overlapping `read_pages` or loads in threads of one long-lived process, such as an MCP server, can restore the wrong stream and leave stdout pointing at stderr. ADR-0002's "one job per process" puts this out of contract, and `paddle_engine` uses the same pattern.
- **`docling_engine.py:72-80` (R22):** "usable" means only that `is_available()` returns true and at least one device exists. A GPU that is visible but full fails at `.to(device)` or `generate` with a raw CUDA OOM line, not the R22 line. This is acceptable, since the plan only promises the line for no CUDA device.
- **`tests/conftest.py` `pytest_sessionfinish` (R9):** with `SCANSCRIBE_MODEL_TESTS=1` the whole leak check is skipped, Paddle modules included. A full-suite run with the model tests enabled can't catch a unit test that imports the real stack. CI never sets the variable, so R9 holds in CI.
- **`output.py` `write_atomic` (R13):** a SIGKILL between creating the temp file and `os.replace` leaves an orphan `.<name>.<hex>.tmp`, and nothing cleans it up later. This predates the diff and the Docling path only reuses it.

### Helper behavior relied on

- `PdfSource.images` (src/scanscribe/pages.py:166-181) renders and closes each page before it yields the page, so stopping a batch early leaks nothing. `close()` (pages.py:183-187) can safely be called twice.
- `write_atomic` (src/scanscribe/output.py, after `_TEMP_ATTEMPTS`) uses `O_EXCL` and random names, cleans up on `BaseException`, and replaces the file with `os.replace`.
- `load_engine` (src/scanscribe/engine.py:86-105): only the exact `ENGINE_MISSING_MESSAGE` is rewritten into `PADDLE_MISSING_HINT` (cli.py `convert`), so the library message is unchanged (R1, R3).

### Files

- /home/geo/develop/projects/scanscribe/src/scanscribe/docling_engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/output.py
- /home/geo/develop/projects/scanscribe/tests/test_docling_engine.py
- /home/geo/develop/projects/scanscribe/tests/conftest.py
- /home/geo/develop/projects/scanscribe/tests/test_model.py
