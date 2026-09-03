# Changelog

All notable changes to Neuro-Audit are documented here. The project follows
[Semantic Versioning](https://semver.org/) while its public contracts stabilize.

## [Unreleased]

## [0.2.0] - 2026-09-03

### Added

- A unified `neuro-audit` research-question router with explicit MRI-first and
  CT/ultrasound coverage boundaries.
- Versioned source-registry, domain-rule, evidence-bundle, and normalized-result
  contracts with synthetic fixtures.
- A central registry containing six identifier-verified MRI source records and
  six seed rule cards; no full-text semantic verification is claimed.
- Deterministic ingestion for small, flat UTF-8 CSV/JSON result summaries with
  source hashing, stable cell IDs, decimal normalization, and fail-closed input
  validation.
- Cross-reference and negative tests for registry verification levels, unknown
  sources, malformed inputs, and deterministic result normalization.

### Changed

- Extended findings with cell-level result evidence.
- Refactored MRI pitfall provenance to reference the central evidence registry
  instead of duplicating bibliographic records.
- Updated both platform adapters and public documentation to describe only the
  implemented v0.2.0 capability boundary.

## [0.1.0] - 2026-09-02

### Added

- Codex plugin metadata and per-skill UI metadata alongside the existing Claude
  Code adapter.
- Versioned JSON Schemas for findings, venue profiles, and project profiles,
  including separate excerpt and absence evidence contracts.
- Machine-executable offline evals for evidence-linked review output and
  placeholder-preserving drafting.
- Unit tests that prove fabricated quotes and unapproved numeric literals fail.
- MRI pitfall provenance validation covering 72 modality rules and one
  PubMed/DOI-verified anchor source per modality.

### Changed

- Made `neuro-review` and `neuro-write` host-neutral canonical skills.
- Moved shared scientific resources outside `skills/` so plugin hosts expose
  only implemented skills.
- Replaced capability claims for planned MCP, hooks, automatic grounding, and
  live-model evals with explicit current limitations.

## [0.0.1] - 2026-08-31

### Added

- Initial Claude Code plugin scaffold and Apache-2.0 public/private boundary.
- Journal-agnostic `neuro-write` and `neuro-review` prompt workflows.
- Twelve core neuroimaging rigor pitfalls and six MRI modality modules.
- Content-firewall and initial CI scaffolding.
