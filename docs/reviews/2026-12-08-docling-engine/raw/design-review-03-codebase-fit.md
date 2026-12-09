Review of /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine (plan.md, phases 01 to 04, notes.md), checked against the code at branch docs/19-docling-engine-plan.

I found 1 Blocker, 3 Majors and 4 Nits. The main problem is that the per-page `DocumentEngine` protocol can't do the 4-page batching that R17's speed limit depends on.

Most code claims hold up:
- `load_engine`, `EngineMissingError`, `ENGINE_MISSING_MESSAGE`, `_print_device`, `run`, `convert`, `format_pages`, `write_atomic`, `default_output_path`, `open_source`, `ocr_source` and `transcribe` all exist as described.
- So do the session-end check in `tests/conftest.py`, and `PUBLIC_API` and `NO_PADDLE_SCRIPT` in `tests/test_entry_point.py`.
- The phase 01 demo files and the numbers the plan quotes (0.36, 0.56 and 0.78 pages/s, 4.29 GiB, 88.7 s, the R21 `OSError`) are all in docs/demos/2026-12-08-docling-check/README.md.
- `CHANGELOG.md` and `docs/integration.md` don't exist yet, and the plan says it creates them.
- D10 works. I checked argparse on this machine: with a `str`-subclass default and no `type=`, the parser hands back the same object only when `--lang` is absent. `--lang en`, `--lang=es` and no flag gave `True False False`. `test_defaults` (tests/test_cli.py:36) still passes because the sentinel compares equal to "en".

## Blocker

**B1. The `DocumentEngine` protocol (D1) can't carry the batching in D6, which R17's warm rate depends on.**
- Where: plan.md, Decisions D1, D3 and D6; Terms ("Docling engine"); phase 02 tasks 2.1, 3.1 and 3.3.
- The protocol and the page loop:
  - D1 gives the protocol one method: "`read_page(image, page_number) -> PageResult`". The Terms section repeats it: "Its `read_page` method reads one whole page and returns a `PageResult`".
  - D3 puts the page loop in `api.py`: "`extract_source(source, engine, *, on_page) -> DocumentResult` reads an open page source page by page, calling `on_page` for each."
- What D6 needs: the engine "generates them in batches of up to 4, grouped by the density router's route… A cancel raised from `on_page` stops before the next batch is generated". Phase 02 task 3.1 asks the adapter for "batches of 4 grouped by route".
- The conflict: a synchronous per-page `read_page` that returns a finished `PageResult` can't hold pages back to batch them. And `extract_source`, which owns the loop and calls `on_page`, has no batch concept.
- The prototype shows where batching actually lives: the caller's loop collects a group and calls `engine.generate([...])` on it (docs/demos/2026-12-08-docling-check/prototype.py:200-215).
- Phase 01 measured that without batching R17 fails: "R17's warm rate (≥ 0.5 pages/s) fails at batch 1 (0.36)" (demo README:106). As written, then, either D6 can't be built or R17 can't be met.
- What the plan needs to decide:
  - the protocol's real shape, for example `read_pages(images_with_numbers) -> list[PageResult]` plus a batch size, or an iterator-based engine;
  - which side, `extract_source` or the engine, groups pages and calls `on_page`;
  - how R2's scenario ("each page is read once, whole") and R10 are stated against that method.
- This is the public protocol that D9 and ADR-0004 will freeze, so it has to be settled before phase 02.

## Major

**M1. R17's warm rate has three definitions, and phase 04 measures it with the one the demo README calls unusable under batching.**
- Where: plan.md R17; notes.md#benchmark-kit (`measure.py`); phase 04 task 1.2.
- The three definitions:
  - R17: "The warm rate counts pages after the first, with the model loaded".
  - `measure.py`: "pages 2 to N divided by the time from page 2's line to the end of the run" (measure.py:9, :102).
  - Phase 01's adopted 0.78 figure: "12 pages over (wall − cold load)". The same README line says "with batches the progress lines arrive in groups, so `measure.py`'s per-line warm rate isn't comparable" (demo README:104).
- Phase 04 task 1.2 still says to run "with `score.py` and `measure.py`" and to check R17 against its threshold, without saying which definition counts.
- Fix: choose one definition, make `measure.py` and R17 say the same thing, and restate the phase 01 figure under it.

**M2. A page whose output fails to decode without hitting the cap has no defined behavior.**
- Where: plan.md R11 and D4; phase 02 task 3.1.
- R11 and task 3.1 cover only the capped case: "A page whose cut-off output won't decode gets no blocks and stays `truncated`".
- notes.md says the decoder is strict XML with "no lenient mode". So a model that writes malformed DocLang and stops on its own (not truncated) will hit the same `ValueError`.
- Under the plan as written, that error either:
  - aborts the whole job with exit 1 at any page of a book, or
  - if the implementer copies the prototype (`decode` returns None, then `blocks or []` with `truncated` false; prototype.py:169-174, 216-222), gives a silent empty page that neither R18 nor R20 would ever flag.
- Fix: state the rule and test it. For example, flag the page and report it on stderr like a truncated one, or fail with `InputError`.

**M3. R8 promises that docling-core's Markdown and HTML invent no structure, but no planned test exercises docling-core's rendering.**
- Where: plan.md R8 ("This includes the Markdown and HTML that `docling-core` renders"); phase 03 task 1.1; phase 02 tasks 3.1 and 5.1.
- Phase 03 task 1.1 tests R8 with "golden tests on fake results, including a paragraphs-only page". In those fakes, `PageResult.markdown` and `html` are scripted strings (D2), so the test only checks that the exporter passes them through.
- The adapter tests use fake `docling_core` modules (task 3.1), and the real-model tests in 5.1 cover text, truncation and offline only.
- So nothing checks the R8 scenario against the real renderer.
- Fix: add an R8 check to the `model`-marked tests (or a real `docling-core` test, since it is a small pydantic package), or narrow R8's wording.

## Nits

- plan.md, Open questions ("None"), against D1, D6 and D9: the departures from ADR-0001 and ADR-0002, both accepted and not superseded, are disclosed only under D11. Under Open questions there's nothing, even though the code contradicts accepted ADRs from phase 02 until ADR-0004 is accepted in phase 04.
- Phase 02 task 4.4 and plan D8: task 4.4 rewrites only the "exactly one extra" constraint and the project description. AGENTS.md's hard constraint "Use the GPU when one is available and the CPU otherwise" stays as it is, while D8 calls Docling "an exception" to it, so AGENTS.md would contradict the code. The CLI description at src/scanscribe/cli.py:34 ("Uses the GPU when one is available and the CPU otherwise.") has the same problem and is in no task.
- Phase 02 task 4.3: it adds the new modules to `NO_PADDLE_SCRIPT`'s imports. The script's `leaked` list (tests/test_entry_point.py:27) checks only Paddle, so R9's "only when loading" goes untested in a subprocess for `torch`, `transformers`, `docling_core` and `scanscribe.docling_engine`.
- plan.md › Phases table: phase 01 shows "draft" and "0/9", but all 9 tasks in phases/01-prototype.md are ticked and the phase's status is `in-progress`.

No reuse problems: the plan already mirrors `ocr_source`, `transcribe` and `format_pages`, the fake-module pattern (`fake_paddle`) and `_print_device`.
