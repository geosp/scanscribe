"""Turn a Docling `DocumentConverter` JSON result into the frozen text and JSON shapes (task 3.2).

    python converter.py <docling.json> <pages> --text out.txt --json out.json

Run it in the environment that ran `docling convert ... --to json`, with scanscribe installed. It
maps items to blocks exactly as prototype.py does, so the two paths are scored the same way.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from docling_core.types.doc import DoclingDocument

sys.path.insert(0, str(Path(__file__).parent))
from prototype import REVISION, blocks_from  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    parser.add_argument("pages", type=int)
    parser.add_argument("--text", type=Path, required=True)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    doc = DoclingDocument.load_from_json(args.result)
    pages = [
        {"number": n, "truncated": False, "blocks": blocks_from(doc, n, page_no=n)}
        for n in range(1, args.pages + 1)
    ]
    args.text.write_text(
        "\n\n".join(
            f"--- Page {p['number']} ---\n" + "\n".join(b["text"] for b in p["blocks"])
            for p in pages
        ),
        "utf-8",
    )
    document = {
        "schema_version": 1,
        "engine": "docling-converter",
        "model_revision": REVISION,
        "pages": pages,
    }
    args.json.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
