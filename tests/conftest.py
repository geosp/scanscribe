"""Shared test doubles and fixture builders.

Every fixture is generated in `tmp_path`: no image or PDF is committed (D9). Pages are solid
colors, and `FakeEngine` names the palette color nearest to each slice's center pixel, so order
tests need no real OCR.
"""

from __future__ import annotations

import contextlib
import enum
import os
import random
import re
import sys
import types
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pypdfium2 as pdfium
import pytest
from numpy.typing import NDArray
from PIL import Image

import scanscribe
from scanscribe import cli
from scanscribe.engine import PageImage
from scanscribe.results import Block, PageResult

pytest_plugins = ["pytester"]

PALETTE: dict[str, tuple[int, int, int]] = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "yellow": (255, 255, 0),
}


def nearest_color(pixel: Sequence[int]) -> str:
    """Return the name of the palette color nearest to an RGB pixel."""
    r, g, b = (int(c) for c in pixel[:3])
    return min(
        PALETTE,
        key=lambda name: sum((a - c) ** 2 for a, c in zip(PALETTE[name], (r, g, b), strict=True)),
    )


@dataclass
class FakeEngine:
    """An `OcrEngine` that reads colors instead of text.

    `fail_on_call` makes the Nth `recognize` call (1-based) raise `error`.
    """

    lang: str = "en"
    device: str | None = None
    fail_on_call: int | None = None
    error: BaseException = field(default_factory=lambda: RuntimeError("engine failed"))
    shapes: list[tuple[int, ...]] = field(default_factory=list)

    def recognize(self, image: NDArray[np.uint8]) -> list[str]:
        self.shapes.append(image.shape)
        if self.fail_on_call is not None and len(self.shapes) == self.fail_on_call:
            raise self.error
        height, width = image.shape[:2]
        return [nearest_color(image[height // 2, width // 2])]


@dataclass
class FakeFactory:
    """An `EngineFactory` that records its calls and hands out one `FakeEngine`."""

    engine: FakeEngine = field(default_factory=FakeEngine)
    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def __call__(self, lang: str, device: str | None) -> FakeEngine:
        self.calls.append((lang, device))
        self.engine.lang = lang
        self.engine.device = device
        return self.engine


def page_image(
    colors: Sequence[str], width: int = 60, height: int = 40, mode: str = "RGB"
) -> Image.Image:
    """A page split into len(colors) vertical slices, using the same edges as R4."""
    n = len(colors)
    array = np.zeros((height, width, 3), dtype=np.uint8)
    for i, name in enumerate(colors):
        left, right = round(i * width / n), round((i + 1) * width / n)
        array[:, left:right] = PALETTE[name]
    image = Image.fromarray(array, "RGB")
    return image if mode == "RGB" else image.convert(mode)


class Fixtures:
    """Builds input files and folders under one temporary directory."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def image_folder(
        self,
        name: str,
        pages: dict[str, Sequence[str]],
        width: int = 60,
        height: int = 40,
    ) -> Path:
        """A folder holding one image per file name, each with the given slice colors."""
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        for file_name, colors in pages.items():
            image = page_image(colors, width, height)
            if file_name.lower().endswith((".jpg", ".jpeg")):
                image.save(folder / file_name, quality=95)
            else:
                image.save(folder / file_name)
        return folder

    def pdf(
        self,
        name: str,
        pages: Sequence[Sequence[str]],
        width: int = 72,
        height: int = 72,
    ) -> Path:
        """A PDF with one page per entry, written at 72 DPI so 1 px is 1 point."""
        images = [page_image(colors, width, height) for colors in pages]
        path = self.root / name
        images[0].save(path, "PDF", save_all=True, append_images=images[1:], resolution=72.0)
        return path

    def red_pdf(self, name: str = "red.pdf") -> Path:
        return self.pdf(name, [["red"]])

    def zero_page_pdf(self, name: str = "empty.pdf") -> Path:
        path = self.root / name
        document = pdfium.PdfDocument.new()
        try:
            document.save(path)
        finally:
            document.close()
        return path

    def notes_dat(self, name: str = "notes.dat") -> Path:
        path = self.root / name
        path.write_text("These are plain-text notes, not a PDF.\n", encoding="utf-8")
        return path

    def corrupt_image(self, folder: Path, name: str = "corrupt.png") -> Path:
        path = folder / name
        path.write_bytes(random.Random(0).randbytes(256))
        return path

    def truncated_png(self, folder: Path, name: str = "truncated.png") -> Path:
        """A valid PNG cut to its first 60 bytes: `open` accepts it, decoding fails."""
        path = folder / name
        page_image(["red", "blue"]).save(path)
        path.write_bytes(path.read_bytes()[:60])
        return path

    def truncated_jpeg(self, folder: Path, name: str = "truncated.jpg") -> Path:
        """A noisy JPEG cut to half its length: `open` accepts it, decoding fails."""
        path = folder / name
        noise = np.random.default_rng(0).integers(0, 256, (64, 64, 3), dtype=np.uint8)
        Image.fromarray(noise, "RGB").save(path, quality=95)
        data = path.read_bytes()
        path.write_bytes(data[: len(data) // 2])
        return path


@pytest.fixture
def fx(tmp_path: Path) -> Fixtures:
    return Fixtures(tmp_path)


@pytest.fixture
def factory() -> FakeFactory:
    return FakeFactory()


@pytest.fixture
def make_factory() -> Callable[..., FakeFactory]:
    """Builds a `FakeFactory` whose engine takes `FakeEngine`'s keyword arguments."""

    def make(**engine_kwargs: object) -> FakeFactory:
        return FakeFactory(engine=FakeEngine(**engine_kwargs))

    return make


@pytest.fixture
def pages_never_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fails the run if it reads any page: usage errors come first (R10; docling plan R5)."""

    def fail(*args: object) -> None:
        raise AssertionError("a page was read before the usage error")

    monkeypatch.setattr(cli, "open_source", fail)


# --- No invented structure (docling plan R8) ---------------------------------------------

_MARKDOWN_STRUCTURE = re.compile(r"^\s*(#|\||=+\s*$|-{3,}\s*$|[-*+]\s|\d+\.\s)", re.MULTILINE)
"""A Markdown line that opens a heading, table, setext underline, rule or list item."""
_HTML_STRUCTURE = re.compile(r"<(h[1-6]|table|thead|tbody|tr|th|td|ul|ol|li|img|figure|pre)\b")


def assert_no_invented_structure(markdown: str, html: str) -> None:
    """Neither rendering has a heading, table, list, picture or code block (R8)."""
    assert _MARKDOWN_STRUCTURE.search(markdown) is None, markdown
    assert _HTML_STRUCTURE.search(html) is None, html


# --- Fake Docling engine (docling plan, phase 02) ------------------------------------------


@dataclass
class FakeDocumentEngine:
    """A `DocumentEngine` that reads colors instead of text, a batch at a time.

    By default each page becomes one paragraph block naming the palette color nearest to its
    center pixel, as `FakeEngine` does, with that name as its Markdown and as an HTML `<p>`.
    `blocks` scripts a page's blocks by page number, without Markdown or HTML;
    `truncate` and `decode_errors` flag pages (R11, R23); `fail_on_batch` makes the Nth
    `read_pages` call (1-based) raise `error`. `batches` records the page numbers of each call.
    """

    name: str = "docling-fake"
    model_revision: str = "fake-revision"
    batch_size: int = 4
    blocks: dict[int, list[Block]] = field(default_factory=dict)
    truncate: set[int] = field(default_factory=set)
    decode_errors: set[int] = field(default_factory=set)
    fail_on_batch: int | None = None
    error: BaseException = field(default_factory=lambda: RuntimeError("engine failed"))
    batches: list[list[int]] = field(default_factory=list)

    def read_pages(self, pages: Sequence[tuple[int, PageImage]]) -> list[PageResult]:
        assert 0 < len(pages) <= self.batch_size, f"batch of {len(pages)} pages"
        self.batches.append([number for number, _image in pages])
        if self.fail_on_batch is not None and len(self.batches) == self.fail_on_batch:
            raise self.error
        results = []
        for number, image in pages:
            markdown = html = None
            if number in self.truncate or number in self.decode_errors:
                blocks: tuple[Block, ...] = ()
            elif number in self.blocks:
                blocks = tuple(self.blocks[number])
            else:
                height, width = image.shape[:2]
                color = nearest_color(image[height // 2, width // 2])
                blocks = (Block(kind="paragraph", text=color, order=0),)
                markdown, html = color, f"<p>{color}</p>"
            results.append(
                PageResult(
                    number=number,
                    blocks=blocks,
                    truncated=number in self.truncate,
                    decode_error=number in self.decode_errors,
                    markdown=markdown,
                    html=html,
                )
            )
        return results


@dataclass
class FakeDocumentFactory:
    """A document engine factory that records its calls; each call is one engine built."""

    engine: FakeDocumentEngine = field(default_factory=FakeDocumentEngine)
    calls: list[str | None] = field(default_factory=list)

    def __call__(self, device: str | None) -> FakeDocumentEngine:
        self.calls.append(device)
        return self.engine


@pytest.fixture
def doc_factory() -> FakeDocumentFactory:
    return FakeDocumentFactory()


@pytest.fixture
def make_doc_factory() -> Callable[..., FakeDocumentFactory]:
    """Builds a `FakeDocumentFactory` whose engine takes `FakeDocumentEngine`'s arguments."""

    def make(**engine_kwargs: object) -> FakeDocumentFactory:
        return FakeDocumentFactory(engine=FakeDocumentEngine(**engine_kwargs))

    return make


# --- Fake Paddle modules (phase 02) --------------------------------------------------------


@dataclass
class FakePaddle:
    """Controls and records the fake `paddle` and `paddleocr` modules."""

    cuda: bool = True
    gpus: int = 1
    results: list[dict[str, object]] = field(default_factory=lambda: [{"rec_texts": ["fake line"]}])
    chatter: bool = False
    """When True, the fake PaddleOCR prints to stdout while built and in `predict`."""
    created: list[dict[str, object]] = field(default_factory=list)
    inputs: list[NDArray[np.uint8]] = field(default_factory=list)


def _forget_adapter(name: str = "paddle_engine") -> None:
    """Drop `scanscribe.<name>` from `sys.modules` and the package, so the next import is fresh."""
    sys.modules.pop(f"scanscribe.{name}", None)
    if hasattr(scanscribe, name):
        delattr(scanscribe, name)


@pytest.fixture
def fake_paddle(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakePaddle]:
    """Installs fake `paddle` and `paddleocr` modules and a fresh adapter import.

    The adapter is forgotten before and after each test, from `sys.modules` and from the package
    attribute, so no test sees a module bound to another test's fakes.
    """
    state = FakePaddle()

    paddle = types.ModuleType("paddle")
    paddle.device = types.SimpleNamespace(
        is_compiled_with_cuda=lambda: state.cuda,
        cuda=types.SimpleNamespace(device_count=lambda: state.gpus),
    )

    class FakePaddleOCR:
        def __init__(self, **kwargs: object) -> None:
            if state.chatter:
                print("Creating model: fake")
            state.created.append(kwargs)

        def predict(self, image: NDArray[np.uint8]) -> list[dict[str, object]]:
            if state.chatter:
                print("predicting")
            state.inputs.append(image)
            return state.results

    paddleocr = types.ModuleType("paddleocr")
    paddleocr.PaddleOCR = FakePaddleOCR

    _forget_adapter()
    monkeypatch.setitem(sys.modules, "paddle", paddle)
    monkeypatch.setitem(sys.modules, "paddleocr", paddleocr)
    yield state
    _forget_adapter()


@pytest.fixture
def no_paddle(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Makes `import paddle` and `import paddleocr` fail, whatever is installed (R14)."""
    _forget_adapter()
    monkeypatch.setitem(sys.modules, "paddle", None)
    monkeypatch.setitem(sys.modules, "paddleocr", None)
    yield
    _forget_adapter()


# --- Fake Docling modules (docling plan, phase 02) ------------------------------------------

EOS, PAD, BAD, UTT = 99, 98, 50, 97
"""Fake token ids: end of text, padding, output the decoder rejects, a second stop token."""
DOCLING_COLORS = list(PALETTE)


@dataclass
class FakeDocling:
    """Controls and records the fake torch, torchvision, transformers and docling-core modules.

    The fake model "reads" a page by the palette color at its center (as `FakeEngine` does) and
    emits token ids that the fake tokenizer decodes to `DOC:<color>`; any other token left in a
    row decodes as junk the deserializer rejects. Like Transformers' `generate`, it pads a row
    that stopped early after its stop token, with `filler`.
    """

    cuda: bool = True
    gpus: int = 1
    fine: set[str] = field(default_factory=set)
    """Colors the density router sends to the fine route."""
    loop: set[str] = field(default_factory=set)
    """Colors whose generation never stops before the cap; their cut-off output won't decode."""
    loop_decodes: set[str] = field(default_factory=set)
    """Looping colors whose cut-off output still decodes."""
    bad: set[str] = field(default_factory=set)
    """Colors whose output the decoder rejects with ValueError."""
    crash: set[str] = field(default_factory=set)
    """Colors whose decoded document raises KeyError while its items are read."""
    render_fail: set[str] = field(default_factory=set)
    """Colors whose decoded document raises ValueError while rendered as Markdown."""
    no_body: set[str] = field(default_factory=set)
    body_attributes: set[str] = field(default_factory=set)
    """Colors whose rendered HTML opens the body with attributes, `<body class='doc'>`."""
    """Colors whose rendered HTML has no `<body>`."""
    tokenizer_pad: int | None = PAD
    """The tokenizer's `pad_token_id`."""
    filler: int = PAD
    """What `generate` pads a row that stopped early with (the generation config's pad)."""
    stop: int = EOS
    """The token rows stop on; the generation config lists both EOS and UTT as stop tokens."""
    missing_model: bool = False
    """`from_pretrained` fails as Transformers does for a model neither cached nor downloadable."""
    load_error: BaseException | None = None
    """Any other error `from_pretrained` raises."""
    chatter: bool = False
    loads: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    moved_to: list[str] = field(default_factory=list)
    generated: list[tuple[list[str], bool, int]] = field(default_factory=list)
    """(colors, fine route, max_new_tokens) for each generate call."""


class _Inputs(dict[str, Any]):
    def to(self, device: str, dtype: object = None) -> _Inputs:
        return self


def _module(name: str, **attrs: object) -> types.ModuleType:
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


class FakeContentLayer(enum.StrEnum):
    """docling-core's `ContentLayer`, with every member the installed version has."""

    BODY = "body"
    FURNITURE = "furniture"
    BACKGROUND = "background"
    INVISIBLE = "invisible"
    NOTES = "notes"


def _docling_modules(state: FakeDocling) -> dict[str, types.ModuleType]:
    torch = _module(
        "torch",
        bfloat16="bfloat16",
        cuda=types.SimpleNamespace(
            is_available=lambda: state.cuda, device_count=lambda: state.gpus if state.cuda else 0
        ),
        inference_mode=contextlib.nullcontext,
    )

    class Tokenizer:
        eos_token_id = EOS
        padding_side = "right"

        @property
        def pad_token_id(self) -> int | None:
            return state.tokenizer_pad

    class Processor:
        tokenizer = Tokenizer()

        def apply_chat_template(
            self,
            conversations: list[Any],
            *,
            add_generation_prompt: bool,
            tokenize: bool,
            return_dict: bool,
            return_tensors: str,
            processor_kwargs: dict[str, Any],
        ) -> _Inputs:
            # No **kwargs: Transformers 5 warns on every call about a processor argument
            # passed loose instead of in processor_kwargs, so here it is a TypeError.
            assert processor_kwargs["padding"] is True
            colors = []
            for conversation in conversations:
                image = conversation[0]["content"][0]["image"]
                array = np.asarray(image)
                colors.append(nearest_color(array[array.shape[0] // 2, array.shape[1] // 2]))
            prompt = np.full((len(colors), 3), 7)
            return _Inputs(
                input_ids=prompt,
                pixel_values=colors,
                pixel_attention_mask=None,
                fine=processor_kwargs["fine_route"],
            )

        def decode(self, tokens: list[int], skip_special_tokens: bool) -> str:
            if not tokens:
                return ""
            if tokens[0] == BAD:
                return "BAD"
            first = tokens[0]
            junk = "".join(f"<{t}>" for t in tokens if t != first)
            return "DOC:" + DOCLING_COLORS[first - 10] + junk

    class Model:
        generation_config = types.SimpleNamespace(eos_token_id=[EOS, UTT])

        def __init__(self) -> None:
            self.model = types.SimpleNamespace(predict_fine_route=self._route)

        def _route(self, colors: list[str], _mask: object) -> list[bool]:
            return [color in state.fine for color in colors]

        def to(self, device: str) -> Model:
            state.moved_to.append(device)
            return self

        def eval(self) -> Model:
            return self

        def generate(
            self,
            *,
            input_ids: NDArray[Any],
            pixel_values: list[str],
            max_new_tokens: int,
            **kw: Any,
        ) -> NDArray[Any]:
            if state.chatter:
                print("generating")
            state.generated.append((list(pixel_values), kw["fine"], max_new_tokens))
            rows = []
            for color in pixel_values:
                if color in state.loop:
                    rows.append([10 + DOCLING_COLORS.index(color)] * max_new_tokens)
                elif color in state.bad:
                    rows.append([BAD, state.stop])
                else:
                    rows.append([10 + DOCLING_COLORS.index(color), state.stop])
            width = max(len(row) for row in rows)
            padded = [row + [state.filler] * (width - len(row)) for row in rows]
            return np.concatenate([input_ids, np.array(padded)], axis=1)

    def from_pretrained(kind: str, factory: Any) -> Any:
        def load(name: str, **kwargs: Any) -> Any:
            if state.chatter:
                print(f"loading {kind}")
            if state.load_error is not None:
                raise state.load_error
            if state.missing_model:
                # Transformers wraps huggingface_hub's LocalEntryNotFoundError, an errno-less
                # FileNotFoundError, in an errno-less OSError.
                raise OSError("We couldn't connect to 'https://huggingface.co'") from (
                    FileNotFoundError("Cannot find the requested files in the disk cache")
                )
            state.loads.append((kind, {"name": name, **kwargs}))
            return factory()

        return load

    transformers = _module(
        "transformers",
        AutoProcessor=types.SimpleNamespace(
            from_pretrained=from_pretrained("processor", Processor)
        ),
        AutoModelForImageTextToText=types.SimpleNamespace(
            from_pretrained=from_pretrained("model", Model)
        ),
    )

    def item(label: str, text: str, **extra: Any) -> Any:
        return types.SimpleNamespace(label=f"DocItemLabel.{label.upper()}", text=text, **extra)

    class Doc:
        def __init__(self, color: str) -> None:
            self.color = color
            self.pages = {
                1: types.SimpleNamespace(size=types.SimpleNamespace(width=200, height=100))
            }

        def iterate_items(
            self, included_content_layers: set[FakeContentLayer]
        ) -> Iterator[tuple[Any, int]]:
            assert included_content_layers == {FakeContentLayer.BODY, FakeContentLayer.FURNITURE}
            if self.color in state.crash:
                raise KeyError("page_no")
            if self.color == "blue":
                box = types.SimpleNamespace(l=20, t=90, r=180, b=70, coord_origin="BOTTOMLEFT")
                box.to_top_left_origin = lambda page_height: types.SimpleNamespace(
                    l=20, t=page_height - 90, r=180, b=page_height - 70, coord_origin="TOPLEFT"
                )
                prov = [types.SimpleNamespace(page_no=1, bbox=box)]
                yield item("section_header", "Blue heading", level=1, prov=prov), 1
            if self.color == "green":
                grid = [
                    [types.SimpleNamespace(text=t) for t in row] for row in (["a", "b"], ["c", "d"])
                ]
                yield item("table", "", data=types.SimpleNamespace(grid=grid), prov=[]), 1
            yield item("code", "x = 1", prov=[]), 1
            yield item("picture", "", prov=[]), 1
            yield item("text", self.color, prov=[]), 1

        def export_to_markdown(self, included_content_layers: set[FakeContentLayer]) -> str:
            assert included_content_layers == {FakeContentLayer.BODY, FakeContentLayer.FURNITURE}
            if self.color in state.render_fail:
                raise ValueError("cannot render")
            return f"x = 1\n\n<!-- image -->\n\n{self.color}"

        def export_to_html(self, included_content_layers: set[FakeContentLayer]) -> str:
            # docling-core 2.110.0 renders a whole document; the adapter keeps the body.
            assert included_content_layers == {FakeContentLayer.BODY, FakeContentLayer.FURNITURE}
            page = f"<div class='page'>\n<p>{self.color}</p>\n</div>"
            if self.color in state.no_body:
                return page
            head = "<!DOCTYPE html>\n<html>\n<head>\n<style>body { margin: 0 }</style>\n</head>"
            body = "<body class='doc'>" if self.color in state.body_attributes else "<body>"
            return f"{head}\n{body}\n{page}\n</body>\n</html>"

    class Deserializer:
        def deserialize_str(self, text: str) -> Doc:
            color = text[4:]
            cut_off = color in state.loop and color not in state.loop_decodes
            if not text.startswith("DOC:") or color not in PALETTE or color in state.bad or cut_off:
                raise ValueError("Invalid DocLang XML")
            return Doc(color)

    return {
        "torch": torch,
        "torchvision": _module("torchvision"),
        "transformers": transformers,
        "docling_core": _module("docling_core"),
        "docling_core.transforms": _module("docling_core.transforms"),
        "docling_core.transforms.deserializer": _module("docling_core.transforms.deserializer"),
        "docling_core.transforms.deserializer.doclang": _module(
            "docling_core.transforms.deserializer.doclang", DocLangDocDeserializer=Deserializer
        ),
        "docling_core.types": _module("docling_core.types"),
        "docling_core.types.doc": _module("docling_core.types.doc", ContentLayer=FakeContentLayer),
        "docling_core.types.doc.base": _module(
            "docling_core.types.doc.base",
            CoordOrigin=types.SimpleNamespace(BOTTOMLEFT="BOTTOMLEFT"),
        ),
    }


@pytest.fixture
def fake_docling(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeDocling]:
    """Installs fake Docling-stack modules and a fresh `scanscribe.docling_engine` import.

    As with `fake_paddle`, the adapter is forgotten before and after each test.
    """
    state = FakeDocling()
    _forget_adapter("docling_engine")
    for name, module in _docling_modules(state).items():
        monkeypatch.setitem(sys.modules, name, module)
    yield state
    _forget_adapter("docling_engine")


@pytest.fixture
def no_docling(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Makes the Docling stack fail to import, whatever is installed (docling plan R3)."""
    _forget_adapter("docling_engine")
    for name in ("torch", "torchvision", "transformers", "docling_core"):
        monkeypatch.setitem(sys.modules, name, None)
    yield
    _forget_adapter("docling_engine")


# --- A spy on closing a PDF source -------------------------------------------------------------


@pytest.fixture
def closed_sources(monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """Records each `PdfSource.close` call, which still closes the source."""
    from scanscribe import pages

    closed: list[bool] = []
    original_close = pages.PdfSource.close

    def close(self: pages.PdfSource) -> None:
        closed.append(True)
        original_close(self)

    monkeypatch.setattr(pages.PdfSource, "close", close)
    return closed


# --- No real engine packages (R13; docling plan R9) -----------------------------------------------


ENGINE_PACKAGES = ("paddle", "paddleocr", "torch", "torchvision", "transformers", "docling_core")
"""Packages only an engine adapter may import, and only when it loads (R13; docling plan R9)."""

DOCLING_PACKAGES = ("torch", "torchvision", "transformers", "docling_core")
"""The packages the model tests may import (docling plan R9)."""


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the run if any test imported a real engine package (R13; docling plan R9).

    Fakes are removed after each test, so anything left in `sys.modules` is real. This sets the
    exit status instead of asserting, which pytest would report as an internal error.
    """
    checked = ENGINE_PACKAGES
    if os.environ.get("SCANSCRIBE_MODEL_TESTS") == "1":
        # The real-model tests import the Docling stack on purpose (tests/test_model.py).
        checked = tuple(name for name in ENGINE_PACKAGES if name not in DOCLING_PACKAGES)
    leaked = sorted(name for name in checked if sys.modules.get(name) is not None)
    if leaked:
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        message = f"R13: the test run imported the real {', '.join(leaked)}"
        if reporter is not None:
            reporter.write_line(message, red=True)
        else:
            print(message, file=sys.stderr)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
