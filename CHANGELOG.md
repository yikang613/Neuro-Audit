# Changelog

All notable changes to Neuro-Audit are documented here. The project follows
[Semantic Versioning](https://semver.org/) while its public contracts stabilize.

## [Unreleased]

### Added

- A live-model seeded-flaw benchmark for `neuro-review`
  (`benchmark/seeded_flaws/`, `scripts/run_seeded_benchmark.py`) with a
  no-plugin baseline arm. It is not part of CI.

### Removed

- The `neuro-preprocess` skill, its local/cluster scripts, contracts, and tests.
  Neuro-Audit is an auditor and no longer ships execution code. The removed
  work is kept on the `neuro-preprocess` branch.

### Changed

- Shortened the README.

## [0.4.0] - 2026-09-03

### Added

- A deterministic local/WSL single-subject MRIQC/fMRIPrep adapter for Docker,
  Apptainer, and Singularity with no arbitrary command surface.
- Versioned local request, immutable plan, and private run-provenance contracts.
- Structural BIDS preflight, participant inventory fingerprinting, pinned
  container and validator version gates, and a required JSON validator artifact.
- Exact plan-specific user approval, input revalidation, read-only
  BIDS/TemplateFlow mounts, network/telemetry disablement, and new output/work
  directories.
- Synthetic end-to-end tests using a fake executor, including tampering,
  missing-validation-report, digest, redaction, and Windows ACL failure cases.

### Changed

- Local execution is available only from a Linux/WSL user context; native
  Windows approval/execution fails closed until private ACL verification exists.
- Cluster support remains at Phase 0: private profile and opaque dry-run plan,
  with no SSH, Slurm rendering, submission, or remote data access.

## [0.3.0] - 2026-09-03

### Added

- A separate `neuro-preprocess` skill with an explicit local/cluster routing
  boundary and a phase-0 dry-run-only capability.
- Private, per-user cluster-profile and opaque execution-plan contracts.
- An on-demand interactive profile initializer with private writes, no
  overwrite path, and a redacted status interface.
- A deterministic plan compiler that enforces approved aliases, application
  versions, resource ceilings, read-only input, no overwrite, and mandatory
  blockers before submission.
- Negative tests for path overlap, filesystem roots, arbitrary SSH fields,
  profile disclosure, resource escalation, and plan tampering.

### Changed

- Cluster profiles are created only when the user invokes `neuro-preprocess`,
  selects cluster execution, and lacks a suitable profile.
- `neuro-audit` remains a read-only auditor and routes preprocessing planning to
  the separate skill without receiving its private profile or authority.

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
