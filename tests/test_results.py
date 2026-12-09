"""The typed result model (plan D2) and the `DocumentEngine` protocol (D1)."""

from __future__ import annotations

import dataclasses
import subprocess
import sys

import pytest

from scanscribe.results import BBox, Block, DocumentResult, PageResult


def test_block_defaults_leave_unknown_structure_empty() -> None:
    block = Block(kind="paragraph", text="Plain words.", order=0)
    assert (block.level, block.rows, block.bbox) == (None, None, None)


def test_page_defaults_are_unflagged_and_unrendered() -> None:
    page = PageResult(number=3)
    assert page.blocks == ()
    assert (page.truncated, page.decode_error) == (False, False)
    assert (page.markdown, page.html) == (None, None)


def test_a_full_document_holds_its_pages_in_order() -> None:
    table = Block(
        kind="table",
        text="a b\nc d",
        order=1,
        rows=(("a", "b"), ("c", "d")),
        bbox=BBox(0.1, 0.2, 0.9, 0.5),
    )
    heading = Block(kind="heading", text="Title", order=0, level=1)
    pages = (PageResult(1, (heading, table)), PageResult(2, truncated=True))
    result = DocumentResult(engine="docling", model_revision="abc", pages=pages)
    assert [p.number for p in result.pages] == [1, 2]
    assert result.pages[0].blocks[1].rows == (("a", "b"), ("c", "d"))


@pytest.mark.parametrize(
    ("value", "field"),
    [
        (BBox(0, 0, 1, 1), "left"),
        (Block(kind="paragraph", text="x", order=0), "text"),
        (PageResult(1), "truncated"),
        (DocumentResult("docling", "abc", ()), "pages"),
    ],
)
def test_results_are_immutable(value: object, field: str) -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


@pytest.mark.parametrize("first", ["scanscribe.results", "scanscribe.engine", "scanscribe"])
def test_modules_import_without_a_cycle(first: str) -> None:
    """Each module imports first in a fresh interpreter, so no import order hides a cycle."""
    done = subprocess.run(
        [sys.executable, "-c", f"import {first}; import scanscribe.results, scanscribe.engine"],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
