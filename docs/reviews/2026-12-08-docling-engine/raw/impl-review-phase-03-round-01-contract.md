## Review: phase 03 (Structured exports and docs), diff 8e4c975..4ca6c14

I found no Blocker and no Major findings. The code keeps R5 to R8, and each of their scenarios has a test that would fail without the code. What's left are Nits: places where a test can't observe a promise, places where the docs and code disagree, and spots where small duplicated tables could drift.

### Promise map (each promise, the code that enforces it, the test that fails without it)

- **R5** (a structured format with Paddle is exit 2, names `--engine docling`, before any page is read)
  - Code: `src/scanscribe/cli.py:129-131`. It runs in `_run` before `resolve_output` (`cli.py:296-297`).
  - Test: `tests/test_cli_docling.py::test_a_structured_format_without_docling_is_a_usage_error`, parametrized over all three structured formats. It uses `pages_never_read` and checks that neither factory was called and nothing was written.
  - Text with Paddle still works: `test_text_format_works_with_paddle`.
- **R6** (the default suffix follows the format)
  - Code: `src/scanscribe/output.py:101` (`SUFFIXES`), `output.py:122-133`, and `cli.py:161`.
  - Tests: `test_the_default_output_is_named_by_format` (all four formats), `test_a_folders_default_output_is_its_sibling_by_format` (`Vol.2.json`), and `tests/test_output.py::test_the_default_suffix_follows_the_format`.
  - Task 1.3's "output inside a folder input" case is covered by `test_a_structured_output_that_would_be_a_page_of_the_folder_is_a_usage_error` and `..._that_is_not_a_page_is_allowed`.
- **R7** (every format keeps source page numbers)
  - Text: unchanged `format_pages`.
  - Markdown: `output.py:48-54`, tested by `test_export_markdown_marks_each_page_and_keeps_the_engines_markdown` (pages 1, 2, 3 in order).
  - HTML: `output.py:57-65`, tested by `test_export_html_wraps_each_page_in_a_numbered_section`.
  - JSON: `output.py:68-96` puts `page` and `order` on every block, tested by `test_export_json_follows_schema_version_1`.
  - CLI and library agree in every format: `test_cli_output_equals_the_library_export[FORMATS]`.
- **R8** (structure is never invented)
  - Exporter: `output.py` only adds markers, the head and `<section>` tags, and copies `level`, `rows` and `bbox` as given (`output.py:68-77`). A page whose `markdown` or `html` is `None` gets its marker only (`output.py:52, 61`).
  - Tests: `test_a_paragraphs_only_page_gains_no_structure`, `test_a_page_without_rendered_output_keeps_only_its_marker`, and, against the real docling-core, `tests/test_model.py::test_real_docling_core_adds_no_structure_to_a_paragraphs_only_page`.
- **Task 1.1 / D2** (`markdown` and `html` filled, headers and footers included, `html` as the body fragment, a render failure is a `decode_error`)
  - Code: `src/scanscribe/docling_engine.py:66, 159-184, 283-291`.
  - Tests: `tests/test_docling_engine.py::test_each_page_carries_its_markdown_and_the_html_body`, `test_a_page_that_wont_render_is_a_decode_error[render_fail|no_body]`, `test_a_page_without_decoded_output_has_no_markdown_or_html`, `test_a_truncated_page_that_decodes_keeps_its_markdown`.
  - The layer set is checked by assertions inside the fake (`tests/conftest.py:428-441`).
- **Task 1.4** (`score.py` reads the export): `tests/test_score.py`, for both the JSON and the text export.
- **D3** (`export_document` lives in `output.py`; text reuses `format_pages`): `output.py:39-45, 104-119`. The existing `test_export_text_is_the_default_and_reuses_format_pages` still passes.

### Nits

1. **`tests/test_model.py:674`, R8 second scenario and task 1.2: the real docling-core test is gated more tightly than the task says.**
   - Task 1.2 says the test is "skipped without `docling-core`".
   - In fact the module-level `pytestmark` (`test_model.py:22-28`) skips it unless `SCANSCRIBE_MODEL_TESTS=1`, and that marker's reason says the run needs a GPU and the cached model. The test itself needs neither.
   - The placement is justified by R9's session-end import check, but in a `docling` environment where the variable isn't set, R8's only real-decoder check silently skips.
   - I can't verify the "run once in a docling environment" claim from the diff.

2. **`docling_engine.py:165-169`, D2 headers and footers: no test can observe whether the real docling-core includes them.**
   - The fake only asserts that the argument `{BODY, FURNITURE}` was passed (`conftest.py:429, 436`). The real-core test uses a paragraphs-only page, which has no header or footer.
   - Failure: if docling-core ignored or renamed `included_content_layers` in a newer 2.x release (the extra allows `>=2.110.0,<3`), Markdown and HTML would silently drop page headers and footers. No test would fail.
   - A setup that would observe it: a real-core test that decodes a DocLang page with a page header and footer, then asserts both appear in `decoded.markdown` and `decoded.html`.

3. **`docling_engine.py:167-168`, task 1.1: a whole run can turn into decode errors without any test failing.**
   - `page.index("<body>")` matches only a bare `<body>` tag.
   - Failure: if a docling-core release emitted `<body class=...>`, every page would become a `decode_error` with no blocks, so the text and JSON formats would lose every page as well.
   - The real-core test would catch this, but only when it actually runs (see Nit 1).
   - This follows from the contract (any render failure is a `decode_error`).

4. **`docling_engine.py:182` vs `cli.py:218`, task 1.1: rendering failures now cost pages in formats that don't use the rendering.**
   - Rendering runs for every format, and a render failure drops the page's blocks too.
   - Failure: with `--format text` or `json`, a page that decoded fine but whose HTML render fails loses its text, even though neither format uses the HTML.
   - The contract requires this ("A render failure makes the page a `decode_error`"); it is reported so the engineer can see the consequence.

5. **`notes.md:113-115` vs `docling_engine.py:66`, D2: the notes describe a different layer set from the code.**
   - The notes, added in this diff, say the adapter passes `included_content_layers=set(ContentLayer)`.
   - The code passes `{ContentLayer.BODY, ContentLayer.FURNITURE}`.
   - The code matches the blocks; the note is wrong. If someone "fixes" the code to match the note, BACKGROUND, INVISIBLE or NOTES content could reach Markdown and HTML that the blocks don't have.

6. **`output.py:27, 98, 101`, D3 and R6: three tables keyed by format.**
   - `FORMATS`, `_WRITERS` and `SUFFIXES` each list the same four formats.
   - Failure: a format added to `FORMATS` but not to `_WRITERS` or `SUFFIXES` raises `KeyError` (`output.py:119`, `cli.py:161`) instead of a usage error.
   - Suggestion: derive `FORMATS` from `_WRITERS`, or check at import time that the keys match.

7. **`output.py:83` vs `docs/demos/2026-12-08-docling-check/prototype.py:258-264` and `converter.py:40-45`, D2: two other writers of the same schema.**
   - The benchmark kit has its own `schema_version: 1` writers alongside `_json`.
   - Failure: if the shape changes in one place and not the others, phase 04's benchmark output drifts from what the CLI exports.
   - Mitigation: `test_score.py` now pins `score.py` against the exporter.

8. **`tests/test_cli.py:566` and the fixture removed at `test_cli.py:26-34`, R1: existing tests were edited beyond the allowed lists.**
   - R1 says that across phases only `PUBLIC_API` and `NO_PADDLE_SCRIPT` in `tests/test_entry_point.py` gain entries.
   - This diff changes the stub signature in `test_ctrl_c_during_the_path_check_exits_130` (it now takes `format`) and moves `pages_never_read` into `tests/conftest.py:197-204`.
   - Behavior is unchanged, but this breaks R1's scenario as written. The stub edit was forced because `cli.py:297` now passes three arguments.

9. **`cli.py:76-82`, R1: `--help` output for `-o` changed.**
   - A run that sets neither `--engine` nor `--format` (`scanscribe --help`) now prints different help.
   - Adding a new option forces this, and D10 protects only `--lang`'s help.

10. **`cli.py:221`, R6: the success message says "text" for every format.**
    - "Extracted text written to …" is printed for markdown, json and html output too. It is cosmetic.

11. **`output.py:48-65` with `docs/integration.md:102-104`, R18: truncated pages are invisible in Markdown and HTML.**
    - A truncated page that decodes keeps its partial Markdown and HTML with no mark in the file. Only stderr (and the JSON flags) show it.
    - Yet `integration.md` tells `study-book-chapter` to read Markdown, so that tool can't see which pages are incomplete.
    - No requirement asks for a mark in these formats.

12. **`output.py:36-39`, R7: the HTML head has no `<title>`.**
    - HTML5 requires a `<title>` for a valid document. R7 doesn't require one.

13. **`tests/test_output.py:254` vs `tests/test_model.py:695`, R8: the two tests check different heading tags.**
    - The fake-result test checks `<h1>` to `<h3>` and `<table>`. The real-core test checks `<h1>` to `<h4>`, `<table>` and `<img>`.
    - Neither checks `<h5>`, `<h6>` or `<ul>`/`<li>`. The gap is weak because this exporter never adds tags.

14. **`docling_engine.py:144` (phase 02 code) vs the docling-core Markdown and HTML, R8: formats disagree on labels outside `_KINDS`.**
    - For example, `code` becomes a `paragraph` block in JSON and text, while docling-core may render it as a code fence or `<pre>`.
    - The engine produced that structure, so R8 still holds, but the formats don't agree with each other.

### Reuse and placement

- Every helper the diff adds is new to the repository: `_LAYERS`, `Decoded`, `render`, `_markdown`, `_html`, `_block_json`, `_json`, `_WRITERS`, `SUFFIXES`, `SCHEMA_VERSION`, the `pages_never_read` move, and the fake's `render_fail`, `no_body`, `export_to_*`.
- Each sits where similar logic already lives: rendering in the adapter, the writers beside `format_pages`, the shared fixture in `conftest.py`.
- `_LAYERS` removes the duplicate set that used to be in `blocks_from`.
- `default_output_path` was extended rather than copied.
- The only duplication is listed in Nits 6 and 7.

### Files
- /home/geo/develop/projects/scanscribe/src/scanscribe/output.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/docling_engine.py
- /home/geo/develop/projects/scanscribe/tests/test_output.py
- /home/geo/develop/projects/scanscribe/tests/test_cli_docling.py
- /home/geo/develop/projects/scanscribe/tests/test_docling_engine.py
- /home/geo/develop/projects/scanscribe/tests/test_model.py
- /home/geo/develop/projects/scanscribe/tests/test_score.py
- /home/geo/develop/projects/scanscribe/tests/conftest.py
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
