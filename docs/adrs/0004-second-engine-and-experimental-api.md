---
status: accepted
date: 2026-12-08
supersedes: ADR-0001
plan: docs/plans/2026-12-08-docling-engine
---

# ADR-0004: Two engine interfaces, experimental public names and batch-level cancellation

## Context

ADR-0001 keeps the OCR engine behind one interface, `OcrEngine`, and says the CLI talks to OCR only through it. ADR-0002 makes every name in `scanscribe.__all__` public under semver, and the library stops between pages when a progress callback raises.

Issue #19 adds Granite Docling V2 500M, a vision-language model that reads whole pages into structure (headings, tables, footnotes, reading order). It can't fit `OcrEngine`, which turns one strip of a page into text lines. It runs on PyTorch, whose CUDA stack can't share an environment with PaddlePaddle's, and it is only fast enough when pages are generated in batches (0.78 pages/s at 4 pages against 0.36 one at a time, in the plan's phase 01).

Alternatives:
- **Fit Docling into `OcrEngine`:** loses the structure, the truncation flag and whole-page reading order.
- **Keep the Docling names private until the evaluation passes:** the structured exports and the benchmark need them first.
- **Freeze the names at once:** an engine that fails its evaluation would lock its API.
- **Stop between pages with Docling:** one page at a time misses the plan's speed requirement.

## Decision

This ADR supersedes ADR-0001 and amends ADR-0002.

- scanscribe has two engine interfaces in `scanscribe.engine`: `OcrEngine` (Paddle, the default) and `DocumentEngine` (Docling), each with a loader that imports its adapter, and the adapter's packages, only when called. The CLI takes a second, keyword-only factory for the document engine. Tests use fakes for both and never install either stack.
- Exactly one engine build is installed per environment: the `gpu`, `cpu` or `docling` extra, declared as one uv conflict set.
- The Docling names are in `__all__` but outside the semver promise while they are listed in `scanscribe.EXPERIMENTAL`. They may change in a minor version until the README calls Docling supported.
- With a `DocumentEngine`, a progress callback still runs once per page, as the page joins a batch, but an exception from it stops the run before that batch is read: at most one batch, not one page, of extra work.

## Consequences

- The import rule of ADR-0001 holds for both engines, and a session-end test check covers PyTorch, Transformers and docling-core as well as Paddle.
- Library callers that rely on semver must not depend on names in `scanscribe.EXPERIMENTAL`; removing a name from that set is the decision that brings it under semver.
- Cancellation with Docling can wait for the batch in flight; a batch takes as long as its slowest page (105 s for 4 pages forced to the token cap in phase 01).
- A downstream project such as `scanscribe-mcp` that offers Docling adds its own `docling` extra and lists all three extras in its `conflicts` rule; one that stays on Paddle keeps its two-extra rule (ADR-0003).

## Outcome

Docling is supported from `v0.3.0` (plan phase 04, 2026-12-09). It met every evaluation threshold on the self-made benchmark pages, the only set scored by the owner's choice: see the [README](../../README.md#docling-evaluation). Every Docling name has left `scanscribe.EXPERIMENTAL`, which is now empty, so all of `__all__` is under semver again, as ADR-0002 says.

`EXPERIMENTAL` stays as the mechanism for a future engine: a name listed there is public but outside semver until its own evaluation passes.
