"""Score an engine's output on one benchmark set against its truth.json (notes.md#benchmark-kit).

    uv run python docs/demos/2026-12-08-docling-check/score.py text <truth.json> <output.txt>
    uv run python docs/demos/2026-12-08-docling-check/score.py json <truth.json> <output.json>

Text mode reads page-marked text (`--- Page N ---`), from either engine, and measures per page and
for the whole set: WER, CER, the inserted-word rate (R14, R15, R19) and the longest run of one line
repeated in a row (R20). JSON mode reads the JSON export (schema_version 1, notes.md#d2) and
measures R16's structure scores. It prints counts and rates only, never text, so it is safe on
the local set.

Words are runs of letters or runs of digits, after Unicode NFKC (so `²` is `2`), with LaTeX Greek
letters read as their symbols and other LaTeX commands dropped. Case counts; punctuation and math
symbols don't. So LaTeX `mc^{2}`, a drawn `mc²` and plain `mc2` all give the words `mc 2`. CER is
measured on those words joined by single spaces. A page's truth text is its blocks' texts in
reading order. Every rate is for this one set; nothing is pooled across sets.
"""

from __future__ import annotations

import difflib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

WORD = re.compile(r"[^\W\d_]+|\d+")
GREEK = {
    "alpha": "α",
    "beta": "β",
    "gamma": "γ",
    "delta": "δ",
    "theta": "θ",
    "lambda": "λ",
    "mu": "μ",
    "pi": "π",
    "rho": "ρ",
    "sigma": "σ",
    "tau": "τ",
    "phi": "φ",
    "omega": "ω",
}
LATEX_GREEK = re.compile(r"\\(" + "|".join(GREEK) + r")(?![A-Za-z])")
LATEX_COMMAND = re.compile(r"\\[A-Za-z]+")
PAGE_MARK = re.compile(r"^--- Page (\d+) ---$", re.MULTILINE)


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text)
    text = LATEX_GREEK.sub(lambda m: GREEK[m.group(1)], text)
    return WORD.findall(LATEX_COMMAND.sub(" ", text))


def chars(text: str) -> str:
    return " ".join(words(text))


@dataclass
class Edits:
    """Word or character alignment counts: substitutions, deletions, insertions."""

    subs: int = 0
    dels: int = 0
    ins: int = 0

    @property
    def total(self) -> int:
        return self.subs + self.dels + self.ins


def align(truth: list[str] | str, found: list[str] | str) -> Edits:
    """Levenshtein alignment, keeping the edit types (S, D, I) of one minimal path."""
    n, m = len(truth), len(found)
    prev = [(j, 0, 0, j) for j in range(m + 1)]  # (cost, subs, dels, ins)
    for i in range(1, n + 1):
        cur = [(i, 0, i, 0)]
        for j in range(1, m + 1):
            if truth[i - 1] == found[j - 1]:
                best = prev[j - 1]
            else:
                c, s, d, k = prev[j - 1]
                best = (c + 1, s + 1, d, k)
            c, s, d, k = prev[j]
            if c + 1 < best[0]:
                best = (c + 1, s, d + 1, k)
            c, s, d, k = cur[j - 1]
            if c + 1 < best[0]:
                best = (c + 1, s, d, k + 1)
            cur.append(best)
        prev = cur
    _, s, d, k = prev[m]
    return Edits(s, d, k)


def longest_repeat(text: str) -> int:
    """The longest run of one non-empty line repeated in a row (1 when nothing repeats)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    best = run = 1 if lines else 0
    for before, line in zip(lines, lines[1:], strict=False):
        run = run + 1 if line == before else 1
        best = max(best, run)
    return best


def truth_pages(truth: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {page["number"]: page for page in truth["pages"]}


def page_text(page: dict[str, Any]) -> str:
    return "\n".join(block["text"] for block in page["blocks"])


def split_text_output(text: str) -> dict[int, str]:
    marks = list(PAGE_MARK.finditer(text))
    pages: dict[int, str] = {}
    for mark, after in zip(marks, [*marks[1:], None], strict=True):
        end = after.start() if after is not None else len(text)
        pages[int(mark.group(1))] = text[mark.end() : end].strip("\n")
    return pages


def rate(part: int, whole: int) -> str:
    return f"{part / whole:.2%}" if whole else "n/a"


def score_text(truth: dict[str, Any], output: str) -> dict[str, Any]:
    found = split_text_output(output)
    rows = []
    word_edits, char_edits = Edits(), Edits()
    truth_words = truth_chars = out_words = 0
    looping_pages = 0
    for number, page in sorted(truth_pages(truth).items()):
        expected = page_text(page)
        got = found.get(number, "")
        w = align(words(expected), words(got))
        c = align(chars(expected), chars(got))
        repeat = longest_repeat(got)
        rows.append(
            {
                "page": number,
                "words": len(words(expected)),
                "out_words": len(words(got)),
                "subs": w.subs,
                "dels": w.dels,
                "ins": w.ins,
                "wer": rate(w.total, len(words(expected))),
                "cer": rate(c.total, len(chars(expected))),
                "longest_repeat": repeat,
                "missing": number not in found,
            }
        )
        for name in ("subs", "dels", "ins"):
            setattr(word_edits, name, getattr(word_edits, name) + getattr(w, name))
            setattr(char_edits, name, getattr(char_edits, name) + getattr(c, name))
        truth_words += len(words(expected))
        truth_chars += len(chars(expected))
        out_words += len(words(got))
        looping_pages += repeat > 2
    return {
        "pages": rows,
        "words": truth_words,
        "out_words": out_words,
        "word_edits": word_edits,
        "wer": word_edits.total / truth_words if truth_words else 0.0,
        "cer": char_edits.total / truth_chars if truth_chars else 0.0,
        "inserted_rate": word_edits.ins / out_words if out_words else 0.0,
        "looping_pages": looping_pages,
        "extra_pages": sorted(set(found) - set(truth_pages(truth))),
    }


def similar(a: str, b: str) -> float:
    return difflib.SequenceMatcher(a=words(a), b=words(b), autojunk=False).ratio()


def best_match(text: str, blocks: list[dict[str, Any]]) -> dict[str, Any] | None:
    scored = [(similar(text, block["text"] or ""), block) for block in blocks]
    scored = [item for item in scored if item[0] >= 0.8]
    return max(scored, key=lambda item: item[0])[1] if scored else None


def cell(text: str) -> str:
    return " ".join(words(text))


def score_json(truth: dict[str, Any], output: dict[str, Any]) -> dict[str, Any]:
    out_pages = {page["number"]: page for page in output["pages"]}
    order_ok = order_pages = 0
    heading_ok = heading_level_ok = headings = 0
    cells_ok = cells = 0
    foot_found = foot_words = foot_inside = 0
    eq_ok = equations = 0
    for number, page in sorted(truth_pages(truth).items()):
        blocks = out_pages.get(number, {"blocks": []})["blocks"]
        expected = page["blocks"]

        if page["layout"].startswith("two-column"):
            order_pages += 1
            matches = [best_match(b["text"], blocks) for b in expected if b["kind"] == "paragraph"]
            orders = [m["order"] for m in matches if m is not None]
            order_ok += (
                None not in matches and orders == sorted(orders) and len(set(orders)) == len(orders)
            )

        for b in expected:
            if b["kind"] == "heading":
                headings += 1
                m = best_match(b["text"], blocks)
                is_heading = m is not None and m["kind"] == "heading"
                heading_ok += is_heading
                heading_level_ok += is_heading and m is not None and m["level"] == b["level"]

        for b in expected:
            if b["kind"] != "table":
                continue
            want = [[cell(c) for c in row] for row in b["rows"]]
            size = sum(len(row) for row in want)
            cells += size
            best = 0
            for t in (x for x in blocks if x["kind"] == "table" and x["rows"]):
                got = [[cell(c) for c in row] for row in t["rows"]]
                hits = sum(
                    1
                    for r, row in enumerate(want)
                    for c, value in enumerate(row)
                    if r < len(got) and c < len(got[r]) and got[r][c] == value
                )
                best = max(best, hits)
            cells_ok += best

        out_foot = [w for x in blocks if x["kind"] == "footnote" for w in words(x["text"])]
        body = [x for x in blocks if x["kind"] in ("paragraph", "list_item")]
        for b in expected:
            if b["kind"] != "footnote":
                continue
            want_words = words(b["text"])
            foot_words += len(want_words)
            pool = list(out_foot)
            for w in want_words:
                if w in pool:
                    pool.remove(w)
                    foot_found += 1
            for x in body:
                have = words(x["text"])
                inside = sum(1 for w in want_words if w in have)
                if len(have) > len(want_words) and inside >= 0.8 * len(want_words):
                    foot_inside += 1
                    break

        want_eq = sum(1 for b in expected if b["kind"] == "equation")
        equations += want_eq
        eq_ok += min(want_eq, sum(1 for x in blocks if x["kind"] == "equation"))

    return {
        "reading_order": (order_ok, order_pages),
        "headings": (heading_ok, headings),
        "heading_levels": (heading_level_ok, headings),
        "table_cells": (cells_ok, cells),
        "footnote_words": (foot_found, foot_words),
        "footnotes_in_body": foot_inside,
        "equations": (eq_ok, equations),
        "truncated_pages": sum(1 for p in output["pages"] if p.get("truncated")),
    }


def print_text(result: dict[str, Any]) -> None:
    print(
        "| Page | Words | Output words | Sub | Del | Ins | WER | CER | Longest repeat | Missing |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in result["pages"]:
        print(
            f"| {r['page']} | {r['words']} | {r['out_words']} | {r['subs']} | {r['dels']} | "
            f"{r['ins']} | {r['wer']} | {r['cer']} | {r['longest_repeat']} | {r['missing']} |"
        )
    e = result["word_edits"]
    print(
        f"\nSet: {result['words']} words; WER {result['wer']:.2%} (S {e.subs}, D {e.dels}, "
        f"I {e.ins}); CER {result['cer']:.2%}; inserted words {e.ins} of {result['out_words']} "
        f"output words ({result['inserted_rate']:.2%}); pages with a line repeated more than "
        f"twice: {result['looping_pages']}; extra output pages: {result['extra_pages'] or 'none'}"
    )


def print_json(result: dict[str, Any]) -> None:
    print("| Measure (R16) | Correct | Of | Rate |")
    print("| --- | --- | --- | --- |")
    for key, label in (
        ("reading_order", "Two-column pages in reading order"),
        ("headings", "Headings as heading blocks"),
        ("table_cells", "Table cells right"),
        ("footnote_words", "Footnote words in footnote blocks"),
        ("equations", "Equations as equation blocks"),
    ):
        ok, total = result[key]
        print(f"| {label} | {ok} | {total} | {rate(ok, total)} |")
    levels_ok, levels = result["heading_levels"]
    print(
        f"\nHeadings also at the truth's level (not scored): {levels_ok} of {levels}; "
        f"footnotes merged into a body block: {result['footnotes_in_body']}; "
        f"truncated pages: {result['truncated_pages']}"
    )


def main(mode: str, truth_path: Path, output_path: Path) -> int:
    truth = json.loads(truth_path.read_text("utf-8"))
    if mode == "text":
        print_text(score_text(truth, output_path.read_text("utf-8")))
    elif mode == "json":
        print_json(score_json(truth, json.loads(output_path.read_text("utf-8"))))
    else:
        print(f"unknown mode {mode!r}: use text or json", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])))
