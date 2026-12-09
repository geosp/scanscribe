Phase 04 implementation review, failure lens (diff 09d6ab0..dd757e1, 7 commits)

Scope note for the failure lens: the diff has no long-running unit. Code changes are limited to:
- docstring and help-text edits in `src/scanscribe/api.py`, `cli.py`, `engine.py`, `output.py` and `results.py`;
- `EXPERIMENTAL` emptied and `__version__` set to 0.3.0 in `src/scanscribe/__init__.py:27-30`;
- the version in `pyproject.toml` and `uv.lock`;
- one test replaced in `tests/test_entry_point.py:81-83`.

No activity, batch loop, script or consumer was added or changed. `score.py` and `measure.py` are not in the diff. So the step-by-step await/side-effect trace has nothing to walk. The only "partial run" surface is the release process itself (bump, then merge, then tag), covered below. I ran nothing: no tests, builds or measurements.

Findings

No Blocker or Major findings. Every requirement row in the demo README (R14, R15, R16, R17, R19, R20) meets the plan's thresholds (`plan.md` R14–R20). Docling is supported per D9, with a decision-log line (`docs/decision-log.md:7`). The README says the results come from self-made pages (`README.md:52`). ADR-0004 is accepted with its outcome. The version is bumped in both places, the CHANGELOG is dated, and 2.6 is correctly left unticked.

Nits (one line each):

- Release ordering (D9 / task 2.5–2.6), from the "death between the last save and completion" angle: `README.md:97` and `docs/integration.md:78-79` tell dependents to pin `@v0.3.0`, and `CHANGELOG.md:5` dates 0.3.0 as 2026-12-09. The tag doesn't exist until the owner runs the 2.6 command after merge. If the PR merges and tagging is delayed or skipped, `main` documents a pin that fails to resolve. This follows the plan's Rollout ("Phase 04 bumps the version to 0.3.0; the owner then tags"), so it's flagged only because nothing checks it.
- Runs vs. shipped tree (task 1.1, 2.2, 2.3, R17): `docs/demos/2026-12-08-docling-check/README.md:153,224` say the runs and the offline test pass were at `1757e34`. After that, src/tests/uv.lock changed (`git diff --stat 1757e34 dd757e1` shows 9 files, including `tests/test_entry_point.py` and `uv.lock`). The changes are docstrings, help text, the version and `EXPERIMENTAL`, so OCR results can't differ. But the 2.2 "network-blocked pytest passes" evidence isn't for the final tree, whose test file changed.
- Task 2.2 verify, "passes": the offline run under `unshare -rn` skipped 5 permission tests because the user maps to root (demo README:227). Those tests were run with the network up, not offline. That is acceptable, but the offline evidence doesn't cover the whole suite.
- Unit mismatch (R17): the measured peak is 4.29 GiB (demo README:188-191,216). `README.md:52` and `docs/decision-log.md:7` report it as "4.3 GB". 4.29 GiB is about 4.6 GB, still well under the 8 GB threshold, so the verdict is unaffected.
- Selective reporting (R14/R15/R19): `README.md:52` and the decision log quote only the folder numbers (WER 0.39%, inserted 0.39%). The PDF run is 0.46% for both (demo README:168). It passes R15's 0.5% with little headroom, which the demo notes and the README omits.
- `EXPERIMENTAL` is not in `__all__` (`src/scanscribe/__init__.py:29-56`), yet `README.md:277`, `docs/integration.md:79` and ADR-0004's Outcome present `scanscribe.EXPERIMENTAL` as a public mechanism. By ADR-0002 ("everything else is internal") it is internal, so a future engine relying on it has no semver footing. This predates the diff; flagged because ADR-0004 now says it "stays as the mechanism".
- Stale plan text after the outcome (D9): `plan.md:21` (Summary: "experimental (D9)") and Rollout "While Docling is experimental (D9), its names can be removed in a minor version" still read as if the outcome were pending. `notes.md:185-187` still says Paddle's local-set baseline "is measured in phase 04" despite the parenthetical saying the local set was dropped.
- Contract change by waiver (R14, R15, R17, R19, R20): the local set and chapter timing were removed from approved acceptance criteria. This is recorded in the plan Decision log (`plan.md:486-489`), `reviews.md` (waiver, overriding a fresh design review) and `docs/decision-log.md:7`. It is properly documented as the owner's choice and noted only because it narrows what "supported" rests on (real pages unscored; Risks section).
- R1 test-change wording: R1 says only the pinned lists in `tests/test_entry_point.py` "gain entries". This phase replaces a test (`test_experimental_names_are_public_docling_names` becomes `test_no_public_name_is_experimental`). The replaced test was added by this plan, not pre-existing, so this is not a real R1 regression.

Relevant files:
- /home/geo/develop/projects/scanscribe/src/scanscribe/__init__.py
- /home/geo/develop/projects/scanscribe/tests/test_entry_point.py
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/README.md
- /home/geo/develop/projects/scanscribe/README.md
- /home/geo/develop/projects/scanscribe/docs/integration.md
- /home/geo/develop/projects/scanscribe/docs/decision-log.md
- /home/geo/develop/projects/scanscribe/docs/adrs/0004-second-engine-and-experimental-api.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/plan.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
