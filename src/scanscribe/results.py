"""The typed results of a structured engine (plan D2, notes.md#d2).

They live in the base install and import nothing from any engine, so callers never depend on
Docling's own types. Fields an engine can't fill stay `None`; nothing here invents structure (R8).
These names are experimental until the README calls Docling supported (D9).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

BlockKind = Literal[
    "heading",
    "paragraph",
    "list_item",
    "table",
    "equation",
    "caption",
    "footnote",
    "page_header",
    "page_footer",
    "picture",
]
"""What a block is on its page."""


@dataclass(frozen=True)
class BBox:
    """A page-relative box, as fractions of the page's width and height from its top left."""

    left: float
    top: float
    right: float
    bottom: float


@dataclass(frozen=True)
class Block:
    """One page element, in reading order.

    `text` is plain text, LaTeX for equations, and a table's cells row by row, one row per line.
    `level` is the heading level exactly as the engine gives it; `rows` holds a table's cells.
    A block holds no page number: the `PageResult` it sits in gives it (R7).
    """

    kind: BlockKind
    text: str
    order: int
    level: int | None = None
    rows: tuple[tuple[str, ...], ...] | None = None
    bbox: BBox | None = None


@dataclass(frozen=True)
class PageResult:
    """One source page as the engine read it.

    `truncated` means generation hit the token cap (D6, R11); `decode_error` means the output
    stayed under the cap but couldn't be decoded (R23). Either way the page may have no blocks.
    `markdown` and `html` are this page rendered by the engine, or `None` when it can't.
    """

    number: int
    blocks: tuple[Block, ...] = ()
    truncated: bool = False
    decode_error: bool = False
    markdown: str | None = None
    html: str | None = None


@dataclass(frozen=True)
class DocumentResult:
    """A whole input: the engine's name, its pinned model revision and every page, in order."""

    engine: str
    model_revision: str
    pages: tuple[PageResult, ...]
