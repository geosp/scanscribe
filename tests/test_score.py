"""The benchmark scorer reads `export_document`'s output unchanged (docling plan phase 03, 1.4).

The fake export is the self-made set's own truth, turned into scanscribe's result types and
exported, so a perfect score shows `score.py` reads every field it needs from the real JSON and
text formats.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from scanscribe.output import export_document
from scanscribe.results import BBox, Block, DocumentResult, PageResult

KIT = Path(__file__).resolve().parents[1] / "docs" / "demos" / "2026-12-08-docling-check"


@pytest.fixture(scope="module")
def score() -> Iterator[ModuleType]:
    """`score.py` from the benchmark kit, registered while loaded: its dataclass needs that."""
    name = "scanscribe_benchmark_score"
    spec = importlib.util.spec_from_file_location(name, KIT / "score.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        del sys.modules[name]


@pytest.fixture(scope="module")
def truth() -> dict[str, Any]:
    return json.loads((KIT / "set" / "truth.json").read_text("utf-8"))


def block(data: dict[str, Any]) -> Block:
    rows = tuple(tuple(row) for row in data["rows"]) if data["rows"] is not None else None
    bbox = BBox(*data["bbox"]) if data["bbox"] is not None else None
    return Block(data["kind"], data["text"], data["order"], data["level"], rows, bbox)


def fake_result(truth: dict[str, Any], truncated: int, undecodable: int) -> DocumentResult:
    pages = tuple(
        PageResult(
            page["number"],
            # An undecodable page has no blocks, as the engine leaves it (R23).
            () if page["number"] == undecodable else tuple(block(b) for b in page["blocks"]),
            truncated=page["number"] == truncated,
            decode_error=page["number"] == undecodable,
        )
        for page in truth["pages"]
    )
    return DocumentResult("docling", "fake-revision", pages)


def test_score_reads_the_json_export_unchanged(score: ModuleType, truth: dict[str, Any]) -> None:
    exported = json.loads(export_document(fake_result(truth, 0, 0), "json"))
    result = score.score_json(truth, exported)
    for key in ("reading_order", "headings", "table_cells", "footnote_words", "equations"):
        correct, total = result[key]
        assert correct == total, key
    assert result["headings"][1] > 0
    assert result["table_cells"][1] > 0
    assert (result["truncated_pages"], result["decode_error_pages"]) == (0, 0)


def test_score_counts_the_exports_flagged_pages(score: ModuleType, truth: dict[str, Any]) -> None:
    exported = json.loads(export_document(fake_result(truth, 2, 3), "json"))
    assert exported["pages"][2]["blocks"] == []
    result = score.score_json(truth, exported)
    assert (result["truncated_pages"], result["decode_error_pages"]) == (1, 1)


def test_score_reads_the_text_export_unchanged(score: ModuleType, truth: dict[str, Any]) -> None:
    result = score.score_text(truth, export_document(fake_result(truth, 0, 0), "text"))
    assert (result["wer"], result["cer"], result["inserted_words"]) == (0.0, 0.0, 0)
    assert result["extra_pages"] == []
    assert not any(row["missing"] for row in result["pages"])
