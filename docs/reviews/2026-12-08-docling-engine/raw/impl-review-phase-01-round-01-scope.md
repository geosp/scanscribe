Scope review of phase 01 (diff 08963f7..93bd539, docs/demos/2026-12-08-docling-check/ plus plan updates)

I checked the warm-rate arithmetic in every README table against R17's definition, N / (wall − cold). All of it holds: 12/(20.1−4.8)=0.78, 12/(38.6−4.8)=0.36, 14/(6.6−3.6)=4.67, and so on. measure.py's counters are created once per run and have the scope its docstring states. The prototype groups each batch by route the way D6 says, and progress fires as each page joins a run, as D3 says. I found the problems below. I only read the code; nothing was run.

MAJOR

1. score.py:102-108 (longest_repeat), used for R20 and the risk "model loops". The repeat counter works on lines, but a "line" is a different size for each engine.
   - Paddle's text output has one visual line per line.
   - Docling's text format (D3, and prototype.py:247-249) writes one block per line. A paragraph block's text has no newlines, so a whole paragraph is one line.
   - Failure: Docling loops inside one paragraph ("the mill turned and the mill turned and …") and stops before the cap. The page is one long line, so longest_repeat=1 and looping_pages=0. R20 passes while the page loops, and R11's cap doesn't flag it either.
   - Only an exact repeat of a whole block 3 times in a row is caught. check_score.py:68-69 tests just that case (a footer repeated on newline-separated lines), so the paragraph-sized unit is never exercised.
   - Test that would expose it: one paragraph block with a sentence repeated 3 times inside it should count as a looping page.

2. score.py:164 and 158-160, R15. Inserted words are counted as alignment insertions only (`w.ins`). The plan's Terms define the inserted-word rate as "output words absent from the ground truth".
   - Failure: Docling replaces an unclear word with an invented one ("seven" becomes "eleven"). That counts as a substitution, not an insertion, so the R15 rate never sees invented text that takes the place of a real word.
   - Pages in the output but not in truth.json (`extra_pages`, line 171) don't count toward `ins` or `out_words` at all. An invented extra page adds nothing to R15.
   - Test: check_score's "eleven" edit should raise the inserted-word count under the plan's definition. Today it is counted only in subs (check_score.py:85).

3. prototype.py:166-172 and 221-224 against the frozen JSON shape (notes.md#d2, round 3: `"decode_error": false` on every page), plus score.py:263.
   - Task 3.1 says the prototype "writes text and JSON in the frozen shapes". It writes no `decode_error` field.
   - A page that stays under the cap but won't decode is written as `truncated: false, blocks: []`, the same as an empty page, and no stderr line is printed.
   - score_json counts only `truncated_pages` and ignores `decode_error`. check_score's json_output (check_score.py:24-28) also omits the field.
   - Failure: in phase 04, scanscribe's `--format json` marks a page `decode_error`. score.py reports 0 flagged pages, and the page shows up only as lower structure scores. The prototype would have hidden the same case in phase 01.
   - No test covers decode_error in either script.

4. Folder baseline depends on system fonts. Affects R1 (tasks 2.1 and 2.5): baseline/paddle-*-folder.txt and make_pages.py:26-31.
   - The PNG folder isn't committed; make_pages.py regenerates it. It reads fonts from /usr/share/fonts/liberation-*, which belong to the OS.
   - The "identical bytes twice" check was done on one machine at one time. R1's promise is "same command before and after" across phases 02 to 04.
   - Failure: Fedora updates liberation-fonts, or phase 02 runs on another machine. The pixels change, so the Paddle folder output differs from paddle-*-folder.txt even though the code is unchanged. That is a false R1 failure, or the baseline gets "refreshed" and hides a real one.
   - The PDF baselines are safe because set/pages.pdf is committed.
   - The README's `cmp pages.pdf` check would catch font drift, but nothing says the folder baselines are invalid when it fails.
   - Fix: commit the font files' hashes and assert them in make_pages.py, or diff R1 on the PDF only.

NITS

- README "Worst case (D6)" / plan D6 "a capped page took 88.7 s … a batch takes as long as its slowest page": the batch size of the --force-cap run isn't recorded, and nothing measured a 4-page batch holding a capped page. In HF generate, the finished rows keep going until the cap, so the KV cache grows for all 4 rows. My rough estimate for a 350M Granite base is about 1 GB extra, so R17's 8 GB likely still holds. But D6's time and VRAM worst case at the adopted batch size is asserted, not measured.
- README speed table (batches 1/2/4): which route each page took isn't recorded. If all 12 self-made pages were coarse, every batch was a full 4. On denser real pages a run can split 2/2 by route into two generate calls, which lowers the effective batch below the 0.78 pages/s measured. Phase 04 is meant to cover this, but nothing flags it now.
- score.py:236-242: `pool = list(out_foot)` is rebuilt for each truth footnote instead of once per page, so two footnotes on one page could both claim the same output words. No current page has more than one footnote (truth.json pages 1, 2, 5, 6 have one each), so it has no effect today.
- score.py:250-252: an equation counts as found if the page has any equation block (`min(want, count)`), whatever its content. Garbage equation blocks would pass R16's equation measure.
- score.py:136-140, split_text_output: a dict keyed by page number, so a repeated `--- Page N ---` marker silently overwrites the earlier text. A looping or duplicated page would vanish from scoring instead of counting as inserted words.
- score.py:221-223: one output table can be the best match for several truth tables on the same page. Each page has at most one table, so there is no effect today.
- prototype.py:166-170 (`except ValueError`): this relies on docling-core raising ValueError for every decode failure. That held for the one truncated case observed. Other exception types would crash the run instead of producing R11's "no blocks" fallback. Unverified beyond that one case.
- measure.py:105, peak RAM: `RUSAGE_CHILDREN.ru_maxrss` counts only descendants that were waited for. Grandchildren that weren't reaped are missed, which doesn't quite match the docstring's "any process in the command's tree". It makes no difference for the single-process runs measured.
- measure.py VramPoller: polls every 0.2 s plus nvidia-smi's own latency. PyTorch's caching allocator keeps reserved memory, so missing short spikes is unlikely to matter, but the peak is a sampled lower bound.

Files: /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/score.py, /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/check_score.py, /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/prototype.py, /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/measure.py, /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/make_pages.py, /home/geo/develop/projects/scanscribe/docs/demos/2026-12-08-docling-check/README.md, /home/geo/develop/projects/scanscribe/docs/plans/2026-12-08-docling-engine/notes.md
