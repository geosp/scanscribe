"""The engine interfaces and scanscribe's error types.

The CLI talks to an engine only through `OcrEngine` (Paddle) or `DocumentEngine` (Docling), so
tests pass fake engines and never import an engine's packages (ADR-0001, plan D1).
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable, Sequence
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from scanscribe.results import PageResult

PageImage = NDArray[np.uint8]
"""An RGB image as a height × width × 3 array of bytes."""


class OcrEngine(Protocol):
    """Turns one RGB slice into its text lines, top to bottom."""

    def recognize(self, image: PageImage) -> list[str]: ...


class DocumentEngine(Protocol):
    """Reads whole pages into structured results, a batch at a time (plan D1, D6).

    `read_pages` takes up to `batch_size` numbered RGB pages and returns one `PageResult` per
    page, in the order given. `name` and `model_revision` identify the engine in a
    `DocumentResult`. Experimental until the README calls Docling supported (D9).
    """

    name: str
    model_revision: str
    batch_size: int

    def read_pages(self, pages: Sequence[tuple[int, PageImage]]) -> list[PageResult]: ...


EngineFactory = Callable[[str, "str | None"], OcrEngine]
"""Builds an engine from `(lang, device)`; `device` is None when `--device` isn't given."""


class ScanscribeError(Exception):
    """Base class for errors scanscribe reports itself."""


class UsageError(ScanscribeError):
    """A problem with the arguments or paths, found before any page is read (exit 2)."""


class InputError(ScanscribeError):
    """A problem with the input's content, the output write or the engine (exit 1)."""


class EngineMissingError(InputError):
    """The selected engine's packages aren't installed (R14; docling plan R3)."""


ENGINE_MISSING_MESSAGE = (
    "the OCR engine is not installed; install one build: "
    "`uv sync --extra gpu` (NVIDIA GPU) or `uv sync --extra cpu`"
)

_ENGINE_MODULES = frozenset({"paddle", "paddleocr"})

DOCLING_MISSING_MESSAGE = (
    "the Granite Docling engine is not installed; install it with `uv sync --extra docling` "
    "(NVIDIA GPU on Linux)"
)

_DOCLING_MODULES = frozenset({"torch", "torchvision", "transformers", "docling_core"})

DocumentEngineFactory = Callable[["str | None"], DocumentEngine]
"""Builds a document engine from `device`, None when `--device` isn't given (docling plan D1)."""


def _print_device(device: str) -> None:
    print(f"Using device: {device}", file=sys.stderr, flush=True)


def load_engine(
    lang: str, device: str | None, *, on_device: Callable[[str], None] | None = None
) -> OcrEngine:
    """Load the PaddleOCR engine, choose its device and report it (D2, R14, R15, R16).

    The device goes to `on_device` when given, else to stderr as `Using device: <device>`. It is
    reported before the engine is built, so it shows during a first-run model download.
    Paddle is imported here and only here, so the CLI and the tests never import it otherwise.
    """
    try:
        # import_module, not `from scanscribe import ...`: a stale package attribute would hide
        # a cleared module.
        adapter = importlib.import_module("scanscribe.paddle_engine")
    except ModuleNotFoundError as exc:
        if exc.name in _ENGINE_MODULES:
            raise EngineMissingError(ENGINE_MISSING_MESSAGE) from exc
        raise
    resolved: str = adapter.resolve_device(device)
    (on_device or _print_device)(resolved)
    engine: OcrEngine = adapter.PaddleOcrEngine(lang, resolved)
    return engine


def load_document_engine(
    device: str | None, *, on_device: Callable[[str], None] | None = None
) -> DocumentEngine:
    """Load the Granite Docling engine on a GPU and report its device (docling plan D1, D8).

    The device goes to `on_device` when given, else to stderr as `Using device: <device>`, as
    `load_engine` does. The Docling stack is imported here and only here (R9). Raises
    `EngineMissingError` without the `docling` extra (R3), and `InputError` without a usable
    CUDA GPU, before the model loads (R22), or for a model neither cached nor downloadable (R21).
    Experimental until the README calls Docling supported (D9).
    """
    try:
        adapter = importlib.import_module("scanscribe.docling_engine")
    except ModuleNotFoundError as exc:
        if (exc.name or "").split(".")[0] in _DOCLING_MODULES:
            raise EngineMissingError(DOCLING_MISSING_MESSAGE) from exc
        raise
    resolved: str = adapter.resolve_device(device)
    (on_device or _print_device)(resolved)
    engine: DocumentEngine = adapter.DoclingEngine(resolved)
    return engine
