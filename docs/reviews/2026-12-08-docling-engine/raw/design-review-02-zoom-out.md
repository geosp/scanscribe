Design review of docs/plans/2026-12-08-docling-engine (plan.md, phases 01 to 04, notes.md, ADRs 0001 to 0003), checked against src/scanscribe/*.py, tests/ and pyproject.toml.

## Findings

### 1. Major: the CLI's Docling path cannot keep check-first, because `extract` takes an engine that is already loaded
Where: plan.md Decisions › D3; phases/02-engine.md tasks 3.3 and 4.1; Requirements › R13 (first scenario).

What is wrong: D3 defines `extract(path, engine, *, dpi, on_page)`. It opens the source itself, so the caller has to build the engine before any page is checked. Task 4.1 says "The Docling path calls `extract`, then `export_document(result, "text")`". Task 3.2 puts the R21 uncached-model error in `load_document_engine`, so the loader loads the model eagerly. Together these mean the model loads before the pages are validated. That breaks R13: "Given a bad page in a folder, when `--engine docling` runs, then it fails with `InputError` before the model loads."

Evidence: today's CLI keeps check-first only because it does not use `transcribe`. It opens the source first, then calls the factory, then calls the source-level `ocr_source` (src/scanscribe/cli.py:117-122: `with open_source(...) as source: engine = engine_factory(...); pages = ocr_source(source, ...)`). `transcribe` takes a pre-built engine in the same way `extract` would (src/scanscribe/api.py:41-56).

D3's title says `extract` mirrors `ocr_source`, but its signature mirrors `transcribe`. Nothing in the plan plays the role of `ocr_source`, that is, a function that takes an opened source. Task 3.3's check, "a bad page failing before the engine loads", cannot be tested at the `extract` level at all.

Fix: add a source-level function, for example `extract_source(source, engine, on_page)` (internal or public). The CLI would call it inside `with open_source(...)` after the factory, and `extract` would wrap it. Task 4.2's CLI-versus-library test then compares through the same shared function.

### 2. Major: there is no defined behavior when `docling-core` cannot decode a truncated or malformed DocTags string
Where: plan.md Requirements › R11 and R18, Decisions › D4 and D6, Risks (first bullet); phases/02-engine.md tasks 3.1 and 5.1.

What is wrong: a page that hits the 8,192-token cap ends in the middle of the DocTags markup by definition. R11 promises "the page is `truncated` and the run continues with the next page". However, D4 hands the raw output to `docling-core` to decode. Neither the plan nor phase 01 checks whether `docling-core` accepts unterminated or looping DocTags, or raises on them. Task 3.1 tests decoding only with a fake `docling_core`, which passes whatever the real package does.

If the real decoder raises, the exception reaches `convert`'s catch-all. The run then exits 1, and the whole job is lost, after possibly hours of CPU time.

The plan needs three things:
- A phase 01 check that decodes a cap-hit output with the real `docling-core`.
- A stated fallback for a page that cannot be decoded, such as an empty or raw-text page still flagged `truncated`.
- A test of that fallback.

### 3. Major: the phase 01 resource gate measures different pages from the ones R17 is defined on
Where: phases/01-prototype.md task 3.1 ("Run the model … on the self-made set … Record the R17 measures") and the stop rule in task 3.3; plan.md Risks (second bullet); Requirements › R17 ("On the local chapter").

What is wrong: the only mitigation for "VRAM or speed limits fail" is to stop at phase 01. That gate runs on clean generated pages, while R17 is judged in phase 04 on the real local chapter. notes.md#upstream-facts-to-verify says the model has "a learned router that spends more vision tokens only on dense pages". Real book pages and phone screenshots can therefore use more VRAM and run slower than the self-made set. Phase 01 could pass and phase 04 fail only after phases 02 and 03 are built.

Speed and memory need no ground truth, and `measure.py` prints only counts. So phase 01 could also run the prototype on the local chapter.

### 4. Major: changing Paddle's missing-engine message changes public library behavior and points library callers to a CLI flag
Where: phases/02-engine.md task 3.2 ("Extend Paddle's missing-engine message to name `--engine docling` (R3)"); Requirements › R1 ("every existing public call, must behave exactly as before") and R3 (second scenario).

What is wrong: the message is raised by the public `load_engine` (src/scanscribe/engine.py:47-50 and 72-74), which is in `__all__` (src/scanscribe/__init__.py). Library callers such as `scanscribe-mcp` would surface a hint to use `--engine docling`, a flag that does not exist for them. This contradicts R1 as written.

Fix: add the `--engine docling` hint in the CLI, where it catches `EngineMissingError` on the Paddle path, and leave `ENGINE_MISSING_MESSAGE` unchanged.

## Nits

- phases/04-evaluation.md task 2.3: it compares `--extra cpu` runs to the phase 01 baseline, but phase 01 task 2.5 stores a GPU-only baseline. A CPU-versus-GPU difference would be misread as an R1 regression. Store a CPU baseline in phase 01 too.
- notes.md#benchmark-kit: the "Paddle baseline: today's `--format text` output" cannot be produced, because `--format` does not exist on today's `main` (src/scanscribe/cli.py:28-63). It should say the default output.
- plan.md Rollout & rollback: it does not say that removing the extra or reverting leaves the model weights in the user's Hugging Face cache, or how to delete them. The model is likely several hundred MB, so this is a one-line addition.
- plan.md Decisions › D7 and phases/01-prototype.md task 1.1: they do not record whether loading the model needs `trust_remote_code`. If it does, the pinned revision is also a code-execution boundary, and both D7 and the Risks should say so.
- src/scanscribe/engine.py:43: the `EngineMissingError` docstring says "PaddleOCR or PaddlePaddle isn't installed". Task 3.2 presumably reuses this class for a missing `docling` extra, but no task updates the docstring.
- plan.md Summary and Decisions › D2: the HTML format and the `PageResult.html` field have no stated consumer. Phase 03 task 2.4 names markdown as the format for `study-book-chapter`, and the MCP and mx-knowledge callers use the library. If issue #19 does not ask for HTML, dropping it makes the public surface smaller, which matters with the API experimental under D9.

## Other areas

- Root cause: the plan does address the cause given under Why, since `--columns` is a fixed equal-width split and Paddle returns no structure.
- Placement: it matches the codebase. `DocumentEngine` goes in engine.py, `extract` in api.py, `export_document` in output.py, and the new adapter module is imported only inside the loader.
- Overlapping runs and retries: these look safe. Output goes through `write_atomic` (src/scanscribe/output.py:43-74), and nothing else writes state.

## Files

- /home/geo/develop/projects/scanscribe/src/scanscribe/cli.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/api.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/engine.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/__init__.py
- /home/geo/develop/projects/scanscribe/src/scanscribe/output.py
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/01-prototype.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/02-engine.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/phases/04-evaluation.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
