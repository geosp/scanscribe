"""The Granite Docling adapter, with fake torch, transformers and docling-core modules.

The fake model "reads" a page by the palette color at its center (as `FakeEngine` does) and
emits token ids that the fake tokenizer decodes to `DOC:<color>`. What it does per color is
scripted: decode normally, loop until the token cap, or emit output the decoder rejects.
"""

from __future__ import annotations

import contextlib
import sys
import types
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pytest
from conftest import PALETTE, nearest_color, page_image
from numpy.typing import NDArray

import scanscribe
from scanscribe.engine import InputError
from scanscribe.results import BBox

EOS, PAD, BAD = 99, 98, 50
COLORS = list(PALETTE)


@dataclass
class FakeDocling:
    """Controls and records the fake model stack."""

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
    missing_model: bool = False
    chatter: bool = False
    loads: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    moved_to: list[str] = field(default_factory=list)
    generated: list[tuple[list[str], bool, int]] = field(default_factory=list)
    """(colors, fine route, max_new_tokens) for each generate call."""


class Inputs(dict[str, Any]):
    def to(self, device: str, dtype: object = None) -> Inputs:
        return self


def _module(name: str, **attrs: object) -> types.ModuleType:
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


def _forget_adapter() -> None:
    sys.modules.pop("scanscribe.docling_engine", None)
    if hasattr(scanscribe, "docling_engine"):
        delattr(scanscribe, "docling_engine")


@pytest.fixture
def fake_docling(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeDocling]:
    state = FakeDocling()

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
        pad_token_id = PAD
        padding_side = "right"

    class Processor:
        tokenizer = Tokenizer()

        def apply_chat_template(
            self, conversations: list[Any], *, processor_kwargs: dict[str, Any], **_: Any
        ) -> Inputs:
            colors = []
            for conversation in conversations:
                image = conversation[0]["content"][0]["image"]
                array = np.asarray(image)
                colors.append(nearest_color(array[array.shape[0] // 2, array.shape[1] // 2]))
            prompt = np.full((len(colors), 3), 7)
            return Inputs(
                input_ids=prompt,
                pixel_values=colors,
                pixel_attention_mask=None,
                fine=processor_kwargs["fine_route"],
            )

        def decode(self, tokens: list[int], skip_special_tokens: bool) -> str:
            if tokens and tokens[0] == BAD:
                return "BAD"
            return "DOC:" + COLORS[tokens[0] - 10] if tokens else ""

    class Model:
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
                    rows.append([10 + COLORS.index(color)] * max_new_tokens)
                elif color in state.bad:
                    rows.append([BAD, EOS])
                else:
                    rows.append([10 + COLORS.index(color), EOS])
            width = max(len(row) for row in rows)
            padded = [[PAD] * (width - len(row)) + row for row in rows]
            return np.concatenate([input_ids, np.array(padded)], axis=1)

    def from_pretrained(kind: str, factory: Any) -> Any:
        def load(name: str, **kwargs: Any) -> Any:
            if state.chatter:
                print(f"loading {kind}")
            if state.missing_model:
                raise OSError("We couldn't connect to 'https://huggingface.co'")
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

        def iterate_items(self, included_content_layers: set[str]) -> Iterator[tuple[Any, int]]:
            assert included_content_layers == {"body", "furniture"}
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

    class Deserializer:
        def deserialize_str(self, text: str) -> Doc:
            color = text[4:]
            cut_off = color in state.loop and color not in state.loop_decodes
            if not text.startswith("DOC:") or color in state.bad or cut_off:
                raise ValueError("Invalid DocLang XML")
            return Doc(color)

    modules = {
        "torch": torch,
        "transformers": transformers,
        "docling_core": _module("docling_core"),
        "docling_core.transforms": _module("docling_core.transforms"),
        "docling_core.transforms.deserializer": _module("docling_core.transforms.deserializer"),
        "docling_core.transforms.deserializer.doclang": _module(
            "docling_core.transforms.deserializer.doclang", DocLangDocDeserializer=Deserializer
        ),
        "docling_core.types": _module("docling_core.types"),
        "docling_core.types.doc": _module(
            "docling_core.types.doc", ContentLayer=["body", "furniture"]
        ),
        "docling_core.types.doc.base": _module(
            "docling_core.types.doc.base",
            CoordOrigin=types.SimpleNamespace(BOTTOMLEFT="BOTTOMLEFT"),
        ),
    }
    _forget_adapter()
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    yield state
    _forget_adapter()


def adapter() -> Any:
    import scanscribe.docling_engine as module

    return module


def page(number: int, color: str) -> tuple[int, NDArray[np.uint8]]:
    return number, np.asarray(page_image([color]))


# --- Device (D8, R22) ---------------------------------------------------------------------


def test_default_device_is_the_first_gpu(fake_docling: FakeDocling) -> None:
    assert adapter().resolve_device(None) == "gpu:0"


def test_a_visible_gpu_is_kept(fake_docling: FakeDocling) -> None:
    fake_docling.gpus = 2
    assert adapter().resolve_device("gpu:1") == "gpu:1"


@pytest.mark.parametrize(("cuda", "gpus"), [(False, 0), (True, 0)])
def test_no_usable_gpu_names_the_paddle_engine(
    fake_docling: FakeDocling, cuda: bool, gpus: int
) -> None:
    fake_docling.cuda, fake_docling.gpus = cuda, gpus
    module = adapter()
    with pytest.raises(InputError, match="needs an NVIDIA GPU") as caught:
        module.resolve_device(None)
    assert "Paddle" in str(caught.value)


@pytest.mark.parametrize("name", ["cpu", "gpu:1", "cuda:0"])
def test_other_devices_are_refused(fake_docling: FakeDocling, name: str) -> None:
    with pytest.raises(InputError):
        adapter().resolve_device(name)


# --- Loading (D4, D7) ---------------------------------------------------------------------


def test_loads_the_pinned_revision_onto_the_gpu(fake_docling: FakeDocling) -> None:
    module = adapter()
    engine = module.DoclingEngine("gpu:0")
    assert [kind for kind, _ in fake_docling.loads] == ["processor", "model"]
    for _kind, kwargs in fake_docling.loads:
        assert kwargs["name"] == "ibm-granite/granite-docling-v2-500m"
        assert kwargs["revision"] == module.REVISION
        assert "trust_remote_code" not in kwargs
    assert fake_docling.moved_to == ["cuda:0"]
    assert (engine.name, engine.model_revision, engine.batch_size) == (
        "docling",
        module.REVISION,
        4,
    )


def test_a_model_missing_offline_is_one_input_error(fake_docling: FakeDocling) -> None:
    fake_docling.missing_model = True
    module = adapter()
    with pytest.raises(InputError, match="not in the local Hugging Face cache"):
        module.DoclingEngine("gpu:0")


def test_model_chatter_goes_to_stderr(
    fake_docling: FakeDocling, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_docling.chatter = True
    engine = adapter().DoclingEngine("gpu:0")
    engine.read_pages([page(1, "red")])
    out, err = capsys.readouterr()
    assert out == ""
    assert "loading model" in err and "generating" in err


# --- Reading pages (D4, D6, R11, R23) -----------------------------------------------------


def test_a_batch_is_grouped_by_route_and_returned_in_page_order(fake_docling: FakeDocling) -> None:
    fake_docling.fine = {"blue", "black"}
    engine = adapter().DoclingEngine("gpu:0")
    pages = [page(5, "red"), page(6, "blue"), page(7, "yellow"), page(8, "black")]
    results = engine.read_pages(pages)
    assert [r.number for r in results] == [5, 6, 7, 8]
    assert [r.blocks[-1].text for r in results] == ["red", "blue", "yellow", "black"]
    assert fake_docling.generated == [
        (["red", "yellow"], False, 8192),
        (["blue", "black"], True, 8192),
    ]


def test_blocks_keep_kinds_levels_cells_and_boxes(fake_docling: FakeDocling) -> None:
    engine = adapter().DoclingEngine("gpu:0")
    blue, green = engine.read_pages([page(1, "blue"), page(2, "green")])
    heading, code, picture, text = blue.blocks
    assert (heading.kind, heading.text, heading.level, heading.order) == (
        "heading",
        "Blue heading",
        1,
        0,
    )
    assert heading.bbox == BBox(0.1, 0.1, 0.9, 0.3)
    assert (code.kind, code.text, code.level, code.bbox) == ("paragraph", "x = 1", None, None)
    assert (picture.kind, picture.text) == ("picture", "")
    assert (text.kind, text.order) == ("paragraph", 3)
    table = green.blocks[0]
    assert table.rows == (("a", "b"), ("c", "d"))
    assert table.text == "a b\nc d"
    assert [b.kind for b in green.blocks] == ["table", "paragraph", "picture", "paragraph"]


def test_a_runaway_page_is_truncated_and_the_batch_goes_on(fake_docling: FakeDocling) -> None:
    fake_docling.loop = {"red"}
    engine = adapter().DoclingEngine("gpu:0")
    looped, fine = engine.read_pages([page(1, "red"), page(2, "yellow")])
    assert (looped.truncated, looped.decode_error, looped.blocks) == (True, False, ())
    assert (fine.truncated, fine.decode_error) == (False, False)
    assert fine.blocks[-1].text == "yellow"


def test_a_truncated_page_that_decodes_keeps_its_blocks(fake_docling: FakeDocling) -> None:
    fake_docling.loop = fake_docling.loop_decodes = {"red"}
    engine = adapter().DoclingEngine("gpu:0")
    (looped,) = engine.read_pages([page(1, "red")])
    assert (looped.truncated, looped.decode_error) == (True, False)
    assert looped.blocks[-1].text == "red"


def test_output_that_wont_decode_under_the_cap_is_a_decode_error(fake_docling: FakeDocling) -> None:
    fake_docling.bad = {"red"}
    engine = adapter().DoclingEngine("gpu:0")
    bad, fine = engine.read_pages([page(1, "red"), page(2, "yellow")])
    assert (bad.truncated, bad.decode_error, bad.blocks) == (False, True, ())
    assert fine.decode_error is False


def test_any_error_reading_a_decoded_page_is_a_decode_error(fake_docling: FakeDocling) -> None:
    fake_docling.crash = {"red"}
    engine = adapter().DoclingEngine("gpu:0")
    (crashed,) = engine.read_pages([page(1, "red")])
    assert (crashed.decode_error, crashed.blocks) == (True, ())


def test_the_tokenizer_pads_on_the_left(fake_docling: FakeDocling) -> None:
    engine = adapter().DoclingEngine("gpu:0")
    assert engine._processor.tokenizer.padding_side == "left"


# --- load_document_engine (docling plan R3, R10, R21, R22) --------------------------------


@pytest.fixture
def no_docling(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Makes the Docling stack fail to import, whatever is installed (R3)."""
    _forget_adapter()
    for name in ("torch", "torchvision", "transformers", "docling_core"):
        monkeypatch.setitem(sys.modules, name, None)
    yield
    _forget_adapter()


def test_a_missing_docling_extra_names_its_install_command(no_docling: None) -> None:
    from scanscribe.engine import EngineMissingError, load_document_engine

    with pytest.raises(EngineMissingError, match=r"uv sync --extra docling"):
        load_document_engine(None)


def test_no_gpu_fails_before_the_model_loads(fake_docling: FakeDocling) -> None:
    from scanscribe.engine import load_document_engine

    fake_docling.cuda = False
    reported: list[str] = []
    with pytest.raises(InputError, match="Paddle"):
        load_document_engine(None, on_device=reported.append)
    assert fake_docling.loads == []
    assert reported == []


def test_a_model_missing_offline_fails_in_one_line(fake_docling: FakeDocling) -> None:
    from scanscribe.engine import load_document_engine

    fake_docling.missing_model = True
    with pytest.raises(InputError) as caught:
        load_document_engine(None, on_device=lambda _device: None)
    assert "\n" not in str(caught.value)
    assert "downloaded" in str(caught.value)


def test_the_device_goes_to_on_device(fake_docling: FakeDocling) -> None:
    from scanscribe.engine import load_document_engine

    reported: list[str] = []
    load_document_engine(None, on_device=reported.append)
    assert reported == ["gpu:0"]


def test_without_on_device_the_device_is_printed_to_stderr(
    fake_docling: FakeDocling, capsys: pytest.CaptureFixture[str]
) -> None:
    from scanscribe.engine import load_document_engine

    load_document_engine("gpu:0")
    out, err = capsys.readouterr()
    assert out == ""
    assert "Using device: gpu:0" in err


def test_one_engine_builds_its_model_once(fake_docling: FakeDocling) -> None:
    from scanscribe.engine import load_document_engine

    engine = load_document_engine(None, on_device=lambda _device: None)
    engine.read_pages([page(1, "red")])
    engine.read_pages([page(2, "blue"), page(3, "yellow")])
    assert [kind for kind, _ in fake_docling.loads] == ["processor", "model"]
