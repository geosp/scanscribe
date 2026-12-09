File read: /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md (the whole file, and nothing else).

## From the Summary
scanscribe currently uses one OCR engine, PaddleOCR, which only returns flat lines of text. The change adds Granite Docling as a second engine you opt into with `--engine docling`. It installs through its own extra and can produce Markdown, JSON or HTML that keeps each page's structure and reading order. Paddle stays the default, the new library API is marked experimental, and the work runs in four phases, ending with a benchmark that decides whether Docling stays experimental. The main risk is that the model loops or makes up text on hard pages. A token cap, a truncation flag and benchmark scores are meant to contain that.

## From the whole plan
The plan adds a local, offline-capable vision-language model (Granite Docling V2 500M). It sits behind a new `DocumentEngine` protocol and a Docling-only pipeline (`extract`, then `export_document`) that returns typed blocks with kind, order, level, table cells and boxes. The reason is that downstream study tools currently rebuild headings, footnotes and two-column order by hand, and Paddle's `--columns` equal-width split breaks on uneven layouts. Docling lives in its own module, imported lazily, and its install extra conflicts with Paddle's extras. Phase 01 first proves it fits the owner's 12 GB GPU. Phase 04 then scores accuracy, hallucination, looping and structure against fixed thresholds before the API leaves experimental status.

## How the existing system works, per this plan
`open_source` opens a PDF or image folder as a `PageSource`. It checks every page first and raises `InputError` (exit 1) before any engine loads. `load_engine` builds a Paddle `OcrEngine`, whose `recognize` reads one strip of a page. `ocr_source` runs it over the source, `format_pages` joins the lines into `--- Page N ---` text, and `transcribe` does both. `on_page(number, total)` handles progress and cancellation between pages. Paddle installs through a `gpu` or `cpu` extra that a uv `conflicts` rule keeps apart. ADR-0001 requires the CLI to reach OCR only through `OcrEngine`, imported lazily. ADR-0002 puts `__all__` under semver. `scanscribe-mcp` pins a tag and copies the uv settings (ADR-0003).

## Summary vs plan
- Major, Summary / R-range: "04 scores Docling (R14 to R20)". That range includes R18 (the CLI prints truncated pages), which ships in phase 02 and is not a score. R17 (VRAM and speed) is also checked in phase 01 as a gate (Risks), not only in phase 04.
- Major, Summary: "If it fails, it ships as experimental" leaves out two things. Risks says the plan also goes back to `update` before close. It also leaves out the earlier gate: if phase 01 fails R17, the plan goes back to `update` and may stop before phase 02.
- Major, Summary: never mentions local or offline inference (R12, R21), which is a real user-facing promise.
- Nit, Summary: "`--lang` [is] rejected". Only an explicit `--lang` is rejected; the default is fine (R4, D10).
- Nit, Summary: lists `--format markdown|json|html` but never says a text format exists or what `--format` defaults to.
- Nit, Summary: does not say that Paddle and Docling can't be installed together, so switching engines means a re-sync (D5, R3 second case).

## Sections I couldn't paraphrase (Blockers)
None. Every section could be paraphrased.

## Undefined project-specific terms
- Major, R14/R15/R19 and Terms "CER / WER": the alignment and the inserted-word rate are defined only in `score.py` and notes.md#benchmark-kit, so the pass/fail thresholds depend on an outside definition.
- Major, R20: "the repeat check". No tool or owner is named, and Non-goals rules out a run-time repeat check.
- Nit, D6: "A job holds only its finished `PageResult`s". "Job" is never defined (only hinted at by ADR-0002, "one job per process").
- Nit, D10: `test_defaults` is never introduced.
- Nit, R13: "atomic output write" is not defined in Terms.
- Nit, R17: "warm rate" and "cached cold load" are not defined (how they are measured, and how many pages).
- Nit, D2: the shape of `rows` (table cells) and the units and origin of `BBox` are unspecified.
- Nit, D7 and others: "decision log" is used without saying it is `docs/decision-log.md` until Impact.
- Nit, Terms: "the owner" is used throughout and never identified.

## Places where parts don't connect
- Major, Terms "Docling engine" vs R18: Terms says the loaders "pass the chosen device name to an optional `on_device` callback, else print it". R18 says "The library never prints." The plan also never says whether existing `load_engine` gains `on_device`, which touches R1.
- Major, R14 vs D5: R14 needs Paddle and Docling runs on the same sets, but one environment can hold only one of them. The plan never describes how the benchmark switches environments.
- Major, R16: structure scores (reading order, heading level, table cells, footnote placement, equations) have no stated mechanism. Terms describes `score.py` only as a CER/WER scorer.
- Major, Phases table vs Risks: R17 is listed under phase 04, but Risks treats it as a phase-01 gate before phase 02. It is unclear which measurement counts.
- Major, Non-goals vs Rollout & rollback: "No changes inside `scanscribe-mcp`", yet rollback says `scanscribe-mcp` copies the `conflicts` rule and "restores its copy". This implies it adopts the three-extra rule at some point, and the plan never says when or by whom.
- Major, D1 vs Open questions: the code departs from ADR-0001 from phase 02, but ADR-0004 is only drafted in phase 04. For two phases the code contradicts an accepted ADR, and the plan doesn't say that this is acceptable.
- Nit, D4: the threshold that would reopen the converter decision exists only in notes.md#d4.
- Nit, D1: "Rejected alternatives: notes.md#d1". The alternatives exist only in the external file.
- Nit, R9: the title says "only when loading", but the body and the test check only "imported only by their adapter". How "imported for real" is detected when fakes are used is not explained.
- Nit, R12: "page images go only to the local model" has no test. The Given/When/Then only checks offline success.
- Nit, R8 vs D4: per-page Markdown and HTML come from `docling-core`. Nothing makes sure that renderer adds no headings or structure the blocks don't hold.
- Nit, D3: `transcribe` has no Docling counterpart, and the plan doesn't say whether that is intentional.
- Nit, D3: the text format reuses `format_pages`, so truncated pages are only marked on stderr (R18), not in the output. That is probably intended but never stated.
- Nit, Terms: CER is defined but no requirement uses it.

## Readability
- Nit, Requirements: IDs are out of order (R18 sits between R11 and R12, R21 after R12, R19 after R14, R20 after R15), which makes the list hard to scan.
- Nit, Terms "Docling engine": had to reread "Both loaders pass the chosen device name to an optional `on_device` callback, else print it".
- Nit, D1: had to reread "text output always goes through `extract` and `export_document`, so the truncation flag survives and no page is cut into columns". The link between the cause and the effect is implicit.
- Nit, D6: the "Rejected: batching (...)" sentence runs past 40 words and nests a condition inside parentheses.
- Nit, D10: the sentinel `str` subclass mechanism needed a reread. "R4 detects" means "the R4 check detects".
- Nit, repetition: "page images go only to the local model" appears in both R12 and D7.
- Nit, repetition: the loop/invent risk appears in both the Summary and Risks.
- Nit, repetition: the experimental status appears in the Summary, D9 and Risks.
- Nit, repetition: D2 restates R7's "page number on each block".
- Nit, more than one rule: R4 (rejects `--columns` and rejects explicit `--lang`).
- Nit, more than one rule: R9 (imported only by its adapter, and only when loading).
- Nit, more than one rule: R12 (local only, and offline once cached).
- Nit, more than one rule: R13 (seven contracts).
- Nit, more than one rule: R16 (five thresholds).
- Nit, more than one rule: R17 (VRAM, warm rate, cold load and CPU time).
- Nit, more than one rule: R18 (the CLI prints, and the library never prints).
