## Review: docs/plans/2026-12-08-docling-engine (plan.md, phases 01 to 04, notes.md)

The names, files and patterns the plan cites mostly exist and match the code: `OcrEngine`, `load_engine(lang, device, *, on_device)`, `ocr_source`, `transcribe`, `format_pages`, `open_source`, `default_output_path`, `write_atomic`, `FakeEngine`, `fake_paddle`, the session-end leak check, the inner-session test, `NO_PADDLE_SCRIPT`, `PUBLIC_API`, the `[tool.uv] conflicts` rule, and the 2026-11-16 `make_pages.py` and `score.py` with their 100% and 0.9998 figures. Seven problems need fixing before approval. Two of them are about how the CLI gets and drives the Docling engine.

### Major

**M1. Phase 02 › Task 4.1 can't pass its own check: changing the `--lang` default to `None` breaks an existing test (Assumptions; R1).**
- The plan says: "change `--lang` to an internal `None` default ... Verify: ... all existing `tests/test_cli.py` tests pass unchanged (R1)."
- `/home/geo/develop/projects/scanscribe/tests/test_cli.py:36-44` (`test_defaults`) asserts that `build_parser().parse_args(["book.pdf"])` gives `args.lang == "en"`.
- The help text `(default: en)` at `/home/geo/develop/projects/scanscribe/src/scanscribe/cli.py:44` would also need to change.
- Fix: either keep the parsed default as `"en"` and detect an explicit `--lang` another way (a sentinel default, or checking argv), or allow and record this one test change.

**M2. The plan never says how the CLI gets a Docling engine or how tests inject a fake one (D1, D3; Phase 02 › Task 4.1; R2, R4).**
- The CLI takes exactly one injected factory of the Paddle shape:
  - `/home/geo/develop/projects/scanscribe/src/scanscribe/cli.py:158` has `run(argv, engine_factory: EngineFactory)`, and line 193 calls `run(sys.argv[1:], load_engine)`.
  - `/home/geo/develop/projects/scanscribe/src/scanscribe/engine.py:27` defines `EngineFactory = Callable[[str, "str | None"], OcrEngine]`, and that name is public (`__all__`).
- R2 ("Given ... the fake Docling engine") and R4 ("the engine is never built") need a fake Docling factory injected through `run`. Every existing CLI test calls `run(argv, factory)`.
- Nothing decides whether `run`/`convert` gain a second factory parameter, take a mapping, or whether `EngineFactory` changes. Changing `EngineFactory` would be a semver API change under ADR-0002.

**M3. Phase 02 delivers R11's stderr report, but no task builds it, and the text path described loses the truncation flag (R11; D1, D3; Phase 02 › Tasks 3.1, 4.1, 5.1).**
- R11 says: "its number is reported on stderr."
- `/home/geo/develop/projects/scanscribe/src/scanscribe/api.py:1-4` says nothing in the API prints, so `extract` can't print it. The CLI has to.
- D1 has text output go through `recognize` ("so `transcribe` and the text format work with it unchanged"). `ocr_source` (`api.py:21-38`) only returns lines, so `PageResult.truncated` never reaches the CLI on that path.
- D3 says "The CLI uses both" `extract` and `export_document`, but `export_document` only arrives in phase 03.
- Phase 02 should say that the CLI runs Docling through `extract`, and add a task and test for the stderr line.

**M4. The JSON format needs data the result types don't hold (D2, D3; notes.md#d2; R7; Phase 03 › Task 1.1).**
- notes.md says: "The JSON format serializes this model with a top-level `schema_version: 1` and the engine and model revision used."
- D2 defines `DocumentResult(pages)` only, and D3's `export_document(result, format) -> str` takes no other input. So there is nowhere for the engine name and model revision to come from.
- R7's JSON scenario says "every block carries its page number", but `Block(kind, text, order, level, rows, bbox)` has no page field.
- These types become semver-frozen public names in phase 02, so fix the fields before then.

**M5. The plan adds a second protocol, which goes against ADR-0001's decision, and doesn't list it as an open question (D1, R3; Open questions: "None").**
- What ADR-0001 says:
  - Its Decision says: "The CLI talks to OCR only through the `OcrEngine` protocol in `scanscribe.engine` ... and receives an engine factory."
  - Its Consequences say: "Another engine can be added by writing an `OcrEngine` and a factory, without touching the pipeline."
  - Its Consequences also say a missing engine names "the two install commands".
- D1 adds a separate `DocumentEngine` protocol, and the CLI would drive it through `extract`.
- R3 adds a third install command.
- D1 cites ADR-0001 only for the lazy import and for rejecting plugins. Add this under Open questions, or plan a superseding ADR at close.

**M6. CI's type check will fail on the new adapter (Phase 02 › Tasks 1.1, 3.1; CI).**
- CI runs strict mypy on the base install (`/home/geo/develop/projects/scanscribe/.github/workflows/ci.yml`, `types` job; `/home/geo/develop/projects/scanscribe/pyproject.toml:62-66`).
- Paddle passes only because of the override at `/home/geo/develop/projects/scanscribe/pyproject.toml:73-76` (`ignore_missing_imports` for `paddle`, `paddleocr`).
- `docling_engine.py` will import `torch`, `transformers` and `docling_core`, which aren't installed in CI. No task adds the matching override.

**M7. `score.py` has no defined input format for the R16 structure checks (Phase 01 › Task 2.2; R16; notes.md#benchmark-kit).**
- The existing scorer reads only `--- Page N ---` text (`/home/geo/develop/projects/scanscribe/docs/demos/2026-11-16-ocr-check/score.py:18-20`).
- R16 needs heading levels, table cells, footnote placement and equation blocks. Those exist only in structured output, whose format is fixed in phase 03 (JSON `schema_version: 1`).
- Phase 01 builds and checks `score.py` ("hand-made outputs, scored perfect and with known errors") and runs the prototype (3.1, 3.2) before any export format exists. Name the format `score.py` reads (for example the raw DocTags, or a provisional JSON), and say how phase 04 feeds it.

### Nits
- Plan › Assumptions, first bullet: "The Python 3.11 floor from #12 is merged before phase 02 starts". It is already merged (`/home/geo/develop/projects/scanscribe/pyproject.toml:9` `requires-python = ">=3.11,<3.13"`; decision log 2026-11-21), so this line is stale.
- Phase 02 › Task 4.2 against Phase 03 › Task 2.1: the names go into `__all__` and the pinned test in phase 02, but the README's "Use as a library" section is updated only in phase 03. ADR-0002 says to "Update that test and the README's 'Use as a library' section together."
- Phase 02 (adds `--engine` and public names): the decision-log line comes only in Phase 03 › Task 2.3. AGENTS.md and ADR-0002 require one for CLI and `__all__` changes, so phase 02's PR ships without it.
- D1/D3: the plan doesn't say whether `export_document(result, "text")` must equal `format_pages` of the `recognize` path that phase 02 uses. Two text paths could drift apart.
- D1: library callers can run `transcribe(path, docling_engine, columns=2)`. R4 rejects `--columns` above 1 only in the CLI, so the library would quietly feed Docling half-pages.
- Phase 04 › Task 2.2: "a clean `uv sync --locked` followed by `uv run pytest` with the network blocked". The sync itself needs the network unless the cache is warm. Say that the network is blocked only for pytest.

### ADRs
- ADR-0001: M5 above.
- ADR-0002: D2 and D3 respect it (new names go through `__all__`, `v0.3.0` minor bump). See the README Nit.
- ADR-0003: D5 changes the `[tool.uv] conflicts` rule that `scanscribe-mcp` must copy. Phase 03 › Task 2.4 covers this.
