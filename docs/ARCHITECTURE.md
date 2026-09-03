# Architecture

Neuro-Audit v0.1.0 is a cross-host skill package with one canonical scientific
core. The architecture keeps platform integration, domain rules, user data, and
validation separate so the project can grow without duplicating prompts or
claiming safeguards that do not yet exist.

## Components

```text
Claude command adapter ─┐
                       ├─> neuro-write / neuro-review skills
Codex package adapter ──┘              │
                                      ├─ shared scientific core
                                      ├─ versioned data contracts
                                      └─ runtime private overlay

Synthetic cases + committed responses ─> offline grader ─> CI
```

### Platform adapters

`.claude-plugin/` and `commands/` expose the canonical skills to Claude Code.
`.codex-plugin/plugin.json` and `skills/*/agents/openai.yaml` expose the same
skills to Codex-compatible hosts. Adapters contain no separate rigor catalog and
no separate evidence policy.

The skill instructions are host-neutral. If a host supports independent
subagents, review passes can run in parallel. Otherwise the same rubrics run as
separate sequential passes. Parallelism is an execution optimization, not a
correctness requirement.

### Shared core

`shared/core/` contains journal-agnostic invariants, terminology, style
discipline, the 12-rule core catalog, and six MRI modality packs. A request loads
only the modality packs it needs.

`pitfall-provenance.json` records exactly what has been verified. CI checks all
modality modules for contiguous rules and source notes, verifies links to the
registered PubMed/DOI anchors, and reports the remaining identifier-link gap.

### Contracts

`shared/contracts/` contains JSON Schemas for:

- `finding`: candidate concern, severity, status, action, sufficiency, and
  either verbatim excerpt evidence or explicit absence evidence;
- `venue_profile`: declared rules with user or source provenance;
- `project_profile`: modalities, artifact identifiers, terminology, and
  notation.

Schemas use `schema_version: 1.0.0`; breaking changes require a new version.
Synthetic examples are the only profiles committed to this repository.

## Runtime user-data plane

Project and venue data live outside the public package in `.neuro-audit/`.
Discovery order is:

1. an explicitly configured `NEURO_AUDIT_HOME`;
2. the nearest `.neuro-audit/` directory while walking upward;
3. otherwise generic rules with venue-specific checks marked `not_checked`.

Profiles must validate before a skill relies on them. The venue name is display
data, not a lookup key that silently injects remembered journal rules.

## Evidence invariants

- Present problematic text requires a verbatim excerpt from a named artifact.
- Missing required text requires an absence record tied to a declared rule and
  an inspected scope; it cannot carry a fabricated quote.
- Missing evidence is unknown or `not_checked`, not proof of an error.
- Drafting preserves unknown numbers and references as placeholders.
- Reviewer output is advisory and human-confirmed.
- Novelty and significance judgments remain separate from correctness findings.

The current release enforces these invariants in schemas, instructions, and
offline fixtures. It does not intercept every model response at runtime and does
not reconcile manuscript numbers against result files. Those are future
controls, not present capabilities.

## Evaluation boundary

`scripts/run_evals.py` evaluates synthetic prompts/sources and committed response
artifacts. Audit fixtures must validate against the finding schema, and every
excerpt must occur verbatim in the corresponding source. Draft fixtures reject
unapproved numeric literals outside explicit placeholders. Unit tests mutate
fixtures to prove the grader fails on hallucinated quotes and invented numbers.

This is a useful deterministic CI gate, but it is not a live-model benchmark.
Live responses from supported hosts must later be captured and graded using the
same assertions before cross-model performance claims are made.

## Deferred components

`neuro-preprocess`, `neuro-venue`, `neuro-rigor`, and `neuro-litscan` are roadmap
entries, not exposed placeholder skills. The retained `mcp/` and `hooks/`
directories are also nonfunctional placeholders. v0.1.0 does not execute
imaging pipelines, crawl journal sites, run a stats server, or block file writes.
