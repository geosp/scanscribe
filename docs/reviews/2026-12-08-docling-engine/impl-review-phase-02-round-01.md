---
review: implementation
plan: docs/plans/2026-12-08-docling-engine
phase: 02
round: 01
targeted_follow_up: false
adrs: [ADR-0001, ADR-0002, ADR-0003]
commit_sha: 41302bc
diff_base: 647d1fec64145f5b11368a92d177daafb0041b7c
date: 2026-12-08
verdict: FAIL
reviewers:
  - { lens: contract, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-02-round-01-contract.md }
  - { lens: failure and retry, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-02-round-01-failure.md }
  - { lens: scope and composition, agent: impl-reviewer, status: completed, report: raw/impl-review-phase-02-round-01-scope.md }
---

# Implementation review, phase 02, round 01: Docling engine, selection and text output

## Inputs

Each reviewer got the plan, `phases/02-engine.md`, `notes.md`, `AGENTS.md`, `CLAUDE.md` and the
frozen diff `647d1fe..41302bc`, and was told not to open `docs/reviews/` or `reviews.md`. They ran
one at a time, and each report was committed before the next started. The contract and failure
reports were saved by `save-report`. The scope report was re-typed from the hand-back after
`save-report` refused two mistyped end snippets.

Mechanical check: all 12 tasks ticked; every delivered requirement is defined and has scenarios;
`plan-tool.py check` has 0 errors.

## Findings

F108 to F133 are in [the plan's reviews.md](../../plans/2026-12-08-docling-engine/reviews.md):
1 Major and 25 Nits, no Blockers. Checked after the reviews, against the cached model at the pinned
revision: the tokenizer's pad (100256) equals the generation config's `pad_token_id`, and
end-of-text (100257) is the only stop id in both, so F108's suspected mismatch does not occur at
that revision; the capped-plus-short batch remains untested. Also checked: the installed
docling-core's `ContentLayer` has body, furniture, background, invisible and notes (F116).

## Verdict

FAIL as reviewed: 1 Major was open. The owner asked for every fix as proposed. The Major is fixed;
of the 25 Nits, 16 are fixed and 9 accepted (F110 partly). Each code fix was checked by reverting
it and watching its test fail. The GPU model tests, including a new batch of one capped and one
short page, pass on `gpu:0`. `impl_review` is `passed`.

`ruff format` rewrote a code block in the saved contract report; the change was reverted, and
`docs/reviews/*/raw` is now excluded from ruff so verbatim reports stay unchanged.
