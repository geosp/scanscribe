## Review of docs/plans/2026-12-08-docling-engine (plan.md, phases 01 to 04, notes.md)

Nearly all of the plan's claims about the code check out. These all exist and work as the plan describes:
- `OcrEngine`, `load_engine(..., on_device=)`, `_print_device`, `EngineMissingError`, `ENGINE_MISSING_MESSAGE` (engine.py)
- `ocr_source`, `transcribe`, `ProgressCallback` (api.py)
- `format_pages`, `default_output_path`, `write_atomic` (output.py)
- `open_source` check-first, and `run`/`convert` (cli.py)
- `FakeEngine`, `fake_paddle`, and the session-end check in tests/conftest.py
- the inner-session leak test and `NO_PADDLE_SCRIPT` in tests/test_entry_point.py
- the mypy overrides and the two-extra `[tool.uv] conflicts` in pyproject.toml
- the 2026-11-16 `make_pages.py` and `score.py`

The D10 argparse sentinel holds: the parsed default is the same object, `--lang en` gives a new object, and `--lan=es` is caught. I checked this on Python 3.14. 3.11 and 3.12 are not installed here, but they use the same `_get_value` identity path.

I found 6 Majors and 7 Nits.

### Majors

**M1. In the CLI, the Docling model loads before the pages are checked (Decisions › D3, D1; phase 02 task 4.1; R13 scenario 1)**
- `extract(path, engine, *, dpi, on_page)` takes an engine that is already built, and opens the source itself. Task 4.1 says "The Docling path calls `extract`". So the CLI has to build the model before `open_source` runs, which breaks check-first.
- R13 asks for the opposite: "Given a bad page in a folder, when `--engine docling` runs, then it fails with `InputError` before the model loads". Task 3.3 asks to test "a bad page failing before the engine loads" at the `extract` level, which can't happen because the engine is already an argument.
- The Paddle path avoids this by calling `open_source`, then the factory, then `ocr_source` (src/scanscribe/cli.py:118-120). D3 says `extract` mirrors `ocr_source`, but its signature mirrors `transcribe` (api.py, `transcribe(path, engine, ...)`). No source-level Docling function exists for the CLI to call.
- Task 4.2 (CLI output equals `export_document(extract(...))`) makes this harder: the CLI can't take a different path without a second function.
- Needed: either a source-level function (`extract_source(source, engine, on_page)`, with `extract` wrapping it), or a stated lazy model load inside the engine. Then fix R13 and task 3.3.

**M2. D9 contradicts ADR-0002, and Open questions doesn't say so (Decisions › D9; Open questions)**
- ADR-0002 (docs/adrs/0002-public-library-api.md, Decision) says: "We will treat exactly the names in `scanscribe.__all__` as the public API ... and version that API with semantic versioning". Its Consequences say adding or removing a name "is an API change: it needs a decision-log line and a new tag that follows semver".
- D9 puts the Docling names in `__all__` (phase 02 task 4.3) but "outside the semver promise ... they may change in a minor version". Rollout says: "its names can be removed in a minor version".
- Open questions and the proposed ADR-0004 (phase 04 task 2.4) only mention superseding ADR-0001. ADR-0002 also needs to be listed, and covered by ADR-0004 or a separate ADR.

**M3. Phase 04 task 2.3 can't pass as written: there is no CPU baseline**
- Phase 01 task 2.5 stores only a GPU baseline: "Run today's `main` with `--extra gpu` on the self-made set and store the outputs as the Paddle baseline".
- Phase 04 task 2.3 asks: "`--extra gpu` and `--extra cpu` runs on the self-made set are byte-identical to the phase 01 baseline".
- Paddle's GPU and CPU outputs differ on the same input (docs/demos/2026-11-16-ocr-check/README.md: "each tool differs more between its own GPU and CPU runs ... English: 6 lines differ"). So the CPU run can't match a GPU baseline.
- Fix: store a `--extra cpu` baseline in phase 01 task 2.5 too.

**M4. R1's first scenario contradicts the phase 02 tasks (Requirements › R1; phase 02 tasks 3.2, 4.3)**
- R1 says: "Given the existing test suite, when it runs unchanged after every phase, then it passes."
- Task 4.3 must edit existing tests: the pinned `PUBLIC_API` list (tests/test_entry_point.py:41-58, asserted at :62) and `NO_PADDLE_SCRIPT` (tests/test_entry_point.py:16-29).
- Task 3.2 changes the Paddle missing-engine message. The existing tests only check substrings (tests/test_engine.py:16-17, 27), so they survive, but the public `EngineMissingError` text still changes, which affects "every existing public call must behave exactly as before".
- Reword R1 to exempt the API-pin and import-list tests, and state that the message change is allowed.

**M5. AGENTS.md's hard constraint isn't updated (Decisions › D5; Impact)**
- AGENTS.md › Working rules › Hard constraints: "Install exactly one OCR engine build: the `gpu` or `cpu` extra." AGENTS.md › What this project is also describes PaddleOCR as the only engine.
- D5 adds a third extra, `docling`, but Impact and the tasks never list AGENTS.md. Agents following AGENTS.md would treat `--extra docling` as a violation.
- AGENTS.md also says changes to constraints go in the decision log. Task 4.4 does that, but the guidance file itself stays out of date.

**M6. The required `licenses` CI job will probably fail when the docling extra is locked (phase 02 task 1.1)**
- `ci-ok` needs `licenses` (.github/workflows/ci.yml:207). That job runs dependency-review on PRs with a permissive-only allowlist (ci.yml:196-199).
- Its own comment says the `gpu` extra "pulls nvidia-* packages under NVIDIA's proprietary license", "to decide with the package metadata in hand when a PR changes them" (ci.yml:189-194).
- PyPI's Linux `torch` wheels (D5) pull many `nvidia-*` CUDA packages, plus `triton` and others, so the phase 02 PR adds new dependencies under the same proprietary license.
- Task 1.1's Verify only lists `uv lock --check`, the installs and mypy. It doesn't mention `licenses`/`ci-ok` or the issue #1 decision.
- I couldn't confirm from the repository whether dependency-review reads uv.lock. The workflow comment assumes it does.

### Nits

- **Phase 02 task 4.3:** it says "the pinned list in `tests/test_api.py`", but the list is `PUBLIC_API` in tests/test_entry_point.py:41. test_api.py has no such list.
- **Requirements › R7 and phase 03 task 1.1:** the page marker syntax for markdown and html is never defined. "page markers 1, 2 and 3" can't be tested as a golden test, and phase 03 task 2.4 tells `study-book-chapter` to depend on those markers. Fix the syntax next to the JSON shape in notes.md.
- **notes.md › Thresholds:** it says Paddle read "the real chapters with character similarity ≥ 0.9998". In docs/demos/2026-11-16-ocr-check/README.md that figure compares the prototype with scanscribe, not Paddle with ground truth, so it is no evidence of Paddle's accuracy on real pages.
- **Phase 01 task 2.4:** "reproduces the 2026-11-16 GPU timing within 20%". The 2026-11-16 figures are whole-run wall times (5.7 s for 14 pages, 14.4 s for 9 pages), while `measure.py` reports cold load and warm pages/s separately, so it is unclear what is compared.
- **Decisions › D5:** "Linux wheels run on CUDA" is correct, but README.md:10 says the GPU build supports Windows. PyPI's Windows `torch` is CPU-only, so Docling on Windows would silently run on the CPU. The plan should say this.
- **Phase 02 task 3.1 vs ADR-0001 Consequences** ("Engine-specific concerns stay inside the adapter: ... keeping stdout clean"): the Docling adapter task doesn't mention sending stdout to stderr the way paddle_engine.py:47 and :53 do. stdout must stay empty (cli.py:108) and must stay usable for `scanscribe-mcp`.
- **Phase 02 task 3.2 / R3 scenario 2:** adding `--engine docling` to `ENGINE_MISSING_MESSAGE` also changes what library callers of `load_engine` see (engine.py:47-50, :74). There, and in a base install with no extra, a CLI flag is the wrong hint. Consider adding the flag only in the CLI.

### Relevant files
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/02-engine.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/04-evaluation.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/engine.py
- /home/geo/develop/projects/scanscribe/tests/test_entry_point.py
- /home/geo/develop/projects/scanscribe/.github/workflows/ci.yml
- /home/geo/develop/projects/scanscribe/docs/adrs/0002-public-library-api.md
- /home/geo/develop/projects/scanscribe/AGENTS.md
- /home/geo/develop/projects/scanscribe/docs/demos/2026-11-16-ocr-check/README.md
