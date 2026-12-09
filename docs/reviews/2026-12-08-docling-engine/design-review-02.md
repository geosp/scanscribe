---
review: design
plan: docs/plans/2026-12-08-docling-engine
phase: all
round: 02
targeted_follow_up: false
adrs: [ADR-0001, ADR-0002, ADR-0003]
commit_sha: 10e69330a6802506444d06a98828e050ae08d369
diff_base: n/a
date: 2026-12-08
verdict: FAIL
reviewers:
  - { lens: fresh reader, agent: design-reader, status: completed, report: raw/design-review-02-fresh-reader.md }
  - { lens: codebase fit, agent: design-reviewer, status: completed, report: raw/design-review-02-codebase-fit.md }
  - { lens: zoom out, agent: design-reviewer, status: completed, report: raw/design-review-02-zoom-out.md }
---

# Design review 02: Granite Docling 500M as a second, selectable engine

## Inputs

Reviewers received only:

- fresh reader: `docs/plans/2026-12-08-docling-engine/plan.md`;
- codebase fit: the plan, `phases/01-prototype.md` to `phases/04-evaluation.md`, `notes.md`, ADR-0001 to ADR-0003 and `docs/adrs/README.md`, `AGENTS.md`, `CLAUDE.md` and the repository;
- zoom out: the same, without `AGENTS.md` and `CLAUDE.md`.

Both `design-reviewer` briefs added one constraint: do not open `docs/reviews/` or the plan's `reviews.md`, so that no reviewer saw another's report (the round 1 rule 3 breach). Reviewers ran one at a time; each report was saved by `save-report` and committed before the next started.

Revision: `10e6933`. The clean-checkout suite run was done before round 1 and not repeated.

## Fresh reader paraphrase

See [raw/design-review-02-fresh-reader.md](raw/design-review-02-fresh-reader.md). No section was unparaphrasable. The Summary paraphrase matched the plan, except for the R-range, the gates and offline inference (F38 to F40).

## Findings

F29 to F59 are in [the plan's reviews.md](../../plans/2026-12-08-docling-engine/reviews.md), round 2: 16 Majors and 15 Nits, no Blockers. No closed round 1 finding came back.

## Verdict

FAIL as reviewed (docs/reviews/README.md rule 5): 16 Majors were open. The owner then asked for every fix as proposed. All 16 Majors are fixed. Of the 15 Nits, 14 are fixed, F55 is contested (issue #19 asks for HTML) and F59 is partly accepted. `design_review` is set to `passed` on the plan and every phase: every reviewer completed and no Blocker or Major is open.

The fixes were not re-checked by fresh reviewers; the design-review skill stops after round 2. A targeted follow-up (rule 6) would run codebase fit and zoom out on F29 to F37.

## Open items

None.
