# Architecture

Neuro-Audit v0.3.0 is a cross-host skill package with one canonical scientific
core, an MRI-first evidence spine, and a separate phase-0 preprocessing control
plane. Platform adapters, audit authority, private execution configuration, and
future data-plane tools remain separate.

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

User invokes neuro-preprocess ─> local/cluster choice
                                  │
                                  └─ cluster selected + profile absent
                                     └─ user-controlled private initializer

Private profile ─> deterministic profile broker ─> aliases + fingerprint only
                                                └─> dry-run plan compiler

No SSH, image read, container run, or Slurm submission exists in phase 0.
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
- `cluster_profile`: opaque per-user SSH/Slurm/path/container allowlists;
- `execution_plan`: alias-only, fingerprinted, non-executable dry-run intent.

All schemas currently use `schema_version: 1.0.0`; breaking changes require a
new version. Only synthetic examples are committed.

### Preprocessing control-plane boundary

`neuro-audit` remains an auditor and cannot access preprocessing profiles or
tools. `neuro-preprocess` may request approved aliases and build a dry-run plan,
but it cannot see the values behind those aliases. The deterministic broker is
the only phase-0 component that reads a cluster profile, and its public status
surface redacts SSH host aliases, remote paths, Slurm account/QoS, and container
locations.

Cluster-profile initialization is lazy: installation and non-preprocessing
workflows never create one. When cluster preprocessing is explicitly selected,
the user runs the interactive initializer in a terminal they control. There is
no show/export interface, no arbitrary profile path, and no overwrite action.

The fixed security policy is distinct from the user profile. Users configure
their permitted roots, scheduler values, containers, and conservative resource
ceilings; they cannot configure away read-only input, disjoint output, alias
resolution, version matching, dry-run state, or human approval.

## Runtime user-data plane

Project, venue, and result data live outside the public package in
`.neuro-audit/`. Discovery order is:

1. explicitly configured `NEURO_AUDIT_HOME`;
2. the nearest `.neuro-audit/` ancestor;
3. otherwise generic rules with missing checks marked `not_checked`.

Profiles and normalized artifacts must validate before a skill relies on them.
No modality, venue rule, column meaning, statistic, or absent method is inferred
from a filename or display label.

Cluster profiles instead live in the user's platform config directory, or the
user-controlled `NEURO_PREPROCESS_HOME`. They are never discovered by walking a
research project tree. POSIX profile files require owner-only permissions.
Windows ACL verification is not yet implemented, so Windows-generated cluster
plans retain a permission blocker.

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

Full-text rule verification, CT/ultrasound domain packs, source-grounded venue
profiles, and live-model regression cases remain future work. The preprocessing
data plane is also deferred: Neuro-Audit does not execute imaging pipelines,
establish SSH, inspect remote data, submit Slurm, crawl sites, or run a
statistics service.
