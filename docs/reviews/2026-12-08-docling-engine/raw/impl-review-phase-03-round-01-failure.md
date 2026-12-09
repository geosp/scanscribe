Phase 03 implementation review, failure and re-run lens. Diff reviewed: 8e4c975..4ca6c14.

I found no Blockers. One Major and seven Nits. I didn't run anything: docling-core isn't installed in this checkout, so I couldn't check its real rendering.

## The unit and its steps

The CLI's Docling path, `cli.convert` at /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py:209-225, runs these steps in order:
1. `check_engine_options` and `resolve_output(args.input, args.output, args.format)` (cli.py:296-297). Pure checks: no writes.
2. `open_source` validates every page before anything else (pages.py).
3. `document_engine_factory(device)` loads the model.
4. `extract_source` reads batches through `DoclingEngine.read_pages`. For each page, `decode()` deserializes, then `blocks_from`, then `render()` (docling_engine.py:150-172). The results are held only in memory.
5. `export_document(result, args.format)` (output.py:117-131).
6. `write_atomic(output, text)` (output.py:137-171): an O_EXCL temp file, fsync, chmod, `os.replace`. Any BaseException unlinks the temp file.
7. `_report_flags`, then the final progress line.

How each failure case plays out:
- **Failure before anything is saved** (steps 1 to 5, including Ctrl-C): nothing is written and any existing output is unchanged. A re-run starts from scratch. This matches R13 and the existing atomic-write test.
- **Death after `os.replace` but before `_report_flags`:** the output is complete, but the stderr lines about truncated or undecodable pages are lost. A re-run prints them again. Acceptable.
- **A partly applied write:** not possible. An interrupted temp write is unlinked. A SIGKILL can leave a `.<name>.<hex>.tmp` file, but `is_page_name` ignores dotfiles (pages.py:41), so a later folder run doesn't treat it as a page.
- **Output left by a previous run under the same name:** suffixes are separate per format, so `book.txt`, `book.md`, `book.json` and `book.html` never collide. The same name is replaced atomically, keeping its mode. See the Major finding for the case where the replacement is worse than what it replaces.
- **Cancellation:** unchanged from phase 02. A cancel stops at the next batch boundary and nothing is written.
- **Two runs at once:** random temp names; the last `os.replace` wins and nothing is corrupted. This behaviour predates the phase.

## Findings

### F1 · Major · docling_engine.py:150-160 and 168-172 · D2, task 1.1, R23, R13

**What goes wrong:** a rendering problem that hits every page turns the whole run into empty pages, exits 0, and atomically replaces a good earlier output.

`render()` finds the body with `page.index("<body>")` and `page.rindex("</body>")`, and any exception counts as a `decode_error`.

**Scenario:**
1. A dependent project resolves docling-core from the range `docling-core>=2.110.0,<3` (pyproject.toml:31). Only this repository's lock pins 2.110.0.
2. A later 2.x release emits `<body class=...>`, or changes how `export_to_markdown` or `export_to_html` accept `included_content_layers`.
3. `render()` then raises on every page.
4. Every `PageResult` becomes `decode_error`, with no blocks and no Markdown or HTML.
5. `convert` writes an output with all pages empty, prints one stderr line per page, and exits 0.
6. On a re-run, `write_atomic` replaces the good `book.txt` or `book.md` from the previous run with this empty one.

**Why this is new:** the `text` and `json` formats need no rendering, but they now lose their blocks too. In phase 02, text output needed only `deserialize_str` and `blocks_from`.

**Evidence:**
- docling_engine.py:156-157: `start = page.index("<body>") + len("<body>")` / `end = page.rindex("</body>")`
- docling_engine.py:168-172: `return Decoded(blocks_from(doc), *render(doc))` inside `except Exception: return None`

**Contract tension:** task 1.1 asks for this ("A render failure makes the page a `decode_error`"). But R23 defines `decode_error` as output that "won't decode", and the README's schema says decode_error means "couldn't be read". A page that decoded but failed to render is reported the same way, and the blocks the engine did produce are thrown away.

**Possible fixes:**
- Keep the blocks and set `markdown`/`html` to None when only rendering fails; R8 is still met, because the page exports as its marker only.
- Match `<body[^>]*>`.
- Fail the run, or exit non-zero, when every page is a `decode_error`.

**Test that would expose it:** a fake `Doc` whose `export_to_html` returns `<body class='x'>…</body>`. Today all pages come back as `decode_error`, and `--format text` writes empty pages with exit 0 over an existing output.

### Nits

- **tests/test_model.py:113-141 · task 1.2:** the real-docling-core R8 test is gated on `SCANSCRIBE_MODEL_TESTS=1` (test_model.py:22-28), which per its reason needs a GPU and the cached model. The task asks for a test "skipped without `docling-core`". The test needs neither a GPU nor the model, so a docling environment without them never runs it. Acceptable only if the owner's one run happened with the variable set.
- **notes.md, "Rendering" bullet · D2:** the notes say the adapter passes `included_content_layers=set(ContentLayer)`, but the code passes `{BODY, FURNITURE}` (docling_engine.py:66). If docling-core adds layers, the two differ. The code is consistent with `blocks_from`; only the notes text is wrong.
- **README JSON table, `pages[].decode_error` · R23, D2:** it says "stayed under the cap but couldn't be read". A render failure, and a truncated page whose decode or render failed, are not described: the latter has `truncated: true` with no blocks, while the README says only "blocks may be incomplete".
- **cli.py:223 · R6:** the progress line says "Extracted text written to …" for json, html and markdown output too. Cosmetic.
- **output.py:97 and 165 · R7:** `json.dumps(..., ensure_ascii=False)` followed by `text.encode("utf-8")` raises `UnicodeEncodeError` on a lone surrogate. That happens only after the whole GPU run, and re-runs fail the same way. A surrogate is unlikely from the tokenizer or XML decoding, and the text format has the same exposure. Not verified.
- **output.py:51-52 and 61-62 · R8:** `if page.markdown:` treats an empty-string render the same as None. This is harmless and matches "marker only".
- **tests/conftest.py:584-597 · task 1.1:** the fake's `export_to_html` mimics 2.110.0's exact `<body>` tag, so CI can't detect the drift in F1. Only the gated real test covers it.

## Checked and fine

- **R5:** checked before `resolve_output` and before any page is read; the `pages_never_read` test covers it.
- **R6:** `SUFFIXES` and `default_output_path` work for both files and folders.
- **R7:** page markers are correct in every format, and each JSON block carries `page`.
- **JSON shape:** matches notes.md#d2.
- **CLI equals library export:** the test is parametrized over `FORMATS`.
- **score.py:** reads the JSON and text exports unchanged.
- **Output inside a folder input:** a structured output inside the folder is allowed and is never listed as a page on re-runs, because `is_page_name` filters by image extension.
