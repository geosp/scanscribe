---
review: design
plan: docs/plans/2026-12-08-docling-engine
phase: all
round: 03
targeted_follow_up: false
adrs: [ADR-0001, ADR-0002, ADR-0003]
commit_sha: aee415b
diff_base: n/a
date: 2026-12-08
verdict: FAIL
reviewers:
  - { lens: fresh reader, agent: design-reader, status: completed, report: raw/design-review-03-fresh-reader.md }
  - { lens: codebase fit, agent: design-reviewer, status: completed, report: raw/design-review-03-codebase-fit.md }
  - { lens: zoom out, agent: design-reviewer, status: completed, report: raw/design-review-03-zoom-out.md }
---

# Design review 03: Granite Docling V2 500M as a second, selectable engine

## Inputs

Same as round 2: the fresh reader got `plan.md` only; codebase fit got the plan, phases, notes, ADRs, `AGENTS.md`, `CLAUDE.md` and the repository; zoom out the same without the guidance files. Neither `design-reviewer` could open `docs/reviews/` or `reviews.md`. Reviewers ran one at a time; each report was saved by `save-report` and committed before the next.

Revision: `aee415b`, after phase 01's runs and the owner's decisions on batching, heading scoring and the measurement set.

## Fresh reader paraphrase

See [raw/design-review-03-fresh-reader.md](raw/design-review-03-fresh-reader.md). No section was unparaphrasable. The Summary paraphrase omitted batching and ADR-0004 (F65).

## Findings

F60 to F83 are in [the plan's reviews.md](../../plans/2026-12-08-docling-engine/reviews.md), round 3: 1 Blocker, 11 Majors and 12 Nits. No closed finding came back.

## Verdict

FAIL as reviewed: the Blocker F60 and 11 Majors were open. The owner then asked for every fix as
proposed. The Blocker and all 11 Majors are fixed; of the 12 Nits, 11 are fixed (F78 partly
accepted) and F72 is contested. `design_review` is `passed` on the plan and every phase.

The fixes were not re-checked by fresh reviewers. A targeted follow-up would run codebase fit and
zoom out on F60 to F62.

## Open items

None.
