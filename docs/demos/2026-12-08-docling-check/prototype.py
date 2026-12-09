"""Phase 01 prototype: run Granite Docling V2 500M on a PDF or image folder (D4, D6).

Run it in a throwaway environment that holds the model stack and scanscribe's base install
(notes.md#upstream-facts-to-verify), never in the project's locked environment:

    python prototype.py <input> --device cuda [--cap 8192] [--batch 1] \
        [--text out.txt] [--json out.json]

It opens the input with scanscribe's `open_source` (check-first, 200 DPI, one column), runs the
density router and greedy generation per page, decodes DocLang with docling-core, and writes the
text and JSON formats frozen in notes.md#d2. Like the CLI, it prints `Using device:` and
`Processing page N...` on stderr, so measure.py can time it, and one line per truncated or
undecodable page (R18, R23). Docling is GPU-only (D8), so `--device` takes only `cuda`.
With `--batch K`, pages are generated K at a time, grouped by route. `--force-cap` suppresses the
end token so every page runs to the cap, which times the worst case (D6).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import torch
from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
from docling_core.types.doc import ContentLayer, DoclingDocument
from docling_core.types.doc.base import CoordOrigin
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

from scanscribe import format_pages, open_source

MODEL = "ibm-granite/granite-docling-v2-500m"
REVISION = "5c755096c2bda47ca448794fb842f758dd959a58"

KINDS = {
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


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


class Prototype:
    def __init__(self, device: str, cap: int, force_cap: bool = False) -> None:
        self.device = device
        self.cap = cap
        self.force_cap = force_cap
        self.processor = AutoProcessor.from_pretrained(MODEL, revision=REVISION)
        self.processor.tokenizer.padding_side = "left"
        model = AutoModelForImageTextToText.from_pretrained(
            MODEL, revision=REVISION, dtype=torch.bfloat16
        )
        self.model = model.to(device).eval()

    def _inputs(self, images: list[Image.Image], fine: bool) -> Any:
        conversations = [
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": im},
                        {"type": "text", "text": "<doclang>"},
                    ],
                }
            ]
            for im in images
        ]
        return self.processor.apply_chat_template(
            conversations,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
            padding=True,
            processor_kwargs={"fine_route": fine},
        ).to(self.device, dtype=torch.bfloat16)

    def route(self, image: Image.Image) -> bool:
        inputs = self._inputs([image], fine=False)
        with torch.inference_mode():
            return bool(
                self.model.model.predict_fine_route(
                    inputs["pixel_values"], inputs["pixel_attention_mask"]
                )[0]
            )

    def generate(self, images: list[Image.Image], fine: bool) -> list[tuple[str, int]]:
        """DocLang text and new-token count for each image, all on one route."""
        inputs = self._inputs(images, fine)
        start = inputs["input_ids"].shape[1]
        with torch.inference_mode():
            out = self.model.generate(
                **inputs,
                max_new_tokens=self.cap,
                min_new_tokens=self.cap if self.force_cap else 0,
                do_sample=False,
            )
        eos = self.processor.tokenizer.eos_token_id
        pad = self.processor.tokenizer.pad_token_id
        results = []
        for row in out[:, start:]:
            tokens = [t for t in row.tolist() if t != pad]
            if tokens and tokens[-1] == eos:
                tokens = tokens[:-1]
            text = self.processor.decode(tokens, skip_special_tokens=False)
            results.append((text, len(tokens)))
        return results


def blocks_from(
    doc: DoclingDocument, number: int, page_no: int | None = None
) -> list[dict[str, Any]]:
    """Our blocks for one page: all of `doc`, or only its page `page_no`."""
    layers = set(ContentLayer)
    blocks: list[dict[str, Any]] = []
    for item, _depth in doc.iterate_items(included_content_layers=layers, page_no=page_no):
        label = str(getattr(item, "label", ""))
        label = label.split(".")[-1].lower()
        text = getattr(item, "text", "") or ""
        # A label D2 doesn't name (code, reference, checkbox_*) keeps its text as a paragraph.
        kind = KINDS.get(label, "paragraph" if text else None)
        if kind is None:
            continue
        rows = None
        if kind == "table":
            rows = [[cell.text for cell in row] for row in item.data.grid]
            text = "\n".join(" ".join(row) for row in rows)
        bbox = None
        if item.prov:
            prov = item.prov[0]
            size = doc.pages[prov.page_no].size
            box = prov.bbox
            if box.coord_origin == CoordOrigin.BOTTOMLEFT:
                box = box.to_top_left_origin(page_height=size.height)
            bbox = [
                round(box.l / size.width, 4),
                round(box.t / size.height, 4),
                round(box.r / size.width, 4),
                round(box.b / size.height, 4),
            ]
        blocks.append(
            {
                "page": number,
                "order": len(blocks),
                "kind": kind,
                "text": text,
                "level": getattr(item, "level", None) if kind == "heading" else None,
                "rows": rows,
                "bbox": bbox,
            }
        )
    return blocks


def decode(doclang: str, number: int) -> list[dict[str, Any]] | None:
    """The page's blocks, or None when docling-core can't decode the output (R11, R23).

    Any error from decoding or from reading the decoded items counts, not only `ValueError`.
    """
    try:
        return blocks_from(DocLangDocDeserializer().deserialize_str(doclang), number)
    except Exception:
        return None


def text_format(pages: list[dict[str, Any]]) -> str:
    """The text format (D3): `format_pages` over each page's block texts, in reading order."""
    return format_pages([[b["text"] for b in p["blocks"]] for p in pages])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--device", choices=["cuda"], default="cuda")
    parser.add_argument("--cap", type=int, default=8192)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--text", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--stats", type=Path, help="per-page token counts and times, as JSON")
    parser.add_argument(
        "--force-cap", action="store_true", help="never stop before the cap, to time the worst case"
    )
    args = parser.parse_args()

    with open_source(args.input, dpi=args.dpi, columns=1) as source:
        engine = Prototype(args.device, args.cap, args.force_cap)
        log("Using device: gpu:0")
        total = len(source)
        images = iter(source.images())
        pages: list[dict[str, Any]] = []
        stats: list[dict[str, Any]] = []
        number = 0
        while number < total:
            group: list[tuple[int, Image.Image, bool]] = []
            for _ in range(min(args.batch, total - number)):
                number += 1
                log(f"Processing page {number}...")
                image = Image.fromarray(next(images))
                group.append((number, image, engine.route(image)))
            for fine in (False, True):
                members = [g for g in group if g[2] == fine]
                if not members:
                    continue
                started = time.monotonic()
                outputs = engine.generate([g[1] for g in members], fine)
                seconds = time.monotonic() - started
                for (page_number, _image, _fine), (doclang, count) in zip(
                    members, outputs, strict=True
                ):
                    truncated = count >= args.cap
                    blocks = decode(doclang, page_number)
                    decode_error = blocks is None and not truncated
                    if truncated:
                        log(f"Page {page_number} was cut off at the token cap.")
                    elif decode_error:
                        log(f"Page {page_number} could not be decoded.")
                    pages.append(
                        {
                            "number": page_number,
                            "truncated": truncated,
                            "decode_error": decode_error,
                            "blocks": blocks or [],
                        }
                    )
                    stats.append(
                        {
                            "page": page_number,
                            "fine_route": fine,
                            "new_tokens": count,
                            "truncated": truncated,
                            "decoded": blocks is not None,
                            "group_seconds": round(seconds, 2),
                            "group_size": len(members),
                        }
                    )
    pages.sort(key=lambda p: p["number"])
    stats.sort(key=lambda s: s["page"])
    if args.text:
        args.text.write_text(text_format(pages), "utf-8")
    if args.json:
        document = {
            "schema_version": 1,
            "engine": "docling",
            "model_revision": REVISION,
            "pages": pages,
        }
        args.json.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", "utf-8")
    if args.stats:
        args.stats.write_text(json.dumps(stats, indent=1) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
