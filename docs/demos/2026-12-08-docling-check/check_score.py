"""Check score.py on outputs built from truth.json, perfect and with known errors.

    uv run python docs/demos/2026-12-08-docling-check/check_score.py <truth.json>

It exits 0 when every expected count matches, and prints the score tables of the error runs.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
import score  # noqa: E402

from scanscribe import format_pages  # noqa: E402


def text_output(truth: dict[str, Any]) -> str:
    """The text format (D3) of pages 1 to N, built by scanscribe's own `format_pages`."""
    return format_pages([[b["text"] for b in p["blocks"]] for p in truth["pages"]])


def json_output(truth: dict[str, Any]) -> dict[str, Any]:
    pages = [
        {"number": p["number"], "truncated": False, "decode_error": False, "blocks": p["blocks"]}
        for p in truth["pages"]
    ]
    return {"schema_version": 1, "engine": "truth", "model_revision": "n/a", "pages": pages}


def check(label: str, got: object, want: object) -> bool:
    ok = got == want
    print(f"{'ok  ' if ok else 'FAIL'} {label}: got {got!r}, want {want!r}")
    return ok


def main(truth_path: Path) -> int:
    truth = json.loads(truth_path.read_text("utf-8"))
    results = [
        check("words: drawn vs LaTeX", score.words("E = mc²"), score.words("E = mc^{2}")),
        check("words: Greek", score.words("A = π r²"), score.words("A = \\pi r^{2}")),
        check("words: subscripts", score.words("x₁ + x2"), score.words("x_{1} + x_{2}")),
        check("words: \\cdot dropped", score.words("F = m \\cdot a"), ["F", "m", "a"]),
    ]

    perfect = score.score_text(truth, text_output(truth))
    e = perfect["word_edits"]
    results += [
        check("text perfect: edits", (e.subs, e.dels, e.ins), (0, 0, 0)),
        check("text perfect: CER", perfect["cer"], 0.0),
        check("text perfect: looping pages", perfect["looping_pages"], 0),
        check("text perfect: inserted words", perfect["inserted_words"], 0),
    ]

    # Known errors: page 1 loses its first paragraph's first word, changes one word and gains one;
    # page 2's footer line appears three times in a row; page 12 is missing.
    broken = copy.deepcopy(truth)
    p1 = next(b for b in broken["pages"][0]["blocks"] if b["kind"] == "paragraph")
    first, *rest = p1["text"].split(" ")
    p1["text"] = " ".join(rest).replace("seven", "eleven", 1).replace("mill.", "mill. banana", 1)
    footer = broken["pages"][1]["blocks"][-1]
    footer_words = len(score.words(footer["text"]))
    footer["text"] = "\n".join([footer["text"]] * 3)
    page12_words = len(score.words(score.page_text(broken["pages"][11])))
    broken["pages"].pop(11)
    result = score.score_text(truth, text_output(broken))
    e = result["word_edits"]
    score.print_text(result)
    results += [
        check("text errors: subs", e.subs, 1),
        check("text errors: dels (1 word + page 12)", e.dels, 1 + page12_words),
        check("text errors: ins (1 word + 2 footer repeats)", e.ins, 3),
        check("text errors: looping pages", result["looping_pages"], 1),
        check("text errors: page 12 missing", result["pages"][11]["missing"], True),
        check("text errors: WER", result["wer"], (5 + page12_words) / result["words"]),
        check(
            "text errors: inserted words (eleven, banana, 2 footer repeats)",
            result["inserted_words"],
            2 + 2 * footer_words,
        ),
        check(
            "text errors: inserted rate",
            result["inserted_rate"],
            (2 + 2 * footer_words) / result["out_words"],
        ),
        check("text errors: page 12 WER", result["pages"][11]["wer"], "100.00%"),
        check("text errors: page 12 CER", result["pages"][11]["cer"], "100.00%"),
        check("text errors: page 3 CER", result["pages"][2]["cer"], "0.00%"),
    ]
    results.append(
        check(
            "text errors: CER",
            result["cer"],
            (
                sum(
                    score.align(
                        score.chars(score.page_text(t)), score.chars(score.page_text(b))
                    ).total
                    for t, b in zip(truth["pages"][:11], broken["pages"], strict=True)
                )
                + len(score.chars(score.page_text(truth["pages"][11])))
            )
            / sum(len(score.chars(score.page_text(t))) for t in truth["pages"]),
        )
    )

    # Moved words aren't inserted: page 3's last two paragraphs swap places in the text.
    moved = copy.deepcopy(truth)
    paras = [b for b in moved["pages"][2]["blocks"] if b["kind"] == "paragraph"]
    paras[-1]["text"], paras[-2]["text"] = paras[-2]["text"], paras[-1]["text"]
    r_moved = score.score_text(truth, text_output(moved))
    results += [
        check("text moved: alignment insertions", r_moved["word_edits"].ins > 0, True),
        check("text moved: inserted words", r_moved["inserted_words"], 0),
    ]

    # A loop inside one paragraph line: a sentence repeated three times within one block.
    looped = copy.deepcopy(truth)
    para = next(b for b in looped["pages"][0]["blocks"] if b["kind"] == "paragraph")
    para["text"] += " the mill turned and turned" * 3
    r_loop = score.score_text(truth, text_output(looped))
    results.append(check("text loop in a paragraph: looping pages", r_loop["looping_pages"], 1))

    # A page marker repeated: page 1 appears twice, and a page the truth doesn't have.
    page1 = score.page_text(truth["pages"][0])
    doubled = text_output(truth) + "\n\n--- Page 1 ---\n" + page1 + "\n\n--- Page 99 ---\nnew words"
    r_dup = score.score_text(truth, doubled)
    results += [
        check(
            "text duplicate page: inserted words",
            r_dup["inserted_words"],
            len(score.words(page1)) + 2,
        ),
        check("text duplicate page: extra pages", r_dup["extra_pages"], [99]),
    ]

    perfect_json = score.score_json(truth, json_output(truth))
    results += [
        check(f"json perfect: {key}", perfect_json[key][0], perfect_json[key][1])
        for key in ("reading_order", "headings", "table_cells", "footnote_words", "equations")
    ]
    results.append(check("json perfect: footnotes in body", perfect_json["footnotes_in_body"], 0))

    # Known errors: page 3's last two paragraphs swap places; page 1's heading drops a level;
    # one table cell is wrong; page 5's footnote is merged into its last left-column paragraph
    # (no footnote block left); one equation comes out as a paragraph; page 4 is truncated.
    out = json_output(copy.deepcopy(truth))
    pages = out["pages"]
    paras = [b for b in pages[2]["blocks"] if b["kind"] == "paragraph"]
    paras[-1]["order"], paras[-2]["order"] = paras[-2]["order"], paras[-1]["order"]
    next(b for b in pages[0]["blocks"] if b["kind"] == "heading")["level"] = 2
    next(b for b in pages[6]["blocks"] if b["kind"] == "table")["rows"][1][1] = "41"
    blocks5 = pages[4]["blocks"]
    note = next(b for b in blocks5 if b["kind"] == "footnote")
    target = [b for b in blocks5 if b["kind"] == "paragraph"][1]
    target["text"] += " " + note["text"]
    blocks5.remove(note)
    next(b for b in pages[8]["blocks"] if b["kind"] == "equation")["kind"] = "paragraph"
    next(b for b in pages[8]["blocks"] if b["kind"] == "paragraph")["kind"] = "equation"
    pages[3]["truncated"] = True
    pages[5]["decode_error"] = True
    r = score.score_json(truth, out)
    score.print_json(r)
    foot_words = r["footnote_words"][1]
    results += [
        check("json errors: reading order", r["reading_order"], (3, 4)),
        check("json errors: headings by kind", r["headings"], (14, 14)),
        check("json errors: heading levels", r["heading_levels"], (13, 14)),
        check("json errors: table cells", r["table_cells"], (39, 40)),
        check(
            "json errors: footnote words",
            r["footnote_words"],
            (foot_words - len(score.words(note["text"])), foot_words),
        ),
        check("json errors: footnotes in body", r["footnotes_in_body"], 1),
        check("json errors: equations", r["equations"], (5, 6)),
        check("json errors: truncated pages", r["truncated_pages"], 1),
        check("json errors: undecodable pages", r["decode_error_pages"], 1),
    ]

    # Two truth footnotes with the same words share one output footnote: each word counts once.
    note = {"page": 1, "order": 0, "kind": "footnote", "text": "1 Same note.", "level": None}
    mini_truth = {"pages": [{"number": 1, "layout": "one-column", "blocks": [note, note]}]}
    mini_out = {"pages": [{"number": 1, "blocks": [note]}]}
    results.append(
        check(
            "json footnotes: one pool per page",
            score.score_json(mini_truth, mini_out)["footnote_words"],
            (3, 6),
        )
    )
    print(f"\n{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
