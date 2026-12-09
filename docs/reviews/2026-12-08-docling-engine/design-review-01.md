---
review: design
plan: docs/plans/2026-12-08-docling-engine
phase: all
round: 01
targeted_follow_up: false
adrs: [ADR-0001, ADR-0002, ADR-0003]
commit_sha: 6da95bf23b8a9a10011ef94a66aa941ea50d889f
diff_base: n/a
date: 2026-12-08
verdict: FAIL
reviewers:
  - { lens: fresh reader, agent: design-reader, status: completed, report: raw/design-review-01-fresh-reader.md }
  - { lens: codebase fit, agent: design-reviewer, status: completed, report: raw/design-review-01-codebase-fit.md }
  - { lens: zoom out, agent: design-reviewer, status: completed, report: raw/design-review-01-zoom-out.md }
---

# Design review 01: Granite Docling 500M as a second, selectable engine

## Inputs

Reviewers received only:

- fresh reader: `docs/plans/2026-12-08-docling-engine/plan.md`;
- codebase fit: the plan, `phases/01-prototype.md` to `phases/04-evaluation.md`, `notes.md`, ADR-0001 to ADR-0003 and `docs/adrs/README.md`, `AGENTS.md`, `CLAUDE.md` and the repository;
- zoom out: the same, without `AGENTS.md` and `CLAUDE.md`.

Revision: `6da95bf`. The suite passed from a clean checkout of that commit with `uv sync --locked` (175 passed, mypy clean) on Python 3.12.12. That check ran after the reviewers, not before.

**Deviations:**

- The zoom-out reviewer read the codebase-fit report, which had been committed under `raw/` before it started. That breaks rule 3. Its findings cite their own code evidence, and F8 and most of F9 appear in no other report.
- `save-report` refused the zoom-out transcript twice, so that report was re-typed from the reviewer's hand-back.

## Fresh reader paraphrase

See [raw/design-review-01-fresh-reader.md](raw/design-review-01-fresh-reader.md). It found no unparaphrasable section. It flagged that the Summary hides the experimental fallback (F9), the R4 restriction (F10) and the text path (F1).

## Findings

The findings F1–F28 and their resolutions are in [the plan's reviews.md](../../plans/2026-12-08-docling-engine/reviews.md), round 1: 15 Majors and 13 Nits, no Blockers.

## Verdict

FAIL (docs/reviews/README.md rule 5): 15 Majors were open. The owner then asked for every fix, with the sentinel for F2. All 15 Majors are fixed. Of the 13 Nits, 12 are fixed and 1 is accepted (F16, the line budget); F28 is partly accepted.

The verdict stays FAIL for this round, because the zoom-out reviewer saw the codebase-fit report (rule 3). A second round with fresh reviewers decides the gate.

## Open items

None from round 1. Round 2 re-checks the Major fixes.
