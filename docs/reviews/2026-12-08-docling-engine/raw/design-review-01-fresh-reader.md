Review of /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md (read in full; no other files opened).

## From the Summary
scanscribe can only use PaddleOCR today, and that engine returns flat lines of text. The plan adds an optional second engine, Granite Docling V2 500M. It returns each page's structure (headings, lists, tables, equations, footnotes) in reading order. You turn it on with `--engine docling` and install it through a new `docling` extra. It adds structured output formats and a new typed library API, and Paddle stays the default. A prototype comes first and a benchmark comes last; Docling is called "supported" only if it meets set thresholds. The main risk is that the model loops or invents text on hard pages, which a per-page token cap and an invented-text score are meant to control.

## From the whole plan
Downstream study tools rebuild document structure by hand from scanscribe's flat text, and the fixed equal-width `--columns` split breaks on uneven layouts. So the plan adds Docling as an opt-in engine with its own `DocumentEngine` protocol and loader. It also adds typed results of its own (`DocumentResult`/`PageResult`/`Block`/`BBox`), `extract` and `export_document` functions, and `--engine`/`--format` CLI options. Only one isolated adapter module imports the Docling stack. The model is pinned to one revision, runs locally one page at a time with an 8,192-token cap, and lives in its own extra that conflicts with Paddle's `cpu`/`gpu` extras. Four phases (prototype, engine with text output, structured exports with docs, evaluation) lead to `v0.3.0`. Docling is documented as experimental instead of supported if it misses the accuracy, structure and performance thresholds.

## How the existing system works, per this plan
Paddle (`OcrEngine`, built by `load_engine`) reads strips of each page and returns text lines. The pipeline runs `open_source -> load_engine -> ocr_source -> format_pages` and produces page-marked text. `--columns` splits a page into equal-width strips, and `--lang` defaults to `en`. The pipeline has check-first input validation, progress and cancellation between pages, atomic output writes and a `--device` option using `gpu:N` names. Per ADR-0001, an engine sits behind an interface and is imported only when OCR starts. Per ADR-0002, the public API is `scanscribe.__all__` under semver, and there are `gpu` and `cpu` extras for Paddle.

## Summary vs plan
- Major (Summary vs Risks/Rollout): the Summary says Docling is "documented as supported only if it meets the thresholds" but not what happens if it fails. Risks says it still ships, documented as experimental, and the plan "returns to `update`". Rollout tags `v0.3.0` after phase 04 either way. A reader could conclude that a failing Docling doesn't ship.
- Major (Summary vs R4): the Summary leaves out that `--columns >1` and an explicit `--lang` are rejected with `--engine docling`. That is a user-visible restriction.
- Major (Summary diagram vs D1): the diagram sends Docling text through `export: text`, but D1 says Docling implements `recognize` so that `transcribe` and the text format "work unchanged". The Summary and D1 imply different text paths.
- Nit (Summary bullet 3): cites R6 and R7 for "from Docling only", but the rule that structured formats need Docling is R5.
- Nit (Summary bullet 4): the new API list omits `export_document` and the `DocumentEngine` protocol.
- Nit (Summary): phases 02 and 03 aren't mentioned; only 01 and 04 are.

## Sections I couldn't paraphrase (Blockers)
None. Every section could be paraphrased. D2 and D4 lean on notes.md; see the connection findings below.

## Unexplained project-specific terms
- Major (D3, R13): "check-first" / "check-first validation" is load-bearing and never defined.
- Major (R2, R11): "the fake Docling engine" / "a fake model" are used in tests but never introduced: where they live and what they simulate.
- Major (Risks): "the plan returns to `update`" refers to a plan-workflow state that is never explained.
- Major (D1): `recognize` and `transcribe` are never explained, yet D1's argument depends on them.
- Nit (R13): `InputError` is not defined.
- Nit (D1): `on_device` in `load_document_engine(device, *, on_device)` is unexplained; `on_page` is only partly explained in D3.
- Nit (D4): `PageSource` is not defined.
- Nit (Summary diagram): `open_source`, `ocr_source` and `format_pages` are named but not described.
- Nit (R17): "the local English chapter" is not identified, and it isn't clear whether it is the same "9-page chapter".
- Nit (Terms, R14): `score.py` has no location; it is only implied by the OCR-check link.
- Nit (Why): `study-book-chapter` is not described.
- Nit (Non-goals): `mx-knowledge` is not described.
- Nit (D5): the `gpu`/`cpu` extras are never described as Paddle builds, except as "engine build".
- Nit (D8): the `Using device:` line format is not shown.
- Nit (front matter): `design_review` and `adr_review` are not explained.
- Nit (Assumptions): "the Python 3.11 floor from #12" is unexplained. The branch's recent commits show "Drop Python 3.10 ... (#13)" already merged, so this assumption may be stale or use the wrong number.

## Places where the parts don't connect
- Major (D1 vs D3/R2/diagram): it is unclear whether `--engine docling --format text` goes through `transcribe`/`format_pages` (via `recognize`) or through `extract` + `export_document`. R2's "read once, whole" and R7's page markers depend on which path it is.
- Major (D2 vs D3/R7): `PageResult` carries per-page `markdown` and `html` from docling-core, and `export_document` also renders markdown and html. The plan never says whether `export_document` joins those per-page strings and adds page markers, or renders from the `Block`s. R8 ("never invented") depends on which one, and the details are deferred to notes.md#d2 and notes.md#d4.
- Major (D5 vs R2/R3): in a `docling`-only environment the default engine (`paddle`) is not installed. So every bare `scanscribe` run there fails under R3 unless the user passes `--engine docling`. This consequence of D5 plus "Paddle stays the default" is never addressed.
- Major (R14): "below 3% overall" is ambiguous: per set, or pooled across both sets? Paddle's own baseline WER on these sets isn't given, so "close to Paddle's" can't be checked from the plan.
- Major (R12): "never sends page data off the machine" has no mechanism or test. The only scenario checks that offline runs succeed. How the model first gets into the cache, and what happens on a cache miss while offline, is not covered by R3 or R12.
- Major (R13): seven contracts are named and one scenario tests only check-first. The others (progress, cancellation, atomic write, page order) have no acceptance check.
- Nit (R7/D2): R7 needs every JSON block to carry its page number, but `Block` has no page field. It presumably comes from `PageResult.number` at export time, which is not stated.
- Nit (R15): the plan doesn't say which set (self-made, local, or both) the inserted-word rate covers.
- Nit (R17): the CPU criterion "completes" has no time bound.
- Nit (D4, D6): phase 01 "compares" `DocumentConverter` and "measures" batching, but the plan never says what result would change a decision. These are mechanisms without a stated goal.
- Nit (D2): `Block.level` and `Block.rows` aren't in the Terms definition of Block (kind, text, box), and `order` is only implied.
- Nit (Phases): no phase docs are linked and requirements aren't mapped to phases. Only titles and task counts are given.

## Readability
- Major (R13): one requirement holds about seven rules with one test; split it, or add scenarios.
- Nit (D1, last sentence "Rejected: widening ..."): over 40 words, with three parenthetical justifications.
- Nit (D4, "Rejected: Docling's `DocumentConverter` ..."): over 40 words, with nested parentheses and semicolons.
- Nit (Summary, "Main risk: the model runs off on hard pages: it repeats ..."): two colons and the idiom "runs off"; I had to reread it.
- Nit (D5, "Each environment holds exactly one engine build"): I had to reread it to see that this means Paddle-gpu, Paddle-cpu or Docling.
- Nit (R11): three rules (stop at the cap, mark `truncated`, report on stderr); the scenario doesn't check stderr.
- Nit (R14): two rules (gap ≤ 1 pp, WER < 3%).
- Nit (R15): two rules (inserted words, repeated lines).
- Nit (R17): four limits in one requirement.
- Nit (R9): two rules (Paddle path, Docling path); the scenario checks only "imported for real" over the whole session.
- Nit (R3, R4): each holds two rules (exit and message, or `--columns` and `--lang`).
- Nit (R5): the rule says the error names `--engine docling`, but the scenario checks only exit 2.
- Nit (Non-goals and D4): "no custom DocTags parser" is stated twice.
- Nit (R1 and Rollout): "nothing changes for Paddle users" is stated twice.
