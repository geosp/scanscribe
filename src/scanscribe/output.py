"""The output text and where it goes."""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import stat
from pathlib import Path

from scanscribe.engine import UsageError
from scanscribe.results import Block, DocumentResult, PageResult


def format_pages(pages: list[list[str]]) -> str:
    """Join pages in the prototype's format (R3).

    Each page is `--- Page N ---` and a newline, then its lines joined by newlines; pages are
    joined by one blank line.
    """
    return "\n\n".join(
        f"--- Page {number} ---\n" + "\n".join(lines) for number, lines in enumerate(pages, 1)
    )


SCHEMA_VERSION = 1
"""The JSON format's version, frozen in phase 01 (docling plan notes.md#d2)."""

_HTML_HEAD = (
    '<!DOCTYPE html>\n<html>\n<head>\n<meta charset="utf-8">\n'
    '<meta name="generator" content="scanscribe">\n</head>\n<body>'
)


def _text(result: DocumentResult) -> str:
    return format_pages(
        [
            [line for block in page.blocks if block.text for line in block.text.split("\n")]
            for page in result.pages
        ]
    )


def _markdown(result: DocumentResult) -> str:
    parts = []
    for page in result.pages:
        parts.append(f"<!-- page {page.number} -->")
        if page.markdown:
            parts.append(page.markdown)
    return "\n\n".join(parts) + "\n"


def _html(result: DocumentResult) -> str:
    parts = [_HTML_HEAD]
    for page in result.pages:
        parts.append(f'<section data-page="{page.number}">')
        if page.html:
            parts.append(page.html)
        parts.append("</section>")
    parts.append("</body>\n</html>\n")
    return "\n".join(parts)


def _block_json(page: PageResult, block: Block) -> dict[str, object]:
    box = block.bbox
    return {
        "page": page.number,
        "order": block.order,
        "kind": block.kind,
        "text": block.text,
        "level": block.level,
        "rows": [list(row) for row in block.rows] if block.rows is not None else None,
        "bbox": [box.left, box.top, box.right, box.bottom] if box is not None else None,
    }


def _json(result: DocumentResult) -> str:
    document = {
        "schema_version": SCHEMA_VERSION,
        "engine": result.engine,
        "model_revision": result.model_revision,
        "pages": [
            {
                "number": page.number,
                "truncated": page.truncated,
                "decode_error": page.decode_error,
                "blocks": [_block_json(page, block) for block in page.blocks],
            }
            for page in result.pages
        ],
    }
    return json.dumps(document, ensure_ascii=False, indent=1) + "\n"


_WRITERS = {"text": _text, "markdown": _markdown, "json": _json, "html": _html}

FORMATS = tuple(_WRITERS)
"""The formats `export_document` writes (docling plan D3, R5), in `--format`'s order."""

SUFFIXES = {"text": ".txt", "markdown": ".md", "json": ".json", "html": ".html"}
"""The default output's suffix for each format (docling plan R6)."""


def export_document(result: DocumentResult, format: str = "text") -> str:
    """Write a document engine's result in one format (docling plan D3, R7, R8).

    - `text`: `format_pages` over each page's block texts in reading order, page headers and
      footers included, one line per line of text; a block without text adds nothing.
    - `markdown`: each page's engine-rendered Markdown after a `<!-- page N -->` line.
    - `html`: one document, each page's engine-rendered HTML in a `<section data-page="N">`.
    - `json`: schema version 1; every block carries its page number and reading order.

    A page with no blocks, or no rendered Markdown or HTML (truncated, undecodable, or from an
    engine that renders none), keeps its page marker, empty: nothing is invented. Experimental (D9).
    """
    if format not in FORMATS:
        raise UsageError(f"unknown format {format!r}; choose from: {', '.join(FORMATS)}")
    return _WRITERS[format](result)


def default_output_path(input_path: Path, suffix: str = ".txt") -> Path:
    """The output used when `-o` isn't given (R6, D5; docling plan R6).

    A folder's output is the sibling `<folder name><suffix>`, keeping any dots in the name; a
    file's output is the file with its suffix replaced by `suffix`.
    """
    resolved = input_path.resolve()
    if resolved.is_dir():
        return resolved.parent / (resolved.name + suffix)
    return input_path.with_suffix(suffix)


_TEMP_ATTEMPTS = 100


def write_atomic(path: Path, text: str) -> None:
    """Replace `path` with `text` in UTF-8, or leave it untouched if anything fails (D6).

    The text goes to a temp file `.<name>.<random>.tmp` in the same directory, which gets the old
    file's mode (or the umask default) and is renamed onto `path` with `os.replace`. Any failure,
    including Ctrl-C, deletes the temp file; a failed delete never hides the original error.
    """
    try:
        old_mode: int | None = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        old_mode = None
    # O_EXCL with mode 0666 lets the kernel apply the umask, so the process umask never changes.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    temp_name: Path | None = None
    try:
        for _ in range(_TEMP_ATTEMPTS):
            # Named before it is created, so a Ctrl-C right after creation still removes it.
            temp_name = path.parent / f".{path.name}.{secrets.token_hex(4)}.tmp"
            try:
                fd = os.open(temp_name, flags, 0o666)
                break
            except FileExistsError:
                temp_name = None
        else:
            raise FileExistsError(f"no free temp file name next to {path}")
        with os.fdopen(fd, "wb") as temp:
            temp.write(text.encode("utf-8"))
            temp.flush()
            os.fsync(temp.fileno())
        if old_mode is not None:
            os.chmod(temp_name, old_mode)
        os.replace(temp_name, path)
    except BaseException:
        if temp_name is not None:
            with contextlib.suppress(OSError):
                os.unlink(temp_name)
        raise
