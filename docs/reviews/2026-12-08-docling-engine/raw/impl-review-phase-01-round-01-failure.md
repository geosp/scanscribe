Review of phase 01 (docling plan), diff 08963f7..93bd539, failure lens (what happens when a run stops partway and runs again)

Scope: the phase ships no package code. The long-running units are the demo scripts in /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/: make_pages.py, prototype.py, measure.py, converter.py, score.py and check_score.py. score.py and check_score.py only read files and print; they have no side effects to replay. I traced the other four in order.

- **make_pages.py (main, lines 449-485):**
  1. `mkdir(exist_ok=True)`.
  2. One `pageNN.png` is saved per page, in a loop.
  3. `pages.pdf` is saved.
  4. `truth.json` is written last, non-atomically.
  - It never clears the folder first.
- **prototype.py (main, lines 193-255):**
  1. `open_source` runs.
  2. The model loads (`from_pretrained` ×2, `.to(device)`).
  3. Per group: render, route, generate, then decode.
  - Every result is held in memory.
  - After the `with` block, `--text`, `--json` and `--stats` are written in that order with `write_text`, which is non-atomic.
  - Nothing is saved before the end.
- **measure.py (main, lines 341-372):**
  1. Popen.
  2. The VRAM poller thread starts; it runs `nvidia-smi` every 0.2 s (319-338).
  3. The loop reads stderr lines.
  4. `wait`.
  5. The poller stops.
  6. `getrusage(RUSAGE_CHILDREN)`.
  7. The table is printed to stdout.
- **converter.py:** it loads the JSON, then writes text and then JSON, both non-atomically.

## Findings

**F1 · Major · README.md:30-34 vs .gitignore:18 · task 2.1, R1 baselines**
- **What's wrong:** `set/pages.pdf` is not committed. The README says "[set/pages.pdf] ... and set/truth.json ... Both are committed", and its reproducibility check is `cmp /tmp/selfmade/pages.pdf docs/demos/2026-12-08-docling-check/set/pages.pdf`. But `git ls-tree -r 93bd539` lists only `set/truth.json`. `git check-ignore` shows `.gitignore:18:*.pdf` ignoring `set/pages.pdf`; it exists only as an ignored file in this working copy.
- **Failure scenario:** a fresh clone (the documented "clean checkout" run, or the phase 04 run) runs the README's `cmp` and gets "No such file". The PDF baselines `baseline/paddle-*-pdf.txt` can't be tied to a committed input. They depend on regenerating the PDF, and that needs the same Pillow version and the system fonts at the hard-coded Fedora paths (make_pages.py:26-31).
- **Fix:** add a `.gitignore` exception (e.g. `!docs/demos/2026-12-08-docling-check/set/pages.pdf`) and commit the file, or correct the README.
- **Test that exposes it:** `git ls-files docs/demos/2026-12-08-docling-check/set/` on a fresh clone, then run the README's `cmp` command.

**F2 · Major · prototype.py:169-175, 222-224; converter.py:414 · task 3.1/2.2 (frozen shape, D2), R23 evidence**
- **What's wrong:** the prototype no longer writes the frozen JSON shape. The shape frozen in notes.md#d2 has `"decode_error": false` per page (notes.md:98; plan decision log, design review round 3). prototype.py writes only `{"number", "truncated", "blocks"}`, and so does converter.py:414.
- **Failure scenario:** a page whose output stays under the cap but raises `ValueError` in `DocLangDocDeserializer`.
  - `decode()` returns None, and the page is written as `truncated: false, blocks: []` with no stderr line (line 220 only logs truncation).
  - The text output has a bare `--- Page N ---`.
  - The result looks exactly like a blank page, so a rerun or a scorer can't tell a decode failure from an empty page. That is the case R23/R18 exists for.
  - Only the `--stats` file records `decoded: false`.
- **The scorer has the same gap:** score.py:265 counts only `truncated` pages and ignores `decode_error`. Phase 04's JSON scoring would therefore show an undecodable page only as missing blocks.
- **Tests that expose it:**
  - Feed `decode()` a well-formed-but-invalid DocLang string under the cap and check the JSON page for `decode_error: true` and a stderr line.
  - Add a `check_score.py` case with `decode_error: true`.

**F3 · Major (evidence weight) / could be Nit · measure.py:349-372 · R17 measurement**
- **What's wrong:** a run that fails partway still prints a normal-looking result row.
  - `pages = max(page_times)` comes from progress lines, and the warm rate uses that number.
  - The exit code goes only to stderr (line 364); the table goes to stdout.
  - prototype.py logs `Processing page N...` for a whole group *before* generating it (lines 203-207).
- **Failure scenario:** 12 pages, batch 4, CUDA OOM or a crash while generating the last group.
  - Progress lines for pages 9-12 were already printed.
  - measure.py prints `| gpu:0 | 12 | <wall> | ... | <warm> |`, a full-set row with a plausible warm rate, for a run that produced no output (prototype writes nothing on a crash; see F4).
  - Only the stderr `exit code: 1` and measure's return code show the failure. Someone copying the stdout table (as the README tables were) records a bogus R17 number.
- **Test that exposes it:** wrap `sh -c 'echo "Processing page 1..." >&2; echo "Processing page 2..." >&2; exit 1'`. The table shows Pages 2 and a warm rate. Fix: suppress the rates on a non-zero exit, or put the code in the table.

**F4 · Nit · prototype.py:193-255 · task 3.1 / R11 evidence:** nothing is saved until every page is done. A death at page 11 of 12 (OOM, Ctrl-C, or an exception other than `ValueError`) loses all pages, and output files at the same `--text`/`--json` paths from a previous run survive untouched and look current to `score.py`. Demo-only, so Nit. Test: run with `--text out.txt` over an old `out.txt`, kill it mid-run, and score.

**F5 · Nit · prototype.py:171-175 · R11/R23 evidence:**
- Only `ValueError` is caught, and `blocks_from` (lines 125-166) runs outside the `try`. A partly-decodable output would raise on `item.data.grid` or `doc.pages[prov.page_no]` (KeyError/AttributeError), which aborts the whole run; combined with F4, all pages are lost.
- So the README's claim that the R11 fallback works ("the run went on") was observed only for the `no element found` case, which notes.md:38 calls verified. Phase 02 should not infer a broader guarantee.
- Nit because the R11 tests in phase 02 cover the real engine.

**F6 · Nit · prototype.py:239-255, converter.py:417-430 · task 3.1:** the three output files are written in sequence and non-atomically. A kill between them leaves a new `out.txt` next to an old `out.json`/`stats.json` from a previous run, which is an inconsistent set. Demo-only.

**F7 · Nit · make_pages.py:449-485 · task 2.1:**
- **Partial run:** it never empties the output folder, and `truth.json` is written last. A run that dies after some PNGs leaves new PNGs next to a previous run's `pages.pdf` and `truth.json`.
- **Reused folder:** a folder that already holds `page13.png`/`page14.png` from another generator gets OCR'd as 14 pages, because `pages.py:41,50` accepts any image file in the folder.
- **Why only a Nit:** `score.py` reports `extra_pages`, so this is detectable.

**F8 · Nit · measure.py:360 · R17 "peak RAM is the largest process in the tree":** `RUSAGE_CHILDREN` also counts measure's own waited-for `nvidia-smi` children (line 327) and only the descendants that were reaped. For these workloads it is harmless (nvidia-smi is far below 2 GB), but it doesn't match the docstring's wording exactly.

**F9 · Nit · measure.py:349 · overlapping or cancelled runs:**
- **Ctrl-C:** stops both measure and the child (same process group) and prints no table, which is fine.
- **Grandchild holding stderr:** if the child leaves a grandchild holding stderr open, the loop blocks until the grandchild exits.
- **Two overlapping runs:** they are kept apart by the pid tree for VRAM. But two prototype runs with the same `--text` path are last-writer-wins.
- Recorded for completeness; not a problem for the recorded runs.

No other mismatches against the phase's tasks or D4/D6/D7/D8 under this lens. The prototype groups each batch by route, as D6 describes, and pins `REVISION` per D7 (prototype.py:36, 63-66).
