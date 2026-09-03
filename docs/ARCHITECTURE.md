# Architecture

Neuro-Audit v0.2.0 is a cross-host skill package with one canonical scientific
core and an MRI-first evidence spine. Platform adapters, domain rules, external
sources, project artifacts, and deterministic validation remain separate.

## Components

```text
Claude command adapter ─┐
                       ├─> neuro-audit router ─┬─> neuro-review
Codex package adapter ──┘                      └─> neuro-write
                                  │
                                  ├─ source registry ─> verified identifiers
                                  ├─ rule registry ───> applicability + inputs
                                  ├─ result ingester ─> hash + exact cell IDs
                                  └─ versioned evidence contracts

Synthetic cases + committed responses ─> offline grader ─> CI
```

### Platform adapters

`.claude-plugin/` and `commands/` expose the workflows to Claude Code.
`.codex-plugin/plugin.json` and `skills/*/agents/openai.yaml` expose the same
canonical skills to Codex-compatible hosts. Adapters do not duplicate the
scientific catalog or change the evidence policy.

### Scientific core and registries

`shared/core/` contains host-neutral invariants, terminology, style discipline,
the 12-rule core catalog, and six MRI modality packs. `shared/evidence/`
contains machine-readable source and domain-rule registries.

The registries separate three trust levels:

```text
pending < identifier_verified < content_verified
```

An identifier-verified record establishes publication identity and metadata. It
does not establish that the registered rule accurately paraphrases the full
paper. That stronger claim requires a recorded content scope and
`content_verified`. The six v0.2.0 seed records are identifier-verified only.

`pitfall-provenance.json` maps the six registered seed rules back to their
human-readable MRI modules. CI checks all 72 module entries for contiguous
headings and source notes, then reports the remaining normalization gap.

### Contracts

`shared/contracts/` contains JSON Schemas for:

- `finding`: a candidate concern with exact excerpt, explicit absence, or
  result-cell evidence;
- `source_registry`: bibliographic identifiers and verification state;
- `domain_rule_registry`: applicability, required inputs, evidence policy,
  sources, and limitations;
- `result_artifact`: normalized flat table, source hash, cells, and numeric
  index;
- `evidence_bundle`: versioned links between project artifacts, rules, and
  external sources;
- `venue_profile` and `project_profile`: user-confirmed runtime context.

All schemas currently use `schema_version: 1.0.0`; breaking changes require a
new version. Only synthetic examples are committed.

## Runtime user-data plane

Project, venue, and result data live outside the public package in
`.neuro-audit/`. Discovery order is:

1. explicitly configured `NEURO_AUDIT_HOME`;
2. the nearest `.neuro-audit/` ancestor;
3. otherwise generic rules with missing checks marked `not_checked`.

Profiles and normalized artifacts must validate before a skill relies on them.
No modality, venue rule, column meaning, statistic, or absent method is inferred
from a filename or display label.

## Deterministic result ingestion

`scripts/ingest_results.py` accepts only small UTF-8 CSV files and flat JSON
record arrays. It computes a SHA-256 over the exact source bytes, preserves every
raw scalar cell, creates stable ASCII column IDs, canonicalizes finite decimal
values, and hashes the normalized artifact.

The parser does not:

- infer scientific semantics, units, cohort, or data split;
- compute a statistic or validate the upstream analysis;
- accept nested JSON, imaging volumes, DICOM, clinical free text, or
  patient-level tables.

Consequently a cell locator proves where a reported value came from, not that
the value is scientifically correct.

## Evaluation boundary

Schema validation and unit tests exercise negative cases for fabricated quotes,
unapproved numeric literals, unknown source references, insufficient source
verification, malformed result files, and unstable normalization. The offline
behavioral eval runner grades committed synthetic responses; it is not a
live-model benchmark and does not intercept every host response at runtime.

## Deferred components

Full-text rule verification, CT/ultrasound domain packs, pipeline audit planning,
source-grounded venue profiles, and live-model regression cases remain future
work. Neuro-Audit does not execute imaging pipelines, crawl sites, run a
statistics service, or write-block the host.
