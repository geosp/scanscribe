Scope review: phase 04 (Evaluation and release), diff 09d6ab0..dd757e1, at /home/geo/develop/projects/scanscribe

Summary: I found no Blocker or Major findings. In this phase the code changes only docstrings, CLI help text, the version and `EXPERIMENTAL`. The measurement mechanisms are scoped as R17 defines them:
- The cold load runs from process start to page 1's progress line. `measure.py:105` reads it from the first `Processing page 1` line.
- The model loads eagerly in `DoclingEngine.__init__` (`src/scanscribe/docling_engine.py:206-221`), so the cold load includes the model load.
- The warm rate is all pages over (wall time − cold load) (`measure.py:107`). It holds when progress lines arrive in batches (D6), because `on_page` fires as each page joins a run, before generation.
- R20's looping check counts per page (`score.py:193`, `repeat > 2`, word runs of 3 to 20).
- R15's rate uses Docling's own word count as the denominator (1,292), as R15 says.
- The tables cover each of R14 to R17, R19 and R20 for both folder and PDF, with a device on every row.

Findings, all Nits:

- N1 · docs/demos/2026-12-08-docling-check/README.md:655, :726 · Tasks 2.2 and 2.3, R1. The network-blocked `pytest` run and the byte-identical Paddle runs were done at `1757e34`. The shipped code came later: commits 1162543 and 4a214b7 change `src/scanscribe/__init__.py` (`EXPERIMENTAL`, `__version__`), the CLI help text and `tests/test_entry_point.py`. So the evidence was not taken on the code that ships. Nit because I checked `git diff 1757e34..dd757e1 -- src tests`: it holds only docstrings, help text, the version and the `EXPERIMENTAL` constant, none of which affects OCR output or network use. To expose it: rerun task 2.2's command at the final commit.

- N2 · docs/demos/2026-12-08-docling-check/README.md:729 · Task 2.2. No single run had every test running with the network blocked. The `unshare -rn` run maps the user to root, so 5 permission tests skipped (305 passed, 11 skipped). The full run (310 passed) had the network up. Nit because those 5 tests are about file permissions, not network or model downloads. To expose it: run as the normal user with the network blocked another way (for example a network namespace without the root mapping), or say in the demo README why the gap is acceptable.

- N3 · README.md:554, docs/decision-log.md:7 · R17. They give "4.3 GB of VRAM", but `measure.py:116` reports GiB (MiB / 1024): 4.29 GiB is about 4.6 GB. R17's limit is "≤ 8 GB". It passes in either unit, so only the wording is wrong.

- N4 · tests/test_entry_point.py:81-83 · D9, D11. The old subset check `set(__all__) >= EXPERIMENTAL` was replaced by `frozenset() == EXPERIMENTAL`. ADR-0004:42 says `EXPERIMENTAL` "stays as the mechanism for a future engine". Once a name is added, no test checks that every experimental name is public, and the equality test will simply be edited. Nit because the set is empty today. To expose it: keep the subset assertion beside the emptiness check.

- N5 · docs/plans/2026-12-08-docling-engine/plan.md:21, :344, :408 · D9. After the outcome, the plan still says the API is "experimental (D9)" (Summary), and Rollout says "While Docling is experimental (D9), its names can be removed in a minor version". Nit because these lines are conditional or historical, but a reader can no longer tell the plan's current state from them.

- N6 · docs/plans/2026-12-08-docling-engine/phases/04-evaluation.md:9 · Process. The frontmatter says `impl_review: { status: none, rounds: 0 }`, but round 1's contract and failure reports are committed (b0101f6, 25218fc). These two commits are outside the reviewed range, so I cannot fully verify this. It may be updated when the round closes.

- N7 · docs/demos/2026-12-08-docling-check/README.md:709 · R14. The margin is about 30 pp because Paddle ran with its default `--columns 1` on two-column pages, so Paddle's 30% WER comes mostly from reading order. R14 is met as written. Nit because the threshold says little about raw recognition quality on this set; R19 (< 3%) carries that.

- N8 · docs/demos/2026-12-08-docling-check/README.md:711 · R15. The PDF run's inserted-word rate is 0.46% against a 0.5% limit: one more invented word in 1,292 would fail it. The demo README notes "little headroom". It passes as scoped, but whether Docling stays supported on real pages rests on a set where it nearly failed. The plan's Risks already accept this, so I rate it Nit.

Checked with no finding:
- R17 was measured in both phase 01 and phase 04, as R17 requires.
- Cold load against warm rate fits D6's per-batch progress.
- The scorer's looping check is per page.
- Both Paddle extras were compared with `cmp` for folder and PDF against `baseline/paddle-{gpu,cpu}-{folder,pdf}.txt`.
- `test_version_matches_pyproject` (tests/test_entry_point.py:135-138) covers task 2.5's version bump.
- `uv.lock` was bumped to match.
- No stale "experimental" text is left in `src/`, the CLI help, the README, CHANGELOG or integration.md.
- The decision log has the D9 line.
- ADR-0004 is accepted, has its outcome and is listed in `docs/adrs/README.md`.
- Task 2.6 (the tag command) is still open, as the phase file shows.
