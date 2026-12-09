"""The library API: OCR an input with an engine the caller already has.

Nothing here prints or writes files, so a server can call it while stdout carries its own
protocol. The engine may still log: PaddleOCR logs to stderr.
"""

from __future__ import annotations

import os
from collections.abc import Callable

from scanscribe.engine import DocumentEngine, OcrEngine, PageImage, UsageError
from scanscribe.output import format_pages
from scanscribe.pages import PageSource, open_source, split_columns
from scanscribe.results import DocumentResult, PageResult

ProgressCallback = Callable[[int, int], None]
"""Called as `on_page(page_number, total_pages)` once per page, after the page is read and
before it is recognized. Raise from it to stop the run; the exception reaches the caller.
With a `DocumentEngine` it is called as each page joins a batch, so a stop waits for at most the
batch being read (docling plan D6)."""


def ocr_source(
    source: PageSource, engine: OcrEngine, on_page: ProgressCallback | None = None
) -> list[list[str]]:
    """Recognize every page of an opened source and return each page's lines, in order.

    Each page is cut into `source.columns` strips, read left to right, so the split always
    matches the width the source was checked against.
    """
    total = len(source)
    pages: list[list[str]] = []
    for number, image in enumerate(source.images(), 1):
        if on_page is not None:
            on_page(number, total)
        lines: list[str] = []
        for column in split_columns(image, source.columns):
            lines.extend(engine.recognize(column))
        pages.append(lines)
    return pages


def transcribe(
    path: str | os.PathLike[str],
    engine: OcrEngine,
    *,
    dpi: int = 200,
    columns: int = 1,
    on_page: ProgressCallback | None = None,
) -> str:
    """OCR a PDF or a folder of page images and return its page-marked text.

    The defaults match the `scanscribe` command's. Raises `UsageError` for bad arguments or a
    missing input and `InputError` for a page that can't be read, both before any OCR. The
    source is closed however the run ends.
    """
    with open_source(path, dpi, columns) as source:
        return format_pages(ocr_source(source, engine, on_page))


def _read_batch(engine: DocumentEngine, batch: list[tuple[int, PageImage]]) -> list[PageResult]:
    """One `read_pages` call, checked: one result per page, in the order given (D1)."""
    results = engine.read_pages(batch)
    asked = [number for number, _image in batch]
    got = [result.number for result in results]
    if got != asked:
        raise RuntimeError(f"document engine {engine.name!r} returned pages {got} for {asked}")
    return results


def extract_source(
    source: PageSource, engine: DocumentEngine, *, on_page: ProgressCallback | None = None
) -> DocumentResult:
    """Read every page of an opened source with a document engine, in batches (docling plan D3).

    Consecutive pages are gathered into runs of `engine.batch_size`, calling `on_page` as each
    page joins; each run then goes to `engine.read_pages`, which must return one result per page,
    in order. An exception from either stops the run and reaches the caller, and no later batch
    is read; closing the source is the caller's (`extract` and the CLI use `with`). Pages are
    never cut into columns, so the source must be opened with `columns=1`. Experimental (D9).
    """
    if source.columns != 1:
        raise UsageError(f"a document engine reads whole pages; got columns {source.columns}")
    if engine.batch_size < 1:
        raise ValueError(f"a document engine's batch_size must be at least 1: {engine.batch_size}")
    total = len(source)
    pages: list[PageResult] = []
    batch: list[tuple[int, PageImage]] = []
    for number, image in enumerate(source.images(), 1):
        if on_page is not None:
            on_page(number, total)
        batch.append((number, image))
        if len(batch) == engine.batch_size:
            pages.extend(_read_batch(engine, batch))
            batch = []
    if batch:
        pages.extend(_read_batch(engine, batch))
    return DocumentResult(engine.name, engine.model_revision, tuple(pages))


def extract(
    path: str | os.PathLike[str],
    engine: DocumentEngine,
    *,
    dpi: int = 200,
    on_page: ProgressCallback | None = None,
) -> DocumentResult:
    """Read a PDF or a folder of page images with a document engine (docling plan D3).

    The source is opened check-first, as `transcribe` opens it: `UsageError` for bad arguments
    or a missing input and `InputError` for a page that can't be read, both before any page is
    read by the engine. The source is closed however the run ends. Experimental (D9).
    """
    with open_source(path, dpi, 1) as source:
        return extract_source(source, engine, on_page=on_page)
