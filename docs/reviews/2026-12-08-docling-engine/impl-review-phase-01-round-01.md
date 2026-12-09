---
review: implementation
plan: docs/plans/2026-12-08-docling-engine
phase: 01
round: 01
targeted_follow_up: false
adrs: [ADR-0001, ADR-0002, ADR-0003]
commit_sha: 93bd539
diff_base: 08963f7fcbba9f68867361dba34449de69f4fbb4
date: 2026-12-08
verdict: FAIL
reviewers:
  - { lens: contract, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-01-round-01-contract.md }
  - { lens: failure and retry, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-01-round-01-failure.md }
  - { lens: scope and composition, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-01-round-01-scope.md }
---

# Implementation review, phase 01, round 01: prototype and benchmark kit

## Inputs

Each reviewer got the plan, `phases/01-prototype.md`, `notes.md`, `AGENTS.md`, `CLAUDE.md` and the
frozen diff `08963f7..93bd539`, and was told not to open `docs/reviews/` or `reviews.md`. They ran
one at a time; each report was saved by `save-report` and committed before the next.

Mechanical check: all 9 tasks ticked; the phase delivers no requirement; `plan-tool.py check` has
0 errors and the accepted length warning.

## Findings

F84 to F107 are in [the plan's reviews.md](../../plans/2026-12-08-docling-engine/reviews.md):
7 Majors and 17 Nits, no Blockers. The scope reviewer said `set/pages.pdf` is committed; it is not
(`git check-ignore` matches `.gitignore:18`), as the other two found.

## Verdict

FAIL as reviewed: 7 Majors were open. The owner asked for every fix as proposed. All 7 Majors are
fixed; of the 17 Nits, 10 are fixed, 6 accepted and F99 contested. Each scorer fix was checked by
reverting it and watching its `check_score.py` case fail. `impl_review` is `passed`.

## Open items

None for phase 01. F87 changes R20's wording, so the plan and phase 04 need a design review or a
waiver before phase 04 is approved again.
