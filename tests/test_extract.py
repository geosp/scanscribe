"""`extract_source` and `extract`: batches, progress, order, cancellation (docling plan D3, D6,
R10, R13)."""

from __future__ import annotations

from collections.abc import Sequence

import pytest
from conftest import FakeDocling, FakeDocumentEngine, Fixtures

from scanscribe.api import extract, extract_source
from scanscribe.engine import InputError, PageImage, UsageError
from scanscribe.pages import open_source
from scanscribe.results import PageResult

COLORS = ["red", "blue", "green", "yellow", "black", "white"]


def texts(result: object) -> list[str]:
    return [page.blocks[0].text for page in result.pages]  # type: ignore[attr-defined]


def test_pages_come_back_in_order_with_progress_per_page(fx: Fixtures) -> None:
    path = fx.pdf("three.pdf", [["red"], ["blue"], ["green"]])
    engine = FakeDocumentEngine()
    calls: list[tuple[int, int]] = []
    result = extract(path, engine, on_page=lambda n, total: calls.append((n, total)))
    assert calls == [(1, 3), (2, 3), (3, 3)]
    assert [p.number for p in result.pages] == [1, 2, 3]
    assert texts(result) == ["red", "blue", "green"]
    assert (result.engine, result.model_revision) == ("docling-fake", "fake-revision")


def test_pages_are_read_in_runs_of_the_batch_size(fx: Fixtures) -> None:
    path = fx.pdf("six.pdf", [[c] for c in COLORS])
    engine = FakeDocumentEngine(batch_size=4)
    result = extract(path, engine)
    assert engine.batches == [[1, 2, 3, 4], [5, 6]]
    assert texts(result) == COLORS


def test_progress_reaches_each_page_before_its_batch_is_read(fx: Fixtures) -> None:
    path = fx.pdf("six.pdf", [[c] for c in COLORS])
    engine = FakeDocumentEngine(batch_size=4)
    seen: list[tuple[int, int]] = []
    extract(path, engine, on_page=lambda n, _total: seen.append((n, len(engine.batches))))
    assert seen == [(1, 0), (2, 0), (3, 0), (4, 0), (5, 1), (6, 1)]


def test_on_page_raising_stops_before_its_batch_and_closes_the_source(
    fx: Fixtures, closed_sources: list[bool]
) -> None:
    path = fx.pdf("three.pdf", [["red"], ["blue"], ["green"]])
    engine = FakeDocumentEngine(batch_size=4)

    def stop(number: int, _total: int) -> None:
        if number == 2:
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        extract(path, engine, on_page=stop)
    assert engine.batches == []
    assert closed_sources


def test_the_engine_raising_on_a_later_batch_propagates_and_closes_the_source(
    fx: Fixtures, closed_sources: list[bool]
) -> None:
    path = fx.pdf("six.pdf", [[c] for c in COLORS])
    engine = FakeDocumentEngine(batch_size=4, fail_on_batch=2)
    with pytest.raises(RuntimeError, match="engine failed"):
        extract(path, engine)
    assert engine.batches == [[1, 2, 3, 4], [5, 6]]
    assert closed_sources


def test_one_engine_serves_two_extract_calls(fx: Fixtures) -> None:
    engine = FakeDocumentEngine()
    first = extract(fx.pdf("a.pdf", [["red"]]), engine)
    second = extract(fx.pdf("b.pdf", [["blue"], ["green"]]), engine)
    assert (texts(first), texts(second)) == (["red"], ["blue", "green"])
    assert engine.batches == [[1], [1, 2]]


def test_a_bad_page_fails_before_the_engine_reads_anything(fx: Fixtures) -> None:
    folder = fx.image_folder("pages", {"01.png": ["red"]})
    fx.corrupt_image(folder, "02.png")
    engine = FakeDocumentEngine()
    with pytest.raises(InputError):
        extract(folder, engine)
    assert engine.batches == []


def test_a_missing_input_is_a_usage_error(fx: Fixtures) -> None:
    with pytest.raises(UsageError, match="not found"):
        extract(fx.root / "missing.pdf", FakeDocumentEngine())


def test_a_source_split_into_columns_is_refused(fx: Fixtures) -> None:
    path = fx.pdf("two.pdf", [["red", "blue"]])
    engine = FakeDocumentEngine()
    with open_source(path, 200, 2) as source, pytest.raises(UsageError, match="whole pages"):
        extract_source(source, engine)
    assert engine.batches == []


def test_flags_pass_through_untouched(fx: Fixtures) -> None:
    path = fx.pdf("three.pdf", [["red"], ["blue"], ["green"]])
    engine = FakeDocumentEngine(truncate={2}, decode_errors={3})
    result = extract(path, engine)
    assert [(p.truncated, p.decode_error) for p in result.pages] == [
        (False, False),
        (True, False),
        (False, True),
    ]


def test_one_loaded_engine_builds_its_model_once_over_two_extract_calls(
    fx: Fixtures, fake_docling: FakeDocling
) -> None:
    """R10: the real adapter, over fake modules, loads the model once for two documents."""
    from scanscribe.engine import load_document_engine

    engine = load_document_engine(None, on_device=lambda _device: None)
    first = extract(fx.pdf("a.pdf", [["red"]]), engine)
    second = extract(fx.pdf("b.pdf", [["blue"], ["green"]]), engine)
    assert (len(first.pages), len(second.pages)) == (1, 2)
    assert [kind for kind, _ in fake_docling.loads] == ["processor", "model"]


class _Misreading(FakeDocumentEngine):
    """Returns the wrong page results: `drop` leaves the last out, else the numbers are shifted."""

    drop: bool = True

    def read_pages(self, pages: Sequence[tuple[int, PageImage]]) -> list[PageResult]:
        results = super().read_pages(pages)
        if self.drop:
            return results[:-1]
        return [PageResult(number=r.number + 1, blocks=r.blocks) for r in results]


@pytest.mark.parametrize("drop", [True, False], ids=["a page missing", "numbers shifted"])
def test_an_engine_returning_the_wrong_pages_is_an_error(fx: Fixtures, drop: bool) -> None:
    engine = _Misreading()
    engine.drop = drop
    with pytest.raises(RuntimeError, match="returned pages"):
        extract(fx.pdf("two.pdf", [["red"], ["blue"]]), engine)


def test_a_batch_size_below_one_is_refused_before_reading(fx: Fixtures) -> None:
    engine = FakeDocumentEngine(batch_size=0)
    with pytest.raises(ValueError, match="batch_size"):
        extract(fx.pdf("two.pdf", [["red"], ["blue"]]), engine)
    assert engine.batches == []
