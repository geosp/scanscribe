"""The CLI's `--engine docling` path and `--format` (docling plan R2-R6, R13, R18, R22, D1, D10)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import FakeDocling, FakeDocumentFactory, FakeFactory, Fixtures

from scanscribe import api
from scanscribe.cli import build_parser, run
from scanscribe.engine import (
    DOCLING_MISSING_MESSAGE,
    ENGINE_MISSING_MESSAGE,
    EngineMissingError,
    load_document_engine,
    load_engine,
)
from scanscribe.output import FORMATS, export_document
from scanscribe.results import Block


def docling(argv: list[str], factory: FakeFactory, doc_factory: FakeDocumentFactory) -> int:
    return run([*argv, "--engine", "docling"], factory, document_engine_factory=doc_factory)


def test_engine_defaults_to_paddle() -> None:
    assert build_parser().parse_args(["book.pdf"]).engine == "paddle"


def test_lang_default_still_equals_en_but_an_explicit_one_is_told_apart() -> None:
    parser = build_parser()
    default, explicit = (
        parser.parse_args(["b.pdf"]).lang,
        parser.parse_args(["b.pdf", "--lang", "en"]).lang,
    )
    assert default == explicit == "en"
    assert default is not explicit


def test_docling_reads_every_page_once_whole_and_writes_text(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory, tmp_path: Path
) -> None:
    path = fx.pdf("book.pdf", [["red", "blue"], ["green"], ["yellow"]])
    out = tmp_path / "book.txt"
    assert docling([str(path), "-o", str(out)], factory, doc_factory) == 0
    assert factory.calls == []
    assert doc_factory.calls == [None]
    assert doc_factory.engine.batches == [[1, 2, 3]]
    # A whole two-color page is one image, never split into columns: its center pixel is blue.
    assert (
        out.read_text("utf-8")
        == "--- Page 1 ---\nblue\n\n--- Page 2 ---\ngreen\n\n--- Page 3 ---\nyellow"
    )


def test_progress_is_printed_per_page(
    fx: Fixtures,
    factory: FakeFactory,
    doc_factory: FakeDocumentFactory,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = fx.pdf("book.pdf", [["red"], ["blue"]])
    assert docling([str(path)], factory, doc_factory) == 0
    out, err = capsys.readouterr()
    assert out == ""
    assert "Processing page 1...\nProcessing page 2...\n" in err


def test_device_is_passed_to_the_document_factory(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory
) -> None:
    assert docling([str(fx.red_pdf()), "--device", "gpu:1"], factory, doc_factory) == 0
    assert doc_factory.calls == ["gpu:1"]


@pytest.mark.parametrize("format", FORMATS)
def test_cli_output_equals_the_library_export(
    fx: Fixtures, factory: FakeFactory, make_doc_factory: object, tmp_path: Path, format: str
) -> None:
    """The CLI and `export_document(extract(...), format)` agree in every format (ADR-0002)."""
    path = fx.pdf("book.pdf", [["red"], ["blue"], ["green"], ["yellow"], ["black"]])
    out = tmp_path / "cli.out"
    cli_factory = make_doc_factory(truncate={2})  # type: ignore[operator]
    lib_factory = make_doc_factory(truncate={2})  # type: ignore[operator]
    assert docling([str(path), "-o", str(out), "--format", format], factory, cli_factory) == 0
    library = export_document(api.extract(path, lib_factory(None)), format)
    assert out.read_text("utf-8") == library


# --- --format (docling plan R5, R6) ----------------------------------------------------------


@pytest.mark.parametrize("format", FORMATS)
def test_the_last_line_names_the_format(
    fx: Fixtures,
    factory: FakeFactory,
    doc_factory: FakeDocumentFactory,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    format: str,
) -> None:
    out = tmp_path / "book.out"
    assert (
        docling([str(fx.red_pdf()), "-o", str(out), "--format", format], factory, doc_factory) == 0
    )
    assert capsys.readouterr().err.endswith(f"Extracted {format} written to {out}\n")


def test_format_defaults_to_text() -> None:
    assert build_parser().parse_args(["book.pdf"]).format == "text"


@pytest.mark.parametrize("engine", [[], ["--engine", "paddle"]], ids=["default", "paddle"])
@pytest.mark.parametrize("format", ["markdown", "json", "html"])
def test_a_structured_format_without_docling_is_a_usage_error(
    pages_never_read: None,
    fx: Fixtures,
    factory: FakeFactory,
    doc_factory: FakeDocumentFactory,
    capsys: pytest.CaptureFixture[str],
    format: str,
    engine: list[str],
) -> None:
    path = fx.red_pdf()
    argv = [str(path), "--format", format, *engine]
    code = run(argv, factory, document_engine_factory=doc_factory)
    err = capsys.readouterr().err
    assert code == 2
    assert f"--format {format} needs --engine docling" in err
    assert (factory.calls, doc_factory.calls) == ([], [])
    assert sorted(p.name for p in path.parent.iterdir()) == [path.name]


def test_text_format_works_with_paddle(fx: Fixtures, factory: FakeFactory, tmp_path: Path) -> None:
    out = tmp_path / "book.txt"
    assert run([str(fx.red_pdf()), "-o", str(out), "--format", "text"], factory) == 0
    assert out.read_text("utf-8") == "--- Page 1 ---\nred"


@pytest.mark.parametrize(
    ("format", "suffix"),
    [("text", ".txt"), ("markdown", ".md"), ("json", ".json"), ("html", ".html")],
)
def test_the_default_output_is_named_by_format(
    fx: Fixtures,
    factory: FakeFactory,
    doc_factory: FakeDocumentFactory,
    format: str,
    suffix: str,
) -> None:
    path = fx.pdf("book.pdf", [["red"]])
    assert docling([str(path), "--format", format], factory, doc_factory) == 0
    assert path.with_suffix(suffix).is_file()


def test_a_folders_default_output_is_its_sibling_by_format(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory
) -> None:
    folder = fx.image_folder("Vol.2", {"p1.png": ["red"]})
    assert docling([str(folder), "--format", "json"], factory, doc_factory) == 0
    output = folder.parent / "Vol.2.json"
    assert json.loads(output.read_text("utf-8"))["pages"][0]["blocks"][0]["text"] == "red"
    assert sorted(p.name for p in folder.iterdir()) == ["p1.png"]


def test_a_structured_output_that_would_be_a_page_of_the_folder_is_a_usage_error(
    pages_never_read: None,
    fx: Fixtures,
    factory: FakeFactory,
    doc_factory: FakeDocumentFactory,
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = fx.image_folder("book", {"p1.png": ["red"]})
    argv = [str(folder), "-o", str(folder / "p2.png"), "--format", "markdown"]
    assert docling(argv, factory, doc_factory) == 2
    assert "output would be a page of the input folder" in capsys.readouterr().err
    assert doc_factory.calls == []
    assert sorted(p.name for p in folder.iterdir()) == ["p1.png"]


def test_a_structured_output_inside_the_folder_that_is_not_a_page_is_allowed(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory
) -> None:
    folder = fx.image_folder("book", {"p1.png": ["red"]})
    out = folder / "book.md"
    assert docling([str(folder), "-o", str(out), "--format", "markdown"], factory, doc_factory) == 0
    assert out.read_text("utf-8") == "<!-- page 1 -->\n\nred\n"


# --- R3 --------------------------------------------------------------------------------


def test_missing_docling_extra_names_its_install_command(
    fx: Fixtures, factory: FakeFactory, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def missing(_device: str | None) -> object:
        raise EngineMissingError(DOCLING_MISSING_MESSAGE)

    out = tmp_path / "book.txt"
    code = run(
        [str(fx.red_pdf()), "-o", str(out), "--engine", "docling"],
        factory,
        document_engine_factory=missing,  # type: ignore[arg-type]
    )
    err = capsys.readouterr().err
    assert code == 1
    assert "uv sync --extra docling" in err
    assert len(err.strip().splitlines()) == 1
    assert not out.exists()


def test_missing_paddle_names_both_builds_and_the_docling_engine(
    fx: Fixtures, tmp_path: Path, capsys: pytest.CaptureFixture[str], no_paddle: None
) -> None:
    """Only the docling extra installed: the real Paddle loader's line gains the hint (R3)."""
    out = tmp_path / "book.txt"
    assert run([str(fx.red_pdf()), "-o", str(out)], load_engine) == 1
    (line,) = capsys.readouterr().err.strip().splitlines()
    for needed in ("uv sync --extra gpu", "uv sync --extra cpu", "--engine docling"):
        assert needed in line
    assert not out.exists()


def test_the_library_message_is_unchanged() -> None:
    assert "--engine" not in ENGINE_MISSING_MESSAGE


# --- R4, R22 ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("extra", "needle"),
    [
        (["--columns", "2"], "--columns"),
        (["--lang", "es"], "detects the language itself"),
        (["--lang", "en"], "detects the language itself"),
        (["--device", "cpu"], "only on an NVIDIA GPU"),
        (["--device", "gpux"], "only on an NVIDIA GPU"),
        (["--device", "GPU:0"], "only on an NVIDIA GPU"),
        (["--device", "gpu:"], "only on an NVIDIA GPU"),
    ],
)
def test_options_docling_cant_honor_are_usage_errors_before_it_loads(
    fx: Fixtures,
    factory: FakeFactory,
    doc_factory: FakeDocumentFactory,
    capsys: pytest.CaptureFixture[str],
    extra: list[str],
    needle: str,
) -> None:
    assert docling([str(fx.red_pdf()), *extra], factory, doc_factory) == 2
    assert needle in capsys.readouterr().err
    assert doc_factory.calls == []


@pytest.mark.parametrize("device", ["gpu", "gpu:0", "gpu:12"])
def test_gpu_device_names_reach_the_document_factory(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory, device: str
) -> None:
    assert docling([str(fx.red_pdf()), "--device", device], factory, doc_factory) == 0
    assert doc_factory.calls == [device]


def test_no_gpu_exits_1_with_one_line_naming_paddle_and_no_output(
    fx: Fixtures,
    factory: FakeFactory,
    fake_docling: FakeDocling,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """R22 through the CLI, with the real loader over fake modules."""
    fake_docling.cuda = False
    out = tmp_path / "book.txt"
    code = run(
        [str(fx.red_pdf()), "-o", str(out), "--engine", "docling"],
        factory,
        document_engine_factory=load_document_engine,
    )
    (line,) = capsys.readouterr().err.strip().splitlines()
    assert code == 1
    assert line.startswith("scanscribe: error:") and "Paddle" in line
    assert fake_docling.loads == []
    assert not out.exists()


def test_a_model_missing_offline_exits_1_with_its_line_and_no_output(
    fx: Fixtures,
    factory: FakeFactory,
    fake_docling: FakeDocling,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """R21 through the CLI: the device line, then the one error line."""
    fake_docling.missing_model = True
    out = tmp_path / "book.txt"
    code = run(
        [str(fx.red_pdf()), "-o", str(out), "--engine", "docling"],
        factory,
        document_engine_factory=load_document_engine,
    )
    lines = capsys.readouterr().err.strip().splitlines()
    assert code == 1
    assert lines[:-1] == ["Using device: gpu:0"]
    assert lines[-1].startswith("scanscribe: error:")
    assert "run once with network access" in lines[-1]
    assert not out.exists()


def test_paddle_still_takes_columns_lang_and_cpu(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory
) -> None:
    argv = [str(fx.red_pdf()), "--columns", "2", "--lang", "es", "--device", "cpu"]
    assert run(argv, factory, document_engine_factory=doc_factory) == 0
    assert factory.calls == [("es", "cpu")]
    assert doc_factory.calls == []


# --- R18 -------------------------------------------------------------------------------


def test_truncated_and_undecodable_pages_are_named_on_stderr(
    fx: Fixtures,
    factory: FakeFactory,
    make_doc_factory: object,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    doc_factory = make_doc_factory(truncate={2}, decode_errors={3})  # type: ignore[operator]
    out = tmp_path / "book.txt"
    path = fx.pdf("book.pdf", [["red"], ["blue"], ["green"]])
    assert docling([str(path), "-o", str(out)], factory, doc_factory) == 0
    err = capsys.readouterr().err
    assert "Page 2 was cut off at the token cap" in err
    assert "Page 3 could not be decoded" in err
    assert "Page 1 " not in err
    assert out.read_text("utf-8").count("--- Page ") == 3


@pytest.mark.parametrize("format", ["markdown", "html"])
def test_a_page_that_wasnt_rendered_is_named_on_stderr(
    fx: Fixtures,
    factory: FakeFactory,
    make_doc_factory: object,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    format: str,
) -> None:
    """A page with text but no rendering keeps only its marker, and says so (F134)."""
    text_only = [Block(kind="paragraph", text="Text only.", order=0)]
    doc_factory = make_doc_factory(blocks={2: text_only}, decode_errors={3})  # type: ignore[operator]
    path = fx.pdf("book.pdf", [["red"], ["blue"], ["green"]])
    out = tmp_path / "book.out"
    assert docling([str(path), "-o", str(out), "--format", format], factory, doc_factory) == 0
    err = capsys.readouterr().err
    assert f"Page 2 could not be rendered as {format}; it has only its page marker." in err
    assert "Page 1 could not be rendered" not in err
    assert "Page 3 could not be rendered" not in err


def test_unrendered_pages_are_not_named_in_text_or_json(
    fx: Fixtures,
    factory: FakeFactory,
    make_doc_factory: object,
    capsys: pytest.CaptureFixture[str],
) -> None:
    text_only = [Block(kind="paragraph", text="Text only.", order=0)]
    for format in ("text", "json"):
        doc_factory = make_doc_factory(blocks={1: text_only})  # type: ignore[operator]
        path = fx.pdf(f"book-{format}.pdf", [["red"]])
        assert docling([str(path), "--format", format], factory, doc_factory) == 0
        assert "could not be rendered" not in capsys.readouterr().err


def test_a_page_with_both_flags_gets_both_lines(
    fx: Fixtures,
    factory: FakeFactory,
    make_doc_factory: object,
    capsys: pytest.CaptureFixture[str],
) -> None:
    doc_factory = make_doc_factory(truncate={1}, decode_errors={1})  # type: ignore[operator]
    assert docling([str(fx.red_pdf())], factory, doc_factory) == 0
    err = capsys.readouterr().err
    assert "Page 1 was cut off at the token cap" in err
    assert "Page 1 could not be decoded" in err


def test_flags_and_the_run_carry_across_batches(
    fx: Fixtures,
    factory: FakeFactory,
    make_doc_factory: object,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    doc_factory = make_doc_factory(  # type: ignore[operator]
        batch_size=2, truncate={1, 4}, decode_errors={3}
    )
    out = tmp_path / "book.txt"
    path = fx.pdf("book.pdf", [["red"], ["blue"], ["green"], ["yellow"], ["black"]])
    assert docling([str(path), "-o", str(out)], factory, doc_factory) == 0
    assert doc_factory.engine.batches == [[1, 2], [3, 4], [5]]
    flags = [line for line in capsys.readouterr().err.splitlines() if line.startswith("Page ")]
    assert flags == [
        "Page 1 was cut off at the token cap; its text may be incomplete.",
        "Page 3 could not be decoded; it has no text.",
        "Page 4 was cut off at the token cap; its text may be incomplete.",
    ]
    text = out.read_text("utf-8")
    assert text.count("--- Page ") == 5
    assert text.endswith("--- Page 5 ---\nblack")


# --- R13 -------------------------------------------------------------------------------


def test_a_bad_page_fails_before_the_document_factory_is_called(
    fx: Fixtures, factory: FakeFactory, doc_factory: FakeDocumentFactory
) -> None:
    folder = fx.image_folder("pages", {"01.png": ["red"]})
    fx.corrupt_image(folder, "02.png")
    assert docling([str(folder)], factory, doc_factory) == 1
    assert doc_factory.calls == []


@pytest.mark.parametrize(
    ("batch_size", "fail_on_batch"), [(1, 2), (4, 1)], ids=["batch of 1", "shipped batch of 4"]
)
def test_a_failure_on_page_2_leaves_an_existing_output_unchanged(
    fx: Fixtures,
    factory: FakeFactory,
    make_doc_factory: object,
    tmp_path: Path,
    batch_size: int,
    fail_on_batch: int,
) -> None:
    out = tmp_path / "book.txt"
    out.write_text("previous run", "utf-8")
    doc_factory = make_doc_factory(  # type: ignore[operator]
        batch_size=batch_size, fail_on_batch=fail_on_batch
    )
    path = fx.pdf("book.pdf", [["red"], ["blue"], ["green"], ["yellow"], ["black"], ["white"]])
    assert docling([str(path), "-o", str(out)], factory, doc_factory) == 1
    assert out.read_text("utf-8") == "previous run"
    assert [p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")] == []
