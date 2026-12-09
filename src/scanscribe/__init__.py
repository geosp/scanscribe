"""scanscribe: OCR scanned PDFs and folders of page images into page-marked text.

The names in `__all__` are the public library API and follow semantic versioning, except the
Docling names in `EXPERIMENTAL`, which may change in a minor version until the README calls
Docling supported (docling plan D9). Everything else is internal. Importing this package never
imports an engine: `load_engine` imports Paddle and `load_document_engine` the Docling stack, when
called.
"""

from scanscribe.api import ProgressCallback, extract, extract_source, ocr_source, transcribe
from scanscribe.engine import (
    DocumentEngine,
    DocumentEngineFactory,
    EngineFactory,
    EngineMissingError,
    InputError,
    OcrEngine,
    PageImage,
    ScanscribeError,
    UsageError,
    load_document_engine,
    load_engine,
)
from scanscribe.output import export_document, format_pages
from scanscribe.pages import IMAGE_EXTENSIONS, PageSource, open_source
from scanscribe.results import BBox, Block, BlockKind, DocumentResult, PageResult

__version__ = "0.2.0"

EXPERIMENTAL = frozenset(
    {
        "BBox",
        "Block",
        "BlockKind",
        "DocumentEngine",
        "DocumentEngineFactory",
        "DocumentResult",
        "PageResult",
        "export_document",
        "extract",
        "extract_source",
        "load_document_engine",
    }
)
"""Public names outside the semver promise until Docling is supported (docling plan D9)."""

__all__ = [
    "IMAGE_EXTENSIONS",
    "BBox",
    "Block",
    "BlockKind",
    "DocumentEngine",
    "DocumentEngineFactory",
    "DocumentResult",
    "EngineFactory",
    "EngineMissingError",
    "InputError",
    "OcrEngine",
    "PageImage",
    "PageResult",
    "PageSource",
    "ProgressCallback",
    "ScanscribeError",
    "UsageError",
    "export_document",
    "extract",
    "extract_source",
    "format_pages",
    "load_document_engine",
    "load_engine",
    "ocr_source",
    "open_source",
    "transcribe",
]
