# Architecture decision records

ADRs record decisions that should outlive the plan that made them. `impl-plan` proposes them when a plan closes and writes them from its ADR template as `NNNN-<slug>.md`, numbered one past the highest existing ADR.

- Never edit an accepted ADR. A changed decision gets a new ADR that supersedes it.
- Smaller decisions, and decisions made outside a plan, go in the [decision log](../decision-log.md).

- [ADR-0001](0001-ocr-engine-behind-an-interface.md) (superseded by ADR-0004): keep the OCR engine behind an interface and import it only when OCR starts.
- [ADR-0002](0002-public-library-api.md): the public library API is exactly `scanscribe.__all__`, versioned with semver from `v0.1.0`.
- [ADR-0003](0003-mcp-server-in-a-separate-repository.md): the MCP server lives in a separate `scanscribe-mcp` repository that pins a scanscribe tag.
- [ADR-0004](0004-second-engine-and-experimental-api.md): two engine interfaces, experimental public names and batch-level cancellation; supersedes ADR-0001 and amends ADR-0002.
- [ADR-0005](0005-own-result-types-and-versioned-json.md): structured results use scanscribe's own types, and the JSON export is a contract versioned by `schema_version`.
