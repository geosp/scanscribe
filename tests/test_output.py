"""Output format, default output path and the atomic write (R3, R6, D6)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import assert_no_invented_structure

from scanscribe.engine import UsageError
from scanscribe.output import (
    FORMATS,
    SUFFIXES,
    default_output_path,
    export_document,
    format_pages,
    write_atomic,
)
from scanscribe.results import BBox, Block, DocumentResult, PageResult

# --- Format (R3) -------------------------------------------------------------------------


def test_format_matches_the_prototype() -> None:
    assert format_pages([["a", "b"], []]) == "--- Page 1 ---\na\nb\n\n--- Page 2 ---\n"


def test_single_page() -> None:
    assert format_pages([["only line"]]) == "--- Page 1 ---\nonly line"


def test_empty_last_page() -> None:
    assert format_pages([["a"], ["b"], []]) == (
        "--- Page 1 ---\na\n\n--- Page 2 ---\nb\n\n--- Page 3 ---\n"
    )


def test_empty_middle_page_is_followed_by_two_blank_lines() -> None:
    assert format_pages([["a"], [], ["a"]]) == (
        "--- Page 1 ---\na\n\n--- Page 2 ---\n\n\n--- Page 3 ---\na"
    )


# --- Default output path (R6, D5) ----------------------------------------------------------


def test_pdf_output_replaces_only_the_last_suffix(tmp_path: Path) -> None:
    pdf = tmp_path / "scans" / "book.v2.pdf"
    pdf.parent.mkdir()
    pdf.write_bytes(b"%PDF")
    assert default_output_path(pdf) == tmp_path / "scans" / "book.v2.txt"


def test_folder_output_keeps_dots_in_the_folder_name(tmp_path: Path) -> None:
    folder = tmp_path / "scans" / "Vol.2"
    folder.mkdir(parents=True)
    assert default_output_path(folder) == (tmp_path / "scans" / "Vol.2.txt").resolve()


def test_dot_inside_a_folder_names_that_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "scans" / "ch1"
    folder.mkdir(parents=True)
    monkeypatch.chdir(folder)
    assert default_output_path(Path(".")) == (tmp_path / "scans" / "ch1.txt").resolve()


def test_trailing_slash_is_ignored(tmp_path: Path) -> None:
    folder = tmp_path / "scans" / "Vol.2"
    folder.mkdir(parents=True)
    assert default_output_path(Path(f"{folder}/")) == (tmp_path / "scans" / "Vol.2.txt").resolve()


def test_the_default_suffix_follows_the_format(tmp_path: Path) -> None:
    pdf = tmp_path / "book.v2.pdf"
    pdf.write_bytes(b"%PDF")
    folder = tmp_path / "Vol.2"
    folder.mkdir()
    assert default_output_path(pdf, ".json") == tmp_path / "book.v2.json"
    assert default_output_path(folder, ".md") == (tmp_path / "Vol.2.md").resolve()


# --- Atomic write (D6, R12, R20) -----------------------------------------------------------


def temp_files(directory: Path) -> list[str]:
    return [p.name for p in directory.iterdir() if p.name.endswith(".tmp")]


def test_interrupt_right_after_the_temp_file_is_created_removes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "out.txt"
    output.write_text("old", encoding="utf-8")
    real_open = os.open

    def open_then_interrupt(path: Any, flags: int, mode: int = 0o777, **kw: Any) -> int:
        fd = real_open(path, flags, mode, **kw)
        if str(path).endswith(".tmp"):
            os.close(fd)
            raise KeyboardInterrupt
        return fd

    monkeypatch.setattr(os, "open", open_then_interrupt)
    with pytest.raises(KeyboardInterrupt):
        write_atomic(output, "new")
    assert temp_files(tmp_path) == []
    assert output.read_text(encoding="utf-8") == "old"


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file modes")
def test_new_file_gets_the_umask_default_without_changing_the_umask(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old_umask = os.umask(0o027)
    try:

        def no_umask(mask: int) -> int:
            raise AssertionError("write_atomic must not change the process umask")

        monkeypatch.setattr(os, "umask", no_umask)
        write_atomic(tmp_path / "out.txt", "text")
    finally:
        monkeypatch.undo()
        os.umask(old_umask)
    assert (tmp_path / "out.txt").stat().st_mode & 0o777 == 0o640


def test_failed_cleanup_keeps_the_original_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_replace(src: object, dst: object) -> None:
        raise OSError(28, "No space left on device")

    def fail_unlink(path: object) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(os, "replace", fail_replace)
    monkeypatch.setattr(os, "unlink", fail_unlink)
    with pytest.raises(OSError, match="No space left on device"):
        write_atomic(tmp_path / "out.txt", "text")


# --- export_document (docling plan D3) ----------------------------------------------------


def _document() -> DocumentResult:
    header = Block(kind="page_header", text="Chapter 1", order=0)
    heading = Block(kind="heading", text="Title", order=1, level=1, bbox=BBox(0.1, 0.2, 0.9, 0.3))
    table = Block(kind="table", text="a b\nc d", order=2, rows=(("a", "b"), ("c", "d")))
    picture = Block(kind="picture", text="", order=3)
    footer = Block(kind="page_footer", text="7", order=4)
    return DocumentResult(
        engine="docling",
        model_revision="abc",
        pages=(
            PageResult(
                1,
                (header, heading, table, picture, footer),
                markdown="Chapter 1\n\n# Title\n\n| a | b |\n|---|---|\n| c | d |\n\n7",
                html="<div class='page'>\n<h1>Title</h1>\n</div>",
            ),
            PageResult(2, truncated=True),
            PageResult(
                3,
                (Block(kind="paragraph", text="Last words.", order=0),),
                markdown="Last words.",
                html="<div class='page'>\n<p>Last words.</p>\n</div>",
            ),
        ),
    )


def test_export_text_is_page_marked_block_text_in_reading_order() -> None:
    assert export_document(_document(), "text") == (
        "--- Page 1 ---\nChapter 1\nTitle\na b\nc d\n7\n\n"
        "--- Page 2 ---\n\n\n"
        "--- Page 3 ---\nLast words."
    )


def test_export_text_is_the_default_and_reuses_format_pages() -> None:
    lines = [["Chapter 1", "Title", "a b", "c d", "7"], [], ["Last words."]]
    assert export_document(_document()) == format_pages(lines)


def test_export_markdown_marks_each_page_and_keeps_the_engines_markdown() -> None:
    assert export_document(_document(), "markdown") == (
        "<!-- page 1 -->\n\n"
        "Chapter 1\n\n# Title\n\n| a | b |\n|---|---|\n| c | d |\n\n7\n\n"
        "<!-- page 2 -->\n\n"
        "<!-- page 3 -->\n\n"
        "Last words.\n"
    )


def test_export_html_wraps_each_page_in_a_numbered_section() -> None:
    assert export_document(_document(), "html") == (
        '<!DOCTYPE html>\n<html>\n<head>\n<meta charset="utf-8">\n'
        '<meta name="generator" content="scanscribe">\n</head>\n<body>\n'
        "<section data-page=\"1\">\n<div class='page'>\n<h1>Title</h1>\n</div>\n</section>\n"
        '<section data-page="2">\n</section>\n'
        "<section data-page=\"3\">\n<div class='page'>\n<p>Last words.</p>\n</div>\n</section>\n"
        "</body>\n</html>\n"
    )


def test_export_json_follows_schema_version_1() -> None:
    text = export_document(_document(), "json")
    assert text.endswith("}\n")
    document = json.loads(text)
    assert {k: document[k] for k in ("schema_version", "engine", "model_revision")} == {
        "schema_version": 1,
        "engine": "docling",
        "model_revision": "abc",
    }
    first, truncated, last = document["pages"]
    assert (first["number"], first["truncated"], first["decode_error"]) == (1, False, False)
    assert (truncated["number"], truncated["truncated"], truncated["blocks"]) == (2, True, [])
    assert first["blocks"][1] == {
        "page": 1,
        "order": 1,
        "kind": "heading",
        "text": "Title",
        "level": 1,
        "rows": None,
        "bbox": [0.1, 0.2, 0.9, 0.3],
    }
    assert first["blocks"][2]["rows"] == [["a", "b"], ["c", "d"]]
    assert last["blocks"] == [
        {
            "page": 3,
            "order": 0,
            "kind": "paragraph",
            "text": "Last words.",
            "level": None,
            "rows": None,
            "bbox": None,
        }
    ]


def test_export_json_keeps_text_unescaped() -> None:
    page = PageResult(1, (Block(kind="paragraph", text="Señor «quote»", order=0),))
    text = export_document(DocumentResult("docling", "abc", (page,)), "json")
    assert "Señor «quote»" in text


def test_a_page_without_rendered_output_keeps_only_its_marker() -> None:
    """A decode error, or an engine that renders no Markdown or HTML, adds nothing (R8)."""
    pages = (
        PageResult(1, decode_error=True),
        PageResult(2, (Block(kind="paragraph", text="Text only.", order=0),)),
    )
    result = DocumentResult("docling", "abc", pages)
    assert export_document(result, "markdown") == "<!-- page 1 -->\n\n<!-- page 2 -->\n"
    html = export_document(result, "html")
    assert '<section data-page="1">\n</section>\n<section data-page="2">\n</section>' in html


def test_a_paragraphs_only_page_gains_no_structure() -> None:
    """R8: no heading, table or box appears that the engine didn't give."""
    blocks = (
        Block(kind="paragraph", text="First *Title* here.", order=0),
        Block(kind="paragraph", text="Second.", order=1),
    )
    page = PageResult(
        1,
        blocks,
        markdown="First *Title* here.\n\nSecond.",
        html="<div class='page'>\n<p>First *Title* here.</p>\n<p>Second.</p>\n</div>",
    )
    result = DocumentResult("docling", "abc", (page,))
    markdown = export_document(result, "markdown")
    assert_no_invented_structure(markdown, export_document(result, "html"))
    for block in json.loads(export_document(result, "json"))["pages"][0]["blocks"]:
        assert (block["kind"], block["level"], block["rows"], block["bbox"]) == (
            "paragraph",
            None,
            None,
            None,
        )


def test_every_format_has_a_writer_and_a_suffix() -> None:
    """One list of formats: `--format`, the writers and the suffixes can't drift (F138)."""
    assert FORMATS == ("text", "markdown", "json", "html")
    assert set(SUFFIXES) == set(FORMATS)


def test_export_rejects_an_unknown_format() -> None:
    with pytest.raises(UsageError, match="unknown format"):
        export_document(_document(), "pdf")
