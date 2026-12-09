"""The Granite Docling engine (plan D4, D6, D7, D8).

Importing this module imports PyTorch, Transformers and docling-core, so only
`scanscribe.engine.load_document_engine` imports it, and only when the engine loads (R9).
It runs the pinned model through Transformers, on an NVIDIA GPU only, and decodes its DocLang
output with docling-core into scanscribe's own result types (D2).
"""

from __future__ import annotations

import contextlib
import re
import sys
from collections.abc import Sequence
from typing import Any, NamedTuple

import torch
import torchvision  # noqa: F401  # Transformers imports it lazily; a missing one gets the R3 hint here.
from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
from docling_core.types.doc import ContentLayer
from docling_core.types.doc.base import CoordOrigin
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

from scanscribe.engine import InputError, PageImage
from scanscribe.results import BBox, Block, BlockKind, PageResult

MODEL = "ibm-granite/granite-docling-v2-500m"
REVISION = "5c755096c2bda47ca448794fb842f758dd959a58"
"""The pinned Hugging Face commit (D7); changing it needs a benchmark run and a decision log."""

TOKEN_CAP = 8192
"""New tokens per page before generation stops and the page is marked truncated (D6, R11)."""

BATCH_SIZE = 4
"""Pages per `read_pages` call (D6)."""

PROMPT = "<doclang>"

NO_GPU_MESSAGE = (
    "Granite Docling needs an NVIDIA GPU with CUDA, and none is usable here; "
    "use the Paddle engine instead (`uv sync --extra gpu` or `--extra cpu`, without --engine)"
)
MODEL_MISSING_MESSAGE = (
    "the Granite Docling model is not in the local Hugging Face cache and could not be "
    "downloaded; run once with network access to download it"
)

_KINDS: dict[str, BlockKind] = {
    "title": "heading",
    "section_header": "heading",
    "text": "paragraph",
    "paragraph": "paragraph",
    "list_item": "list_item",
    "table": "table",
    "formula": "equation",
    "caption": "caption",
    "footnote": "footnote",
    "page_header": "page_header",
    "page_footer": "page_footer",
    "picture": "picture",
}

_GPU_NAME = re.compile(r"gpu(?::(\d+))?")

_BODY = re.compile(r"<body\b[^>]*>")
"""docling-core's opening body tag, with or without attributes."""

_LAYERS = {ContentLayer.BODY, ContentLayer.FURNITURE}
"""Body and furniture (page headers and footers): blocks, Markdown and HTML all cover both."""


def resolve_device(requested: str | None) -> str:
    """`--device` when given, else `gpu:0`; `gpu` is `gpu:0`; any other name but a visible `gpu:N`
    fails (D8, R22).

    Raises `InputError` with `NO_GPU_MESSAGE` when no CUDA GPU is usable, and for a device name
    that isn't a GPU this machine has. The CLI rejects `--device cpu` before this runs.
    """
    if not torch.cuda.is_available() or torch.cuda.device_count() < 1:
        raise InputError(NO_GPU_MESSAGE)
    name = requested or "gpu:0"
    match = _GPU_NAME.fullmatch(name)
    if match is None:
        raise InputError(f"Granite Docling runs only on an NVIDIA GPU; got device {name!r}")
    name = f"gpu:{match.group(1) or 0}"
    if int(name[4:]) >= torch.cuda.device_count():
        raise InputError(f"no such GPU: {name}")
    return name


def _torch_device(name: str) -> str:
    """scanscribe's `gpu:N` as PyTorch's `cuda:N` (D8)."""
    return "cuda:" + name.split(":", 1)[1]


def _bbox(item: Any, doc: Any) -> BBox | None:
    if not getattr(item, "prov", None):
        return None
    prov = item.prov[0]
    size = doc.pages[prov.page_no].size
    box = prov.bbox
    if box.coord_origin == CoordOrigin.BOTTOMLEFT:
        box = box.to_top_left_origin(page_height=size.height)
    return BBox(
        left=round(box.l / size.width, 4),
        top=round(box.t / size.height, 4),
        right=round(box.r / size.width, 4),
        bottom=round(box.b / size.height, 4),
    )


def blocks_from(doc: Any) -> tuple[Block, ...]:
    """One decoded page's blocks, in reading order, body and furniture (headers, footers) alike.

    A label D2 doesn't name (code, reference, checkbox) keeps its text as a paragraph; an
    unnamed item without text is dropped. Levels, cells and boxes come only from the model (R8).
    """
    blocks: list[Block] = []
    for item, _depth in doc.iterate_items(included_content_layers=_LAYERS):
        label = str(getattr(item, "label", "")).split(".")[-1].lower()
        text = str(getattr(item, "text", "") or "")
        kind = _KINDS.get(label, "paragraph" if text else None)
        if kind is None:
            continue
        rows: tuple[tuple[str, ...], ...] | None = None
        if kind == "table":
            rows = tuple(tuple(str(cell.text) for cell in row) for row in item.data.grid)
            text = "\n".join(" ".join(row) for row in rows)
        level = getattr(item, "level", None) if kind == "heading" else None
        blocks.append(
            Block(
                kind=kind,
                text=text,
                order=len(blocks),
                level=int(level) if level is not None else None,
                rows=rows,
                bbox=_bbox(item, doc),
            )
        )
    return tuple(blocks)


class Decoded(NamedTuple):
    """One page's blocks and its Markdown and HTML as docling-core renders them (D2).

    `markdown` and `html` are None when the page decoded but could not be rendered.
    """

    blocks: tuple[Block, ...]
    markdown: str | None
    html: str | None


def render(doc: Any) -> tuple[str, str]:
    """One decoded page as Markdown and as the HTML fragment inside docling-core's `<body>`.

    docling-core renders only the body layer unless told otherwise, and wraps its HTML in a whole
    document with a head and a stylesheet; the exporter writes its own head (notes.md#d2).
    """
    markdown = doc.export_to_markdown(included_content_layers=_LAYERS)
    page = doc.export_to_html(included_content_layers=_LAYERS)
    body = _BODY.search(page)
    end = page.rindex("</body>")
    if body is None or body.end() > end:
        raise ValueError("docling-core's HTML has no body")
    return markdown, page[body.end() : end].strip()


def decode(doclang: str) -> Decoded | None:
    """The page decoded and rendered, or None when docling-core can't decode it (R11, R23).

    Any error while decoding or reading the decoded items counts: one bad page never ends a run.
    A page that decodes but won't render keeps its blocks, with no Markdown or HTML, so a change
    in docling-core's rendering never costs the text (impl review F134).
    """
    try:
        doc = DocLangDocDeserializer().deserialize_str(doclang)
        blocks = blocks_from(doc)
    except Exception:
        return None
    try:
        markdown, html = render(doc)
    except Exception:
        return Decoded(blocks, None, None)
    return Decoded(blocks, markdown, html)


def _model_missing(exc: OSError) -> bool:
    """Whether a load error means the model is neither cached nor downloadable (R21).

    Transformers reports that as an `OSError` with no `errno`, wrapping huggingface_hub's own
    errno-less error. A real file-system error (a full disk, an unwritable cache) carries an
    `errno`, on the error or on its cause, and is not called a missing model.
    """
    return exc.errno is None and getattr(exc.__cause__, "errno", None) is None


class DoclingEngine:
    """A `DocumentEngine` running Granite Docling V2 500M at the pinned revision."""

    name = "docling"
    model_revision = REVISION
    batch_size = BATCH_SIZE

    def __init__(self, device: str) -> None:
        self._device = _torch_device(device)
        # Model loading may print; stdout stays empty (ADR-0001).
        with contextlib.redirect_stdout(sys.stderr):
            try:
                self._processor = AutoProcessor.from_pretrained(MODEL, revision=REVISION)
                model = AutoModelForImageTextToText.from_pretrained(
                    MODEL, revision=REVISION, dtype=torch.bfloat16
                )
            except OSError as exc:
                if not _model_missing(exc):
                    raise
                raise InputError(MODEL_MISSING_MESSAGE) from exc
            # Batches are padded on the left, so every row's new tokens start together.
            self._processor.tokenizer.padding_side = "left"
            self._model = model.to(self._device).eval()

    def _inputs(self, images: list[Image.Image], fine: bool) -> Any:
        conversations = [
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": image},
                        {"type": "text", "text": PROMPT},
                    ],
                }
            ]
            for image in images
        ]
        return self._processor.apply_chat_template(
            conversations,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
            # Transformers 5 warns on every call if padding is passed outside processor_kwargs.
            processor_kwargs={"fine_route": fine, "padding": True},
        ).to(self._device, dtype=torch.bfloat16)

    def _fine_route(self, image: Image.Image) -> bool:
        """The density router's choice for one page: the fine route for dense pages (D4)."""
        inputs = self._inputs([image], fine=False)
        with torch.inference_mode():
            route = self._model.model.predict_fine_route(
                inputs["pixel_values"], inputs["pixel_attention_mask"]
            )
        return bool(route[0])

    def _generate(self, images: list[Image.Image], fine: bool) -> list[tuple[str, int]]:
        """DocLang text and new-token count for each image, all on one route, in one batch."""
        inputs = self._inputs(images, fine)
        start = inputs["input_ids"].shape[1]
        with torch.inference_mode():
            out = self._model.generate(**inputs, max_new_tokens=TOKEN_CAP, do_sample=False)
        stops = self._stop_tokens()
        results: list[tuple[str, int]] = []
        for row in out[:, start:]:
            # A row that stopped early is filled up to the batch's width after its stop token,
            # with whatever the generation config pads with: keep only what comes before it.
            tokens = row.tolist()
            end = next((i for i, token in enumerate(tokens) if token in stops), len(tokens))
            tokens = tokens[:end]
            text = str(self._processor.decode(tokens, skip_special_tokens=False))
            results.append((text, len(tokens)))
        return results

    def _stop_tokens(self) -> set[int]:
        """Every token generation stops on: the tokenizer's end of text and the model's."""
        configured = self._model.generation_config.eos_token_id
        stops = set(configured) if isinstance(configured, list) else {configured}
        stops.add(self._processor.tokenizer.eos_token_id)
        return {token for token in stops if token is not None}

    def read_pages(self, pages: Sequence[tuple[int, PageImage]]) -> list[PageResult]:
        """Read up to `batch_size` pages: route each, generate each route as one batch (D6).

        Results come back in the order given. A page that hits the cap is `truncated`; one
        whose output won't decode under the cap is `decode_error` (R11, R23).
        """
        images = {number: Image.fromarray(array) for number, array in pages}
        with contextlib.redirect_stdout(sys.stderr):
            routes = {number: self._fine_route(image) for number, image in images.items()}
            results: dict[int, PageResult] = {}
            for fine in (False, True):
                numbers = [number for number, _array in pages if routes[number] is fine]
                if not numbers:
                    continue
                outputs = self._generate([images[n] for n in numbers], fine)
                for number, (doclang, count) in zip(numbers, outputs, strict=True):
                    truncated = count >= TOKEN_CAP
                    decoded = decode(doclang)
                    results[number] = PageResult(
                        number=number,
                        blocks=decoded.blocks if decoded else (),
                        truncated=truncated,
                        decode_error=decoded is None and not truncated,
                        markdown=decoded.markdown if decoded else None,
                        html=decoded.html if decoded else None,
                    )
        return [results[number] for number, _array in pages]
