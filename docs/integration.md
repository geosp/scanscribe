# Integrating with scanscribe

For the owners of tools that use scanscribe's output or call its library: what each one uses
today, what to copy into a project that depends on scanscribe, and how to adopt the Granite
Docling engine. The [README](../README.md) is the reference for the command, the formats and the
JSON schema.

## Who uses scanscribe

| Tool | How it uses scanscribe | Today |
| --- | --- | --- |
| `scanscribe-mcp` | Python library, pinned to a Git tag ([ADR-0003](adrs/0003-mcp-server-in-a-separate-repository.md)) | `v0.2.0`, Paddle only |
| `mx-knowledge` | Python library | not recorded here |
| `study-book-chapter` (Skill Central) | reads a chapter as Markdown or plain text | scanscribe's page-marked text |

`scanscribe-mcp` at `v0.2.0` calls `load_engine`, `open_source`, `ocr_source` and
`format_pages`, and uses `IMAGE_EXTENSIONS`, `OcrEngine`, `PageImage`, `PageSource` and
`ScanscribeError`. These names are all in the stable API: they follow semver from `v0.1.0`
([ADR-0002](adrs/0002-public-library-api.md)), and the Docling work changes none of them.

## Pin a tag and copy the uv settings

Depend on scanscribe through a Git tag, never a branch. uv doesn't inherit extras,
`[tool.uv] conflicts`, indexes or `[tool.uv.sources]` from a dependency, so a project that depends
on scanscribe copies them from the tag it pins.

Up to `v0.2.0` there are two extras. The Docling engine adds a third, `docling`, first in the tag
after `v0.2.0` (planned as `v0.3.0`).

- **A project that stays on Paddle** keeps its `cpu` and `gpu` extras and its two-extra
  `conflicts` rule when it moves to that tag. Its lock then holds no PyTorch or docling-core.
- **A project that offers Docling** adds its own `docling` extra and lists all three extras in one
  `conflicts` rule, so that an environment never gets Docling beside a Paddle build:

```toml
[project.optional-dependencies]
cpu = ["scanscribe[cpu] @ git+https://github.com/geosp/scanscribe@<tag>"]
gpu = ["scanscribe[gpu] @ git+https://github.com/geosp/scanscribe@<tag>"]
docling = ["scanscribe[docling] @ git+https://github.com/geosp/scanscribe@<tag>"]

[tool.uv]
conflicts = [
    [{ extra = "cpu" }, { extra = "gpu" }, { extra = "docling" }],
]

[[tool.uv.index]]
name = "paddlepaddle-cu126"
url = "https://www.paddlepaddle.org.cn/packages/stable/cu126/"
explicit = true

[tool.uv.sources]
paddlepaddle-gpu = { index = "paddlepaddle-cu126" }
```

The `docling` extra needs no index of its own: PyTorch comes from PyPI, whose Linux wheels bundle
CUDA (its Windows wheels have none, so Docling runs only on an NVIDIA GPU under Linux). Both cases
were checked with `uv lock` on minimal projects on 2026-12-08, and uv refuses `--extra cpu
--extra docling` under the three-extra rule. Check the pinned tag's `pyproject.toml` for the exact
lines; it is the source of truth.

## One job per process

Run one OCR job at a time in each process, whichever engine it uses:

- While it reads pages, the Paddle engine sends the whole process's standard output to standard
  error, and PDF rendering (pdfium) isn't safe from two threads.
- Load an engine once (`load_engine` or `load_document_engine`) and reuse it for every job in that
  process; loading is slow, and Docling's model holds about 4.3 GB of GPU memory while reading
  batches of 4 pages.
- A server that runs jobs in parallel runs them in separate processes.

Cancelling works by raising an exception from the `on_page` progress callback. With Paddle the job
stops before the next page. With Docling, pages are read in batches of 4, so the job stops after
the batch being read; a batch takes as long as its slowest page, which is at most about 90 s on an
RTX 3060 for a page that runs to the token cap. A server's watchdog should allow for that.

## Adopting the Docling engine

The Docling names are **experimental** (listed in `scanscribe.EXPERIMENTAL`) and may change in a
minor version until the README calls Docling supported. A caller that adopts them should pin an
exact tag and expect to adjust its code when it moves to a newer one.

The Docling path mirrors the Paddle one:

| Step | Paddle (stable) | Docling (experimental) |
| --- | --- | --- |
| Load the engine once | `load_engine(lang, device, on_device=...)` | `load_document_engine(device, on_device=...)` |
| Open and pre-check the input | `open_source(path, dpi, columns)` | `open_source(path, dpi, 1)` |
| Read the pages | `ocr_source(source, engine, on_page)` returns lines per page | `extract_source(source, engine, on_page=...)` returns a `DocumentResult` |
| Write the output | `format_pages(pages)` | `export_document(result, "text" \| "markdown" \| "json" \| "html")` |

A caller should also report the pages Docling flags: `page.truncated` (cut off at the token cap;
its text may be incomplete) and `page.decode_error` (the output couldn't be read; the page is
empty). Errors are the same classes as for Paddle: `UsageError` and `InputError` before any page
is read, `EngineMissingError` when the `docling` extra isn't installed, and `InputError` when no
NVIDIA GPU is usable or the model isn't cached and Hugging Face can't be reached.

## Which format `study-book-chapter` should read

`study-book-chapter` takes a chapter as Markdown or plain text and rebuilds its structure. Give it:

- **With Docling: `--format markdown`.** Headings, list items, tables and footnotes arrive as
  Markdown instead of being rebuilt from flat lines. Each source page starts with a
  `<!-- page N -->` line, so page references survive.
- **With Paddle: the default text format**, as today. Each page starts with `--- Page N ---`.

```bash
uv run scanscribe in/my-book/03_chapter --engine docling --format markdown -o out/03_chapter.md
```

What the Markdown still contains, which the skill must handle:

- **Running heads and page numbers.** Page headers and footers are kept, one block each, at the
  top and bottom of each page, so they can be dropped or used to check page numbers.
- **Italic titles.** The model marks italics, such as book titles, with `*asterisks*` inside the
  text. They are emphasis, not structure.
- **Headings all at one level.** Granite Docling gives every heading level 1 (written as `##`
  by docling-core), so the chapter's heading hierarchy must still be inferred.
- **Pages cut off, unreadable or unrendered.** Such a page has its marker and little or no text,
  and the run printed a line about it on stderr; check those pages in the source.

The JSON format suits tools that need each block's kind, reading order or box on the page; a
study guide needs the Markdown.
