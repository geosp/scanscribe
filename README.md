# scanscribe

OCR scanned PDFs and folders of page images (for example, phone or Kindle screenshots of a book) into page-marked plain text. It has two engines:

- **Paddle** (the default), using [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR). It runs on an NVIDIA GPU when one is available and falls back to the CPU otherwise.
- **Granite Docling** (`--engine docling`), using IBM's [Granite Docling](https://huggingface.co/ibm-granite/granite-docling-v2-500m) model. It reads whole pages into structure (headings, paragraphs, tables, footnotes, equations) and can also write Markdown, JSON or HTML. It needs an NVIDIA GPU on Linux.

## Install

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11 to 3.12. Install exactly one engine build:

```bash
uv sync --extra gpu       # Paddle on an NVIDIA GPU, CUDA 12.6+ driver (Linux or Windows, x86_64)
uv sync --extra cpu       # Paddle on any machine; slower
uv sync --extra docling   # Granite Docling: NVIDIA GPU on Linux, with a driver for CUDA 13.2
```

The three extras conflict on purpose, so an environment holds exactly one of them. The GPU and CPU builds of PaddlePaddle can't be installed together, and Docling's PyTorch would put a second CUDA stack beside Paddle's. To switch engines, run `uv sync` again with the other extra. Docling's PyTorch comes from PyPI, whose Linux wheels bundle CUDA (13.2 with PyTorch 2.15); its Windows wheels have no CUDA, so Docling is Linux-only.

### Engines

| | Paddle (default) | Granite Docling (`--engine docling`) |
| --- | --- | --- |
| Extra | `gpu` or `cpu` | `docling` |
| Device | the first GPU, else the CPU | an NVIDIA GPU only, on Linux |
| Language | `--lang`, default `en` | detected by the model; `--lang` is refused |
| Columns | `--columns N` cuts pages into strips | reads whole pages in reading order; `--columns` above 1 is refused |
| Formats | `text` | `text`, `markdown`, `json`, `html` |
| Structure | none: lines of text | headings, paragraphs, list items, tables, equations, captions, footnotes, page headers and footers |
| Status | supported | supported from 0.3.0 ([evaluation](#docling-evaluation)) |

### Docling evaluation

Granite Docling was scored on 12 self-made test pages whose text and structure are known: English and Spanish, one and two columns, tables, footnotes, equations and phone screenshots. It met every threshold set before the run: a word error rate of 0.39% on the page images and 0.46% on the same pages as a PDF (Paddle: 30%, because it reads across two columns), the same 0.39% and 0.46% of invented words (the limit is 0.5%), no repeated text, every structure measure at 100%, and, on an RTX 3060 12 GB, a peak of 4.29 GiB (4.6 GB) of VRAM at about 0.77 pages/s after a load of under 10 s. These results come from self-made pages only; no real book was scored. Real scanned pages have so far only been read by eye, on a 7-page sample. Full results: [docs/demos/2026-12-08-docling-check](docs/demos/2026-12-08-docling-check/README.md#phase-04-evaluation-and-release).

## Usage

Keep books in `in/` and results in `out/`. Git ignores both folders, so book material stays local. For example:

```text
in/
  my-book.pdf
  my-book/                 # a book as page images, one folder per chapter
    01_introduction/
      page001.jpg
      page002.jpg
    02_chapter_two/
out/                       # scanscribe writes here
```

scanscribe doesn't create missing folders, so create the output folder first:

```bash
mkdir -p out
```

Examples:

```bash
# A PDF
uv run scanscribe in/my-book.pdf -o out/my-book.txt

# One chapter of page images
uv run scanscribe in/my-book/01_introduction -o out/01_introduction.txt

# Pages with two columns, read left column first, then right
uv run scanscribe in/my-book/02_chapter_two --columns 2 -o out/02_chapter_two.txt

# A Spanish chapter
uv run scanscribe in/mi-libro/capitulo_01 --lang es -o out/capitulo_01.txt

# A small or low-quality scan: render PDF pages at a higher resolution
uv run scanscribe in/old-scan.pdf --dpi 300 -o out/old-scan.txt

# Force the CPU, for example while the GPU is busy
uv run scanscribe in/my-book.pdf --device cpu -o out/my-book.txt

# Every chapter of a book, one text file per chapter in out/my-book/
mkdir -p out/my-book
for ch in in/my-book/*/; do
  uv run scanscribe "$ch" -o "out/my-book/$(basename "$ch").txt"
done

# Keep the progress log, for example on a long run
uv run scanscribe in/my-book.pdf -o out/my-book.txt 2> out/my-book.log
```

With the `docling` extra:

```bash
# Page-marked text, as Paddle writes it
uv run scanscribe in/my-book.pdf --engine docling -o out/my-book.txt

# Markdown with page markers, for study tools
uv run scanscribe in/my-book.pdf --engine docling --format markdown -o out/my-book.md

# Every block with its kind, reading order and box, as JSON
uv run scanscribe in/my-book.pdf --engine docling --format json -o out/my-book.json

# HTML, one section per page; a second GPU
uv run scanscribe in/my-book.pdf --engine docling --format html --device gpu:1 -o out/my-book.html
```

Without `-o`, the output goes next to the input and ends in `.txt`, `.md`, `.json` or `.html` by `--format`: `in/my-book.pdf` writes `in/my-book.txt`, and the folder `in/my-book/01_introduction/` writes `in/my-book/01_introduction.txt` (or `01_introduction.md` with `--format markdown`).

Tips:
- **Columns:** `--columns` cuts every page into equal-width strips at the exact middle; it doesn't look for the gap between columns. Run single-column pages, such as a chapter opening, separately without it.
- **Language:** `--lang` takes a PaddleOCR language code such as `en`, `es`, `fr`, `de` or `pt`. The default is `en`, so set it for other languages.
- **Docling's time per page:** a page stops at 8,192 generated tokens. Pages go through the model in batches of 4, and a batch takes as long as its slowest page. On an RTX 3060, a page that ran to that cap took 89 s, against about 1.3 s per page for ordinary pages (0.78 pages/s at about 4.3 GB of GPU memory). A page cut off at the cap, or one whose output can't be read, gets one line on stderr, and its text may be incomplete or missing.
- **Page order:** a folder's pages are read in natural order, so `page2.png` comes before `page10.png`. Files starting with `.` are skipped.

| Option | Default | Meaning |
| --- | --- | --- |
| `input` | | A PDF, or a folder of page images (`.png .jpg .jpeg .tif .tiff .bmp .webp`, hidden files skipped, sorted in natural order: `page2` before `page10`) |
| `-o`, `--output` | next to the input | Output file. A PDF `book.pdf` writes `book.txt`; a folder `Vol.2/` writes `Vol.2.txt` beside it. The suffix follows `--format` |
| `--engine` | `paddle` | `paddle`, or `docling` (needs the `docling` extra and an NVIDIA GPU) |
| `--format` | `text` | `text`; or `markdown`, `json` or `html`, which need `--engine docling` |
| `--lang` | `en` | PaddleOCR language code. Paddle only |
| `--dpi` | `200` | Resolution for rendering PDF pages |
| `--device` | first GPU, else CPU | Paddle: `gpu:0` or `cpu`. Docling: `gpu` or `gpu:N` only |
| `--columns` | `1` | Split each page into N equal-width columns, read left to right. Paddle only |

The chosen device is printed first (`Using device: gpu:0`). Progress and errors go to stderr; stdout stays empty.

### Output

Every format is UTF-8 and marks where each source page starts, with its page number.

**Text** (`--format text`, the default, both engines): each page is a `--- Page N ---` line followed by its text lines, and pages are separated by one blank line:

```text
--- Page 1 ---
first line
second line

--- Page 2 ---
...
```

Docling's text output puts each block on its own line (a whole paragraph is one line), and includes page headers and footers as Paddle reads them. A table's cells are joined by spaces, one row per line.

**Markdown** (`--format markdown`, Docling): a `<!-- page N -->` line before each page, then that page as Markdown, rendered by docling-core. Headings, lists and tables come out as Markdown; italic titles the model marks keep their `*asterisks*`. A page with nothing that could be read, or one docling-core couldn't render, has only its marker; the run names it on stderr.

**HTML** (`--format html`, Docling): one document, with each page in a `<section data-page="N">`.

**JSON** (`--format json`, Docling): every page and block, with each block's page number, reading order, kind and, when the model gives them, heading level, table cells and box. The schema is below.

#### JSON schema (`schema_version: 1`)

```json
{
 "schema_version": 1,
 "engine": "docling",
 "model_revision": "5c755096c2bda47ca448794fb842f758dd959a58",
 "pages": [
  {
   "number": 1,
   "truncated": false,
   "decode_error": false,
   "blocks": [
    {
     "page": 1,
     "order": 1,
     "kind": "heading",
     "text": "The Mill by the River",
     "level": 1,
     "rows": null,
     "bbox": [0.0938, 0.1035, 0.5, 0.1426]
    }
   ]
  }
 ]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | integer | `1` |
| `engine` | string | The engine that read the pages: `docling` |
| `model_revision` | string | The Hugging Face commit of the model, pinned in scanscribe |
| `pages` | array | Every source page, in order |
| `pages[].number` | integer | The source page number, from 1 |
| `pages[].truncated` | boolean | Generation hit the cap of 8,192 tokens; the page's blocks may be incomplete, or empty when the cut-off output couldn't be read |
| `pages[].decode_error` | boolean | The model's output stayed under the cap but couldn't be decoded; the page has no blocks |
| `pages[].blocks` | array | The page's blocks in reading order, page headers and footers included; empty when nothing could be read |
| `blocks[].page` | integer | The page number again, so a flat list of blocks still carries it |
| `blocks[].order` | integer | Reading-order index within the page, from 0 |
| `blocks[].kind` | string | `heading`, `paragraph`, `list_item`, `table`, `equation`, `caption`, `footnote`, `page_header`, `page_footer` or `picture` |
| `blocks[].text` | string | Plain text; LaTeX for an equation; for a table, its cells joined by spaces, one row per line; empty for a picture |
| `blocks[].level` | integer or null | A heading's level, exactly as the model gives it (Granite Docling gives every heading level 1); null for other kinds |
| `blocks[].rows` | array of arrays of strings, or null | A table's cells, row by row; null for other kinds |
| `blocks[].bbox` | array of 4 numbers, or null | The block's box as `[left, top, right, bottom]`, fractions of the page's width and height from its top left corner, rounded to 4 places; null when the model gives none |

Fields are never invented: a level, cell or box appears only when the model produced it. Text is written as UTF-8, not escaped. The example is the second block of a self-made test page. From 0.3.0 the JSON format (`schema_version: 1`) follows semantic versioning, like the library API.

Every page is checked before OCR starts, and the output file is replaced only after every page has been read, so a failed run leaves an existing output untouched.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | An input or engine error: no pages, an unreadable page, a page narrower than `--columns`, a missing OCR engine, no usable NVIDIA GPU for Docling, Docling's model missing while offline, or a failure during OCR. Printed as one `scanscribe: error:` line; set `SCANSCRIBE_DEBUG=1` for a full traceback |
| `2` | A usage error: a bad option value, a missing input, an output path that can't be written or would overwrite the input or one of its pages, `--format markdown`, `json` or `html` without `--engine docling`, or `--columns`, `--lang` or a non-GPU `--device` with `--engine docling` |
| `130` | Interrupted with Ctrl-C |

### First run

The first run downloads PaddleOCR's models, which takes a while. Two first runs started at the same time can collide on that download; let one finish first.

Docling's first run downloads the model's weights (about 1.2 GB) from Hugging Face, at a revision pinned in scanscribe. Page images never leave the machine: the model runs locally. Once the model is cached, runs need no network; to make sure nothing is fetched, set `HF_HUB_OFFLINE=1`:

```bash
HF_HUB_OFFLINE=1 uv run scanscribe in/my-book.pdf --engine docling -o out/my-book.txt
```

If the model isn't cached and Hugging Face can't be reached, scanscribe exits 1 with one line saying to run once with network access. The weights go to the Hugging Face cache, `~/.cache/huggingface/hub` unless `HF_HOME` or `HF_HUB_CACHE` points elsewhere. To see the cached model and delete it:

```bash
uv run hf cache ls
uv run hf cache rm model/ibm-granite/granite-docling-v2-500m
```

Deleting the model's folder by hand may not free the weights: recent versions of `huggingface_hub` keep them in a shared store in the cache, which `hf cache rm` cleans up.

## Use as a library

scanscribe can also be called from Python, for example by an MCP server. Load the engine once and reuse it for every input:

```python
from pathlib import Path

from scanscribe import UsageError, InputError, load_engine, transcribe

engine = load_engine("en", None, on_device=lambda device: print("OCR on", device))


def progress(page: int, total: int) -> None:
    print(f"page {page}/{total}")  # raise any exception here to stop between pages


try:
    text = transcribe(Path("in/my-book.pdf"), engine, dpi=200, columns=1, on_page=progress)
except (UsageError, InputError) as exc:
    print("cannot OCR:", exc)
```

`transcribe` returns the same page-marked text the command writes, with the same defaults. It never prints or writes a file, although PaddleOCR itself logs to stderr. Bad arguments or a missing input raise `UsageError`, and an unreadable page raises `InputError`, both before any OCR. For more control, open the input with `open_source(path, dpi, columns)`, then call `ocr_source(source, engine, on_page)` to get each page's lines.

The public API is exactly the names in `scanscribe.__all__`:

- functions: `transcribe`, `ocr_source`, `open_source`, `format_pages` and `load_engine`;
- types: `PageSource`, `OcrEngine`, `PageImage`, `EngineFactory` and `ProgressCallback`;
- for Granite Docling (see [below](#granite-docling)): the functions `load_document_engine`, `extract`, `extract_source` and `export_document`, and the types `DocumentEngine`, `DocumentEngineFactory`, `DocumentResult`, `PageResult`, `Block`, `BlockKind` and `BBox`;
- the constant `IMAGE_EXTENSIONS`;
- errors: `ScanscribeError`, with its subclasses `UsageError`, `InputError` and `EngineMissingError`.

It follows [semantic versioning](https://semver.org) from `v0.1.0`; everything else is internal. The package ships `py.typed`.

### Granite Docling

With the `docling` extra (`uv sync --extra docling`, NVIDIA GPU on Linux), a second engine reads whole pages into structured results:

```python
from scanscribe import export_document, extract, load_document_engine

engine = load_document_engine(None)  # the first GPU; InputError if there is no usable one
result = extract("in/my-book.pdf", engine, dpi=200, on_page=progress)
text = export_document(result, "text")  # the same page-marked text the command writes
markdown = export_document(result, "markdown")  # or "json" or "html", as --format writes them
for page in result.pages:
    if page.truncated or page.decode_error:
        print("check page", page.number)
```

`extract` returns a `DocumentResult` whose `PageResult`s hold `Block`s (kind, text, reading order, and heading level, table cells and box when the model gives them). Pages are read in batches of 4, so an exception from `on_page` stops the run after at most the batch being read. For more control, open the input with `open_source(path, dpi, 1)` and call `extract_source(source, engine, on_page=...)`.

These names follow semantic versioning from 0.3.0, like the rest of `__all__`: `load_document_engine`, `extract`, `extract_source`, `export_document`, `DocumentEngine`, `DocumentEngineFactory`, `DocumentResult`, `PageResult`, `Block`, `BlockKind` and `BBox`. `scanscribe.EXPERIMENTAL`, the set of public names outside semver, is empty.

Limits:

- **One OCR job per process at a time.** While it runs, the PaddleOCR engine sends the whole process's stdout to stderr, and PDF rendering (pdfium) isn't safe from two threads.
- **No progress during the pre-check.** Every page is checked before the first progress call, so a large folder of images takes a while before page 1.

To depend on scanscribe from another uv project, pin a tag, then copy the engine settings from this repository's `pyproject.toml`: the `cpu` and `gpu` extras, the `[tool.uv] conflicts` rule, the `paddlepaddle-cu126` index and its `[tool.uv.sources]` entry. To offer Docling too, add the `docling` extra and list all three extras in the `conflicts` rule. uv doesn't inherit those settings from a dependency; [docs/integration.md](docs/integration.md) has the details.

```toml
dependencies = ["scanscribe @ git+https://github.com/geosp/scanscribe@v0.3.0"]
```

## Book material

Inputs and outputs are usually copyrighted books. `in/`, `out/`, PDFs and images are ignored by Git; keep them local.
