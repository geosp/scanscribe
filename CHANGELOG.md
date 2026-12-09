# Changelog

Notable changes to scanscribe, newest first. The library API follows [semantic versioning](https://semver.org) from `v0.1.0`; see [README.md](README.md#use-as-a-library). Releases before this file are the `v0.1.0` and `v0.2.0` tags.

## Unreleased

Granite Docling as a second, experimental engine ([#19](https://github.com/geosp/scanscribe/issues/19)).

### Added

- `--engine paddle|docling`. Paddle stays the default and works as before. `docling` runs IBM's Granite Docling model on an NVIDIA GPU under Linux and reads whole pages into structure: headings, paragraphs, list items, tables, equations, captions, footnotes, page headers and footers. See [Engines](README.md#engines).
- A third install extra, `docling`, which conflicts with `cpu` and `gpu`: an environment holds exactly one engine. A project that depends on scanscribe and offers Docling adds its own `docling` extra and lists all three extras in its `conflicts` rule; one that stays on Paddle keeps its two-extra rule. See [docs/integration.md](docs/integration.md).
- `--format text|markdown|json|html`. `text` stays the default and works with both engines; the other three need `--engine docling`. Without `-o`, the output ends in `.txt`, `.md`, `.json` or `.html` by format. Every format marks each source page with its number. See [Output](README.md#output).
- The JSON export's `schema_version: 1`, documented in the README.
- Library functions and types for the Docling engine: `load_document_engine`, `extract`, `extract_source`, `export_document`, `DocumentEngine`, `DocumentEngineFactory`, `DocumentResult`, `PageResult`, `Block`, `BlockKind` and `BBox`. They are **experimental**, listed in `scanscribe.EXPERIMENTAL`, and may change in a minor version until Docling is marked supported. See [Granite Docling](README.md#granite-docling-experimental).
- Docling caps each page at 8,192 generated tokens and reports a page cut off at the cap, or one whose output can't be read, in one stderr line.
- Docling's model is pinned to one revision and cached by Hugging Face; once cached, runs work offline. See [First run](README.md#first-run).

### Changed

- With `--engine docling`, a cancel raised from the progress callback stops after the batch of up to 4 pages being read, not after the current page. Paddle still stops between pages. See the draft [ADR-0004](docs/adrs/0004-second-engine-and-experimental-api.md).
