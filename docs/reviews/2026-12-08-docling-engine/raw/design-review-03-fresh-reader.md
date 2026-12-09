Report on /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md

The file loaded in a single read. I wrote Pass 1 from the Summary section only (lines 13-33).

## From the Summary

The change adds Granite Docling V2 500M as a second OCR engine you can choose with `--engine docling`. PaddleOCR stays the default and keeps working exactly as before. Docling returns page structure, so it can also produce Markdown, JSON and HTML, while Paddle only returns flat text. Docling needs an NVIDIA GPU, can't be installed in the same environment as Paddle, and runs offline once the model is downloaded. Its new library API is marked experimental. The main risk is that the model loops or makes up text on hard pages. A token cap per page, a "truncated" flag and benchmark scores are meant to limit that.

## From the whole plan

The plan adds a separate pipeline next to Paddle's: `load_document_engine`, then `extract_source`/`extract`, then `export_document`. It has its own result types (`DocumentResult`/`PageResult`/`Block`) and a `docling` install extra that can't be combined with Paddle's `cpu`/`gpu` extras. The adapter runs the pinned model through Transformers. It decodes the model's DocLang output with `docling-core`, generates pages in batches of 4 grouped by "route", and caps each page at 8,192 new tokens. The reason is that downstream study tools currently rebuild headings, footnotes and column order by hand, and Paddle's fixed `--columns` split fails on uneven layouts. The work comes in four phases: a prototype and benchmark, the engine with text output, the structured formats, and evaluation and release as 0.3.0. Departures from ADR-0001 and ADR-0002 are recorded in a new ADR-0004.

## How the existing system works, per this plan

`open_source` opens a PDF or a folder of images as a `PageSource`. It checks every page before any engine loads and raises `InputError` (exit 1) for a bad one. `load_engine` builds a Paddle `OcrEngine` and prints `Using device:` to stderr. The engine's `recognize` method reads one strip of a page, and `--columns` cuts pages into equal-width strips. `ocr_source` collects lines per page, `format_pages` joins them into text with `--- Page N ---` markers, and `transcribe` does both in one call. `on_page` handles progress and cancellation, and cancellation is allowed between pages (ADR-0002). The CLI writes its output atomically. Paddle comes as one of two conflicting extras (`gpu`, `cpu`). Engine packages are imported only when OCR starts (ADR-0001), and everything in `__all__` is covered by semver (ADR-0002).

## Summary vs plan

- Major · Summary / Risks: The Summary says a phase 01 miss sends the plan back to `update`. The decision log shows phase 01 already missed R17's warm rate one page at a time, and that was fixed by adopting batching (D6) rather than by going back to `update`. Neither the Summary nor the Risks section reflects this.
- Major · Summary: Batching (D6) is left out, along with its consequence that cancellation now happens per batch, not per page. That changes a public contract (ADR-0002), which is a main design point.
- Major · Summary: It doesn't mention that the plan supersedes ADR-0001 and amends ADR-0002 through a new ADR-0004 (D11).
- Nit · Summary: User-facing behavior is left out: `--device cpu` is a usage error (R22), truncated pages are reported on stderr (R18), the output suffix follows the format (R6), and every format keeps page markers (R7).
- Nit · Summary: The local chapter checks moved to phase 04 (decision log). The Summary still says phase 01 checks VRAM and speed without saying on which set.

## Sections I couldn't paraphrase (Blockers)

No findings. I could paraphrase every section, though D6 is ambiguous (see below).

## Terms used but never explained

- Major · D4, D6: "density router", "coarse or fine route". D6 groups batches by route, but the plan never says what the router is or what a route means for output or order.
- Nit · R1: `PUBLIC_API` and `NO_PADDLE_SCRIPT`. The plan doesn't say what `NO_PADDLE_SCRIPT` pins.
- Nit · R1: "that extra's baseline". It doesn't say where the baselines live or when they were captured.
- Nit · R9: "the test session's end-of-session check". The mechanism is never described.
- Nit · R3: `EngineMissingError` is not introduced.
- Nit · D4: `DocLangDocDeserializer`, `DoclingDocument` and `docling-core` are used without explanation.
- Nit · Risks: the `licenses` CI job, "issue #1" (the allowlist), and "phase 02 task 1.1". Task IDs aren't defined in this file.
- Nit · D2: The `Block` field `rows` and the `BBox` fields are not described. Terms calls these "table cells" and "box".
- Nit · D8: the existing `--device` option and its `gpu:N` syntax are assumed knowledge.

## Places where the parts don't connect

- Major · R13 vs D6/D11: R13 says cancellation must behave as it does with Paddle. D6 and D11 say Docling cancels per batch, not per page. The requirement contradicts the decision.
- Major · D6: `on_page` is called "as the page joins a batch", meaning before the page is read. The plan doesn't say whether raising on page 2 still generates the batch that holds pages 1-4. It also doesn't say whether "grouped by route" can reorder pages or mix non-adjacent ones. R13 requires page order, so these points need to be stated.
- Major · Risks (second bullet): A VRAM or speed failure "on the local chapter in phase 04" can't send the plan back "before phase 02". The listed option "allow batching (D6)" is stale, because D6 already adopts batching.
- Major · Front matter / Phases table: `design_review: changes-requested` sits next to `approved: 2026-12-08`. The phase 01 status is "draft 0/9", yet the decision log records tasks 1.1 and 3.1 as done. The reader can't tell whether the plan is approved or how far along it is.
- Major · D7 / Assumptions: The pinned revision and the `trust_remote_code` result are "recorded in phase 01", which the decision log says has run, but neither value appears in the plan. The Python 3.11/3.12 assumption is still marked "Phase 01 confirms it" with no result.
- Major · R7 / D3: The plan requires page markers in Markdown, HTML and JSON but never says what they look like, or how per-page `markdown` and `html` from `PageResult` are joined.
- Major · R14: The plan compares Docling's WER to "Paddle's" without saying which Paddle (the `gpu` or `cpu` extra). R1 implies there are two baselines.
- Major · R8: It requires that `docling-core`'s rendered Markdown and HTML invent no structure, but no mechanism makes sure of this.
- Nit · D4: The threshold that would reopen the converter decision exists only in notes.md#d4. D1 and D2 also send their rejected alternatives and details to notes.md.
- Nit · D3: How block texts become text "lines" for `format_pages` is not stated. For example, are page headers and footers included?
- Nit · D11: It attributes "a third install extra" to D1, but the extra is D5. It says ADR-0004 "supersedes" ADR-0001 even though Paddle still depends on it, which reads more like "amends".
- Nit · R16 / decision log: The model gives every heading level 1, so the level that R8 keeps adds no information. The plan doesn't say whether the field is still populated.
- Nit · R17: The plan doesn't define "warm rate counts pages after the first" when pages run in batches of 4.

## Readability

- Nit · Risks, second bullet: I had to reread it because the two sets and two phases lead to one "before phase 02" outcome.
- Nit · D6: "The cap bounds tokens, not time: a capped page took 88.7 s ... and the README states it." This sentence holds three facts, and "it" is ambiguous.
- Nit · D6: The paragraph is dense and mixes the decision, measurements, progress semantics, cancellation semantics and rejections.
- Nit · Rollout, "After the tag": the `scanscribe-mcp` sentence is about 40 words.
- Nit · D11, first paragraph: three departures packed into back-to-back sentences, hard to scan.
- Nit · D8 duplicates the Terms entry on "Using device:" reporting.
- Nit · R22 / D8 / Non-goals / Summary: the fact that Docling is GPU-only is stated four times.
- Nit · Terms "Docling engine": it carries device-reporting behavior that belongs in D8.
- Nit · Terms "Self-made set": one bullet defines three terms.
- Nit · R13: one requirement holds seven rules (inputs, order, progress, cancellation, errors, check-first, atomic write).
- Nit · R18: three rules (CLI prints, library never prints, text format marks only on stderr).
- Nit · R3, R4, R11, R22, R1: each holds two rules.
- Nit · Requirements: IDs are out of order (R18 after R11, R21 after R12, R19 after R14, R20 before R16), which makes them harder to look up.
- Nit · Summary, first bullet list: the dense inline ID references (R2, R4, R22, D5...) slow the first read.
