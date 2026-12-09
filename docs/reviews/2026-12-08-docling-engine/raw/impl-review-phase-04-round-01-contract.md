## Phase 04 contract review: scanscribe docling plan, diff 09d6ab04..dd757e1

**Verdict:** I found no Blocker or Major findings. Every task, requirement and decision this phase owns is met by an artifact in the diff, except task 2.6 (the tag command), which is still unticked and is due in the PR description. Everything below is a Nit.

### 1. Promises and where each is met

Phase 04 is a measurement phase. Its requirements are met by recorded evidence, not by code, so no test would fail if they regressed. That is listed as N1.

| Promise | Evidence | Test that would fail |
| --- | --- | --- |
| R14: WER gap ≤ 1 pp vs Paddle `gpu`, separate environments (D5) | `docs/demos/2026-12-08-docling-check/README.md:166`, `:180-183` and `:220` (0.39% vs 30.21% folder; 0.46% vs 30.52% PDF) | none (N1) |
| R19: WER < 3% | demo README `:221` | none (N1) |
| R15: inserted words ≤ 0.5% | demo README `:180-181` and `:222` (5/1,292 and 6/1,292) | none (N1) |
| R20: no looping pages | demo README `:223`; detector at `score.py:108-193` (line repeat and 3 to 20 word runs, `> 2`) | none (N1) |
| R16: all five structure scores | demo README `:187-193` and `:224-228` | none (N1) |
| R17: VRAM ≤ 8 GB, warm rate ≥ 0.5 pages/s, cold load ≤ 60 s | demo README `:199-208` and `:229-231`. I rechecked the warm rates from the wall and cold-load columns: 12/15.5 = 0.77, 12/15.3 = 0.78, 12/15.7 = 0.76 | none (N1) |
| Task 1.1: device on every row | all demo tables carry a Device column | n/a |
| Task 1.2: a pass or fail line per requirement | demo README `:216-233` | n/a |
| Task 2.1 / D9: supported in the README, names under semver, decision-log line, "self-made pages only" stated | `README.md:30-34` and `:277`; `docs/decision-log.md:7`; `src/scanscribe/__init__.py:29` (`EXPERIMENTAL = frozenset()`) | `tests/test_entry_point.py:81-83` (`test_no_public_name_is_experimental`) |
| Task 2.2: base install, network blocked | demo README `:235-241` | n/a (one-off run) |
| Task 2.3 / R1: Paddle `gpu` and `cpu` byte-identical to the baselines | demo README `:243-251`. The runs were at `1757e34`. Every later commit in the range changes only docstrings, help text and the version, and `__version__` never reaches the output (checked with grep), so the result still holds | none in CI; the baselines are compared by hand with `cmp` |
| Task 2.4 / D11: ADR-0004 outcome, listed, accepted | `docs/adrs/0004-second-engine-and-experimental-api.md:2` and `:39-42`; `docs/adrs/README.md:11` | n/a |
| Task 2.5: version 0.3.0 in pyproject, `__init__` and `uv.lock`; CHANGELOG dated | `pyproject.toml:3`, `src/scanscribe/__init__.py:27`, `uv.lock`, `CHANGELOG.md:5` | `tests/test_entry_point.py:135-138` (`test_version_matches_pyproject`) |
| Task 2.6: tag command | not done (unticked; it belongs in the PR description) | n/a |

### 2. Universal claims

D9 says all Docling names are under semver once Docling is supported. I searched the whole repository for "experimental" and `EXPERIMENTAL` outside the plans and reviews:
- Every remaining hit is either historical (ADR-0004's Decision and Consequences, decision-log rows 8 and 11) or correctly describes the now-empty set: the code, README, CHANGELOG and `docs/integration.md`.
- No stale "experimental" claim is left in `src/` or the CLI help.
- The renamed README anchor `#granite-docling-experimental` has no remaining links.

### 3. Observability and reuse

**Observability:** R14 to R20 can only be seen through a manual GPU run. CI cannot see them by design ("Nothing may require a GPU to run the tests"). See N1.

**Reuse:** the diff adds one test, `test_no_public_name_is_experimental`, and no new functions, classes, fixtures or modules. Nothing is duplicated, and nothing sits in the wrong place.

### Nits

- **N1** · demo README `:166-233` · R14–R17, R19, R20 · The phase 04 scores come from a one-time manual run, and Docling's raw text and JSON outputs from the self-made set are not committed. Unlike Paddle's `baseline/`, they can't be re-scored or diffed against later. Acceptable since the plan's Verify asks only for tables, but a future regression on these requirements has nothing to compare against. Committing the self-made Docling outputs would make them checkable.
- **N2** · demo README `:180-183` / `notes.md:172-174` · R14 · Paddle scored 30% WER because the default `--columns 1` reads across the two-column pages. That makes the ≤ 1 pp gap pass with no real margin test. The threshold's rationale assumed Paddle reads the self-made pages almost perfectly. R19 still bounds Docling's WER on its own, so this is reported, not blocking. The README's cause ("because it reads across two columns", `README.md:34`) isn't backed by a per-page breakdown in this diff.
- **N3** · `README.md:34`, `docs/decision-log.md:7` · R15/R19 · Both quote only the folder figures (0.39%). The PDF run is higher: WER and inserted words of 0.46%, close to R15's 0.5% limit. The demo README has both.
- **N4** · `tests/test_entry_point.py:81-83` · D9/ADR-0004 · The new test drops the old `set(__all__) >= EXPERIMENTAL` check. ADR-0004 `:42` keeps `EXPERIMENTAL` as the mechanism for a future engine, so a future non-public entry would go untested. It is trivially true today.
- **N5** · `README.md:248-254` · D9 · The list under "The public API is exactly the names in `scanscribe.__all__`" still names only the Paddle API (this text predates the diff). The 11 Docling names, now under semver, appear only in the later section at `:277`.
- **N6** · `docs/plans/2026-12-08-docling-engine/notes.md:174`, `:186-188`, `:221` · task 2.1 / plan Decision log 2026-12-09 · Notes still say "phase 04 measures real-page WER" and "Paddle's baseline … phase 04 (local)". Only `:185` got the "dropped" note.
- **N7** · `docs/adrs/0001-ocr-engine-behind-an-interface.md:2`, `docs/adrs/README.md:8` · D11 · ADR-0001 is still `accepted` and its index entry has no "superseded by ADR-0004" marker. This is consistent with the "Never edit an accepted ADR" rule; the forward link exists only in ADR-0004.
- **N8** · demo README `:240` · task 2.2 · With the network blocked, 5 permission tests skipped (`unshare -rn` maps the user to root). "Passes" holds, but those tests weren't run offline. They passed in a separate online run as the normal user.
- **N9** · task 2.5 · Its Verify requires the full check suite (ruff, mypy, pytest, sync check) at the version-bump commit. No record of that run is in the diff; I can't verify it read-only.
- **N10** · `docs/adrs/0004-…:2` / D11 · The diff can't show that the owner reviewed and accepted the ADR. Only the commit "Accept ADR-0004" (dd757e1) records it.
- **N11** · task 2.6 · Still unticked. The plan's table correctly says 7/8; the tag command must be in the PR description before this phase closes.

Files referenced:
- /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/README.md
- /home/geo/develop/projects/scanscribe/README.md
- /home/geo/develop/projects/scanscribe/src/scanscribe/__init__.py
- /home/geo/develop/projects/scanscribe/tests/test_entry_point.py
- /home/geo/develop/projects/scanscribe/docs/adrs/0004-second-engine-and-experimental-api.md
- /home/geo/develop/projects/scanscribe/docs/adrs/README.md
- /home/geo/develop/projects/scanscribe/docs/decision-log.md
- /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
