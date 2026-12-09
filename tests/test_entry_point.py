"""The import path never imports Paddle (R13, R19), and `__all__` is the public API."""

from __future__ import annotations

import subprocess
import sys
import textwrap
import tomllib
from pathlib import Path

import pytest

import scanscribe
from scanscribe import cli

NO_PADDLE_SCRIPT = textwrap.dedent(
    """
    import sys
    import scanscribe, scanscribe.api, scanscribe.cli, scanscribe.engine, scanscribe.output
    import scanscribe.pages, scanscribe.results
    from scanscribe import *
    from scanscribe.cli import run
    from scanscribe.engine import load_engine

    code = run(["--help"], load_engine)
    unbound = [name for name in scanscribe.__all__ if name not in globals()]
    engine_modules = (
        "paddle", "paddleocr", "scanscribe.paddle_engine",
        "torch", "torchvision", "transformers", "docling_core", "scanscribe.docling_engine",
    )
    leaked = [m for m in engine_modules if m in sys.modules]
    print("RESULT", code, unbound, leaked, file=sys.stderr)
    """
)


def test_import_path_and_help_never_import_paddle() -> None:
    done = subprocess.run(
        [sys.executable, "-c", NO_PADDLE_SCRIPT], capture_output=True, text=True, check=True
    )
    assert "RESULT 0 [] []" in done.stderr
    assert "usage: scanscribe" in done.stdout


PUBLIC_API = [
    "BBox",
    "Block",
    "BlockKind",
    "DocumentEngine",
    "DocumentEngineFactory",
    "DocumentResult",
    "EngineFactory",
    "EngineMissingError",
    "IMAGE_EXTENSIONS",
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
"""The public names in the library-api plan's D2. Changing this list changes the semver API."""


def test_all_is_exactly_the_public_api() -> None:
    assert sorted(scanscribe.__all__) == sorted(PUBLIC_API)
    assert len(set(scanscribe.__all__)) == len(scanscribe.__all__)


def test_experimental_names_are_public_docling_names() -> None:
    """The Docling names stay outside semver until Docling is supported (docling plan D9)."""
    assert set(scanscribe.__all__) >= scanscribe.EXPERIMENTAL
    assert {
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
    } == scanscribe.EXPERIMENTAL


def test_main_exits_with_runs_code(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["scanscribe", "--help"])
    with pytest.raises(SystemExit) as caught:
        cli.main()
    assert caught.value.code == 0


CONFTEST = Path(__file__).with_name("conftest.py")


@pytest.mark.parametrize(
    ("module", "leak", "model_tests", "expected"),
    [
        ("paddle", True, False, 1),
        ("torch", True, False, 1),
        ("docling_core", True, False, 1),
        ("paddle", False, False, 0),
        ("paddle", True, True, 1),
        ("paddleocr", True, True, 1),
    ],
)
def test_session_check_fails_a_run_that_imported_an_engine_package(
    pytester: pytest.Pytester,
    monkeypatch: pytest.MonkeyPatch,
    module: str,
    leak: bool,
    model_tests: bool,
    expected: int,
) -> None:
    """With the model tests on, only the Docling stack is exempt; Paddle is still checked."""
    if model_tests:
        monkeypatch.setenv("SCANSCRIBE_MODEL_TESTS", "1")
    else:
        monkeypatch.delenv("SCANSCRIBE_MODEL_TESTS", raising=False)
    pytester.makeconftest(CONFTEST.read_text(encoding="utf-8"))
    body = f'sys.modules["{module}"] = types.ModuleType("{module}")' if leak else "pass"
    pytester.makepyfile(
        f"""
        import sys, types

        def test_it():
            {body}
        """
    )
    result = pytester.runpytest_subprocess()
    assert result.ret == expected
    assert (f"R13: the test run imported the real {module}" in result.stdout.str()) is leak


def test_version_matches_pyproject() -> None:
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with pyproject.open("rb") as file:
        assert scanscribe.__version__ == tomllib.load(file)["project"]["version"]
