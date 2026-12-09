"""The Granite Docling adapter, with the fake Docling-stack modules from `conftest.py`."""

from __future__ import annotations

import errno
import sys
from typing import Any

import numpy as np
import pytest
from conftest import EOS, PAD, UTT, FakeDocling, page_image
from numpy.typing import NDArray

from scanscribe.engine import InputError
from scanscribe.results import BBox


def adapter() -> Any:
    import scanscribe.docling_engine as module

    return module


def page(number: int, color: str) -> tuple[int, NDArray[np.uint8]]:
    return number, np.asarray(page_image([color]))


# --- Device (D8, R22) ---------------------------------------------------------------------


def test_default_device_is_the_first_gpu(fake_docling: FakeDocling) -> None:
    assert adapter().resolve_device(None) == "gpu:0"


def test_a_bare_gpu_is_the_first_gpu(fake_docling: FakeDocling) -> None:
    assert adapter().resolve_device("gpu") == "gpu:0"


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


@pytest.mark.parametrize("name", ["cpu", "gpu:1", "cuda:0", "gpux", "GPU:0"])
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


@pytest.mark.parametrize(
    "error",
    [
        OSError(errno.ENOSPC, "No space left on device"),
        OSError("PermissionError at /cache when downloading"),
    ],
    ids=["disk full", "cache not writable"],
)
def test_other_load_errors_are_not_called_a_missing_model(
    fake_docling: FakeDocling, error: OSError
) -> None:
    if "PermissionError" in str(error):
        error.__cause__ = PermissionError(errno.EACCES, "Permission denied")
    fake_docling.load_error = error
    with pytest.raises(OSError) as caught:
        adapter().DoclingEngine("gpu:0")
    assert caught.value is error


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


@pytest.mark.parametrize(
    ("tokenizer_pad", "filler", "stop"),
    [(PAD, PAD, EOS), (None, EOS, EOS), (PAD, PAD, UTT)],
    ids=["pad after eos", "no tokenizer pad, eos as filler", "a second stop token"],
)
def test_a_short_page_beside_a_capped_one_keeps_its_count_and_text(
    fake_docling: FakeDocling, tokenizer_pad: int | None, filler: int, stop: int
) -> None:
    """Rows that stop early are filled up to the capped row's width after their stop token."""
    fake_docling.loop = {"red"}
    fake_docling.tokenizer_pad, fake_docling.filler, fake_docling.stop = tokenizer_pad, filler, stop
    engine = adapter().DoclingEngine("gpu:0")
    capped, short = engine.read_pages([page(1, "red"), page(2, "yellow")])
    assert (capped.truncated, short.truncated, short.decode_error) == (True, False, False)
    assert short.blocks[-1].text == "yellow"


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


def test_each_page_carries_its_markdown_and_the_html_body(fake_docling: FakeDocling) -> None:
    engine = adapter().DoclingEngine("gpu:0")
    red, yellow = engine.read_pages([page(1, "red"), page(2, "yellow")])
    assert red.markdown == "x = 1\n\n<!-- image -->\n\nred"
    assert red.html == "<div class='page'>\n<p>red</p>\n</div>"
    assert yellow.html == "<div class='page'>\n<p>yellow</p>\n</div>"


def test_a_truncated_page_that_decodes_keeps_its_markdown(fake_docling: FakeDocling) -> None:
    fake_docling.loop = fake_docling.loop_decodes = {"red"}
    engine = adapter().DoclingEngine("gpu:0")
    (looped,) = engine.read_pages([page(1, "red")])
    assert looped.truncated
    assert (looped.markdown, looped.html) == (
        "x = 1\n\n<!-- image -->\n\nred",
        "<div class='page'>\n<p>red</p>\n</div>",
    )


@pytest.mark.parametrize("failure", ["render_fail", "no_body"])
def test_a_page_that_wont_render_keeps_its_blocks(fake_docling: FakeDocling, failure: str) -> None:
    """A render failure costs only the Markdown and HTML, never the decoded text (F134)."""
    setattr(fake_docling, failure, {"red"})
    engine = adapter().DoclingEngine("gpu:0")
    bad, fine = engine.read_pages([page(1, "red"), page(2, "yellow")])
    assert (bad.decode_error, bad.markdown, bad.html) == (False, None, None)
    assert [b.text for b in bad.blocks] == ["x = 1", "", "red"]
    assert (fine.decode_error, fine.markdown) == (False, "x = 1\n\n<!-- image -->\n\nyellow")


def test_a_body_tag_with_attributes_is_still_the_body(fake_docling: FakeDocling) -> None:
    fake_docling.body_attributes = {"red"}
    engine = adapter().DoclingEngine("gpu:0")
    (red,) = engine.read_pages([page(1, "red")])
    assert red.html == "<div class='page'>\n<p>red</p>\n</div>"


def test_a_page_without_decoded_output_has_no_markdown_or_html(fake_docling: FakeDocling) -> None:
    fake_docling.loop, fake_docling.bad = {"red"}, {"blue"}
    engine = adapter().DoclingEngine("gpu:0")
    for result in engine.read_pages([page(1, "red"), page(2, "blue")]):
        assert (result.markdown, result.html) == (None, None)


def test_the_tokenizer_pads_on_the_left(fake_docling: FakeDocling) -> None:
    engine = adapter().DoclingEngine("gpu:0")
    assert engine._processor.tokenizer.padding_side == "left"


# --- load_document_engine (docling plan R3, R10, R21, R22) --------------------------------


def test_a_missing_docling_extra_names_its_install_command(no_docling: None) -> None:
    from scanscribe.engine import EngineMissingError, load_document_engine

    with pytest.raises(EngineMissingError, match=r"uv sync --extra docling"):
        load_document_engine(None)


def test_a_missing_torchvision_alone_names_the_install_command(
    fake_docling: FakeDocling, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scanscribe.engine import EngineMissingError, load_document_engine

    monkeypatch.setitem(sys.modules, "torchvision", None)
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


def test_a_broken_docling_install_is_not_reported_as_missing(
    fake_docling: FakeDocling, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An installed docling-core without the DocLang deserializer is a wrong version (R3)."""
    from scanscribe.engine import EngineMissingError, load_document_engine

    monkeypatch.setitem(sys.modules, "docling_core.transforms.deserializer.doclang", None)
    with pytest.raises(ModuleNotFoundError) as caught:
        load_document_engine(None)
    assert not isinstance(caught.value, EngineMissingError)
