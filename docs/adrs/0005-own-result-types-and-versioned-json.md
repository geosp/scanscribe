---
status: accepted
date: 2026-12-09
supersedes: null
plan: docs/plans/2026-12-08-docling-engine
---

# ADR-0005: Structured results use scanscribe's own types, and the JSON export is a versioned contract

## Context

Granite Docling (issue #19) reads pages into structure: headings, paragraphs, tables, footnotes, equations, with reading order and boxes. Library callers such as `scanscribe-mcp` and `mx-knowledge`, and study tools such as `study-book-chapter`, need that structure through a stable API and a stable file format.

docling-core already has a document model, `DoclingDocument`. Exposing it would tie scanscribe's public API, which ADR-0002 puts under semver, to an upstream schema that changes on its own schedule. It would also put docling-core in the base install, which ADR-0004 keeps engine-free. A model of scanscribe's own costs an adapter that maps the engine's output into it, but the API then depends on no engine.

## Decision

Structured engines return scanscribe's own frozen dataclasses: `DocumentResult`, `PageResult`, `Block`, `BlockKind` and `BBox`, defined in the base install. They never return or expose an engine library's types. The JSON export is a contract identified by `schema_version`, now `1`, documented in the README. A change that breaks a reader of the JSON raises `schema_version` and is a major version (ADR-0002).

## Consequences

- Any later structured engine maps its output into these types and the JSON schema. It leaves `None` in any field it can't fill and never invents structure.
- docling-core and PyTorch stay out of the base install. Callers and the fake engines in tests use the same types with no engine installed.
- Upstream changes to docling-core's model are absorbed in the adapter, not in the public API.
- Adding a block kind or a field is a semver decision. A reader must be able to ignore it, or `schema_version` changes.
- The benchmark kit's `truth.json` uses the same block shape, so `score.py` and the export stay comparable.
