"""Real-model checks for the Docling engine (docling plan R11, R12; phase 02 task 5.1).

Skipped unless `SCANSCRIBE_MODEL_TESTS=1`. They need the `docling` extra, an NVIDIA GPU and the
model in the Hugging Face cache, and run on two self-made benchmark pages, never book material.
CI never sets the variable, so it never installs or imports the model stack.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from conftest import assert_no_invented_structure

pytestmark = [
    pytest.mark.model,
    pytest.mark.skipif(
        os.environ.get("SCANSCRIBE_MODEL_TESTS") != "1",
        reason="set SCANSCRIBE_MODEL_TESTS=1 with the docling extra, a GPU and the cached model",
    ),
]

SET = Path(__file__).resolve().parents[1] / "docs" / "demos" / "2026-12-08-docling-check" / "set"
PAGES = ("page01.png", "page03.png")  # one-column English; two-column English


def words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+|\d+", text)


@pytest.fixture(scope="module")
def engine() -> Iterator[Any]:
    from scanscribe import load_document_engine

    yield load_document_engine(None, on_device=lambda _device: None)


@pytest.fixture
def two_pages(tmp_path: Path) -> Path:
    folder = tmp_path / "pages"
    folder.mkdir()
    for name in PAGES:
        shutil.copy(SET / name, folder / name)
    return folder


def truth_words() -> list[list[str]]:
    truth = json.loads((SET / "truth.json").read_text("utf-8"))
    by_file = {page["file"]: page for page in truth["pages"]}
    return [words(" ".join(b["text"] for b in by_file[name]["blocks"])) for name in PAGES]


def test_two_pages_read_as_text(engine: Any, two_pages: Path) -> None:
    from scanscribe import export_document, extract

    result = extract(two_pages, engine)
    assert [(p.number, p.truncated, p.decode_error) for p in result.pages] == [
        (1, False, False),
        (2, False, False),
    ]
    text = export_document(result, "text")
    assert text.startswith("--- Page 1 ---\n")
    for page_text, expected in zip(text.split("--- Page ")[1:], truth_words(), strict=True):
        found = set(words(page_text))
        missing = [w for w in expected if w not in found]
        assert len(missing) <= 0.02 * len(expected), missing


def test_a_page_cut_at_the_cap_is_flagged_and_the_run_goes_on(
    engine: Any, two_pages: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import scanscribe.docling_engine as adapter
    from scanscribe import extract

    monkeypatch.setattr(adapter, "TOKEN_CAP", 24)
    result = extract(two_pages, engine)
    assert [p.number for p in result.pages] == [1, 2]
    assert all(p.truncated and not p.decode_error for p in result.pages)


def test_a_short_page_batched_with_a_capped_page_keeps_its_text(
    engine: Any, two_pages: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D6, R11: both pages in one batch, with the cap between their lengths."""
    import numpy as np
    from PIL import Image

    import scanscribe.docling_engine as adapter

    images = [Image.open(path).convert("RGB") for path in sorted(two_pages.iterdir())]
    full = engine._generate(images, False)
    counts = [count for _text, count in full]
    assert counts[0] != counts[1], counts
    short = counts.index(min(counts))
    monkeypatch.setattr(adapter, "TOKEN_CAP", (counts[0] + counts[1]) // 2)
    monkeypatch.setattr(engine, "_fine_route", lambda _image: False)
    results = engine.read_pages([(n, np.asarray(image)) for n, image in enumerate(images, 1)])
    assert len(results) == 2
    assert results[1 - short].truncated
    assert (results[short].truncated, results[short].decode_error) == (False, False)
    decoded = adapter.decode(full[short][0])
    assert decoded is not None
    assert results[short].blocks == decoded.blocks


PARAGRAPHS_ONLY = """<doclang>
  <text>First paragraph, with *an italic title* inside.</text>
  <text>Second paragraph.</text>
</doclang>"""
"""A hand-written DocLang page with paragraphs only, no locations (R8)."""


def test_real_docling_core_adds_no_structure_to_a_paragraphs_only_page() -> None:
    """R8 with the real docling-core: decode and render through the adapter, then export.

    Needs no GPU; it is here because only the model tests may import the Docling stack (R9).
    """
    import scanscribe.docling_engine as adapter
    from scanscribe import export_document
    from scanscribe.results import DocumentResult, PageResult

    decoded = adapter.decode(PARAGRAPHS_ONLY)
    assert decoded is not None
    assert [(b.kind, b.level, b.rows, b.bbox) for b in decoded.blocks] == [
        ("paragraph", None, None, None)
    ] * 2
    page = PageResult(1, decoded.blocks, markdown=decoded.markdown, html=decoded.html)
    result = DocumentResult("docling", adapter.REVISION, (page,))
    markdown = export_document(result, "markdown")
    html = export_document(result, "html")
    assert "Second paragraph." in markdown
    assert "<p>Second paragraph.</p>" in html
    assert_no_invented_structure(markdown, html)


HEADER_AND_FOOTER = """<doclang>
  <page_header>Running head</page_header>
  <text>A paragraph between them.</text>
  <page_footer>42</page_footer>
</doclang>"""
"""A hand-written DocLang page with a page header and footer around one paragraph (D2)."""


def test_real_docling_core_renders_page_headers_and_footers() -> None:
    """D2: Markdown and HTML cover page headers and footers, as the blocks do (impl review F137)."""
    import scanscribe.docling_engine as adapter

    decoded = adapter.decode(HEADER_AND_FOOTER)
    assert decoded is not None
    assert [b.kind for b in decoded.blocks] == ["page_header", "paragraph", "page_footer"]
    assert decoded.markdown is not None and decoded.html is not None
    for text in ("Running head", "A paragraph between them.", "42"):
        assert text in decoded.markdown
        assert f"<p>{text}</p>" in decoded.html


def test_the_cli_runs_offline_with_the_cached_model(two_pages: Path, tmp_path: Path) -> None:
    """R12: no network once the model is cached; `unshare -rn` cuts the network."""
    if not shutil.which("unshare"):
        pytest.skip("needs unshare to run with the network cut")
    script = Path(sys.executable).with_name("scanscribe")
    out = tmp_path / "out.txt"
    command = ["unshare", "-rn", str(script), str(two_pages), "-o", str(out), "--engine", "docling"]
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
    done = subprocess.run(command, capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 0, done.stderr[-2000:]
    assert done.stdout == ""
    assert out.read_text("utf-8").count("--- Page ") == 2
