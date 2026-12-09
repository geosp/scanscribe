---
review: implementation
plan: docs/plans/2026-12-08-docling-engine
phase: 03
round: 01
targeted_follow_up: false
adrs: [ADR-0001, ADR-0002, ADR-0003]
commit_sha: 4ca6c1447d64e8d8e22fe01cade33d1fd18c56c4
diff_base: 8e4c97538b96692f459c5c40d03a7a88cd0f80fe
date: 2026-12-09
verdict: FAIL
reviewers:
  - { lens: contract, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-03-round-01-contract.md }
  - { lens: failure and retry, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-03-round-01-failure.md }
  - { lens: scope and composition, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-03-round-01-scope.md }
---

# Implementation review, phase 03, round 01: Structured exports and docs

## Inputs

Each reviewer got the plan, `phases/03-exports.md`, `notes.md`, `AGENTS.md`, `CLAUDE.md`, ADR-0001
to ADR-0003 (the ADRs in force; ADR-0004 is still proposed) and the frozen diff `8e4c975..4ca6c14`,
and was told not to open `docs/reviews/` or `reviews.md`, nor `in/` or `out/`. They ran one at a
time, and each report was committed before the next started. All three reports were saved by
`save-report`.

Mechanical check: all 8 tasks ticked; R5 to R8 are defined with 1, 1, 2 and 2 scenarios;
`plan-tool.py check` has 0 errors and 1 length warning. The test suite passed once from a clean
checkout of `4ca6c14` with only the documented setup (297 passed, 5 skipped).

## Findings

F134 to F152 are in [the plan's reviews.md](../../plans/2026-12-08-docling-engine/reviews.md):
1 Major and 18 Nits, no Blockers.

## Verdict

FAIL as reviewed: 1 Major (F134) is open (docs/reviews/README.md rule 5: every Major fixed or
contested before a PASS).

After the round, the owner asked for every proposed fix and for the rest to be accepted. F134 and
8 Nits are fixed in `1b25fb3` (code and tests) and `faeeefc` (plan and docs). Each code fix's
test failed before the fix and again with the fix reverted. 10 Nits are accepted with the reasons
in `reviews.md`. The suite passes (310 passed, 6 skipped), and the real-model tests, including the
real-docling-core R8 and header-and-footer tests, pass on `gpu:0`. `impl_review` is `passed`; no
second round, since the one Major is fixed and pinned by its tests.

## Open items

None.
