[![eval-gate](https://github.com/yikang613/Neuro-Audit/actions/workflows/eval-gate.yml/badge.svg)](https://github.com/yikang613/Neuro-Audit/actions/workflows/eval-gate.yml)
![license](https://img.shields.io/badge/license-Apache--2.0-blue)
![version](https://img.shields.io/badge/version-0.3.0-385E8D)

# Neuro-Audit

Neuro-Audit is an evidence-grounded AI skill for medical-imaging research. Its
current domain depth is MRI: fMRI, dMRI, structural MRI, qMRI/denoising,
imaging prediction, and connectomics. It helps researchers inspect study logic,
audit manuscripts, and draft from supplied evidence while keeping sources,
numbers, uncertainty, and human decisions visible.

The project exists because a general LLM can produce fluent research advice
without a reliable evidence boundary. Neuro-Audit does not claim to make an LLM
infallible. It makes important claims inspectable and leaves every finding as a
human-reviewed candidate.

## Honest status: v0.3.0

This is an early, usable skill layer with an MRI-first evidence spine.

| Capability | Current state |
|---|---|
| `neuro-audit` research-question and evidence router | Available for Claude Code and Codex-compatible skill hosts |
| `neuro-review` manuscript audit | Available with exact-excerpt and absence evidence |
| `neuro-write` grounded drafting | Available; unsupported values remain placeholders |
| `neuro-preprocess` MRI preprocessing planner | Phase 0: private cluster profiles and opaque dry-run plans only |
| Source and domain-rule registries | 6 MRI seed rules linked to 6 identifier-verified PubMed/DOI records |
| MRI rigor catalog | 12 core pitfalls plus 72 modality-specific rules; 66 still await normalized registry cards |
| CSV/JSON result-summary ingestion | Available with source hash, stable cell IDs, and deterministic numeric normalization |
| Versioned contracts | Evidence/finding/result schemas plus private cluster-profile and dry-run execution-plan schemas |
| Offline contract tests and evals | Available in CI; no hosted model is called |
| CT- or ultrasound-specific rule packs | Not implemented; generic evidence discipline only |
| Full-text source verification | Not implemented for the seed rules; source identity is verified, semantic coverage is not yet claimed |
| Local/WSL pipeline execution | Not implemented; phase 0 stops at a checklist/dry-run |
| ACCRE/Slurm submission or remote data access | Not implemented; no SSH, `sbatch`, or remote inspection occurs |
| Automatic journal/literature crawling | Not implemented |

## Evidence model

Neuro-Audit maintains two independent evidence chains:

1. **External evidence:** a domain rule links to a versioned source record.
   `identifier_verified` proves that the DOI/PMID record matches the cited
   publication. Only `content_verified` would mean that a recorded content scope
   was reviewed for semantic support. v0.2.0 deliberately makes no such claim.
2. **Project evidence:** an observation links to a supplied artifact. Manuscript
   concerns use an exact excerpt or an explicit absence. Numeric results use the
   result artifact's source hash and exact cell ID.

Missing evidence remains `unknown` or `not_checked`; it is not converted into a
finding. Result ingestion preserves values but does not infer a column's
scientific meaning or verify the upstream analysis.

## First workflow

Ask `neuro-audit` a study-design, analysis, interpretation, or manuscript
question and provide only the de-identified artifacts needed for it. The skill
states the modality coverage, selects applicable registered rules, routes
manuscript work to `neuro-review` or `neuro-write`, and reports supported
observations separately from checks it could not complete.

To normalize a small UTF-8 aggregate result table:

```bash
python scripts/ingest_results.py summary.csv --output .neuro-audit/results/summary.json
python scripts/validate_profile.py .neuro-audit/results/summary.json --kind result_artifact
```

Supported JSON is a non-empty array of flat objects or
`{"records": [...]}`. Nested JSON, duplicate CSV headers, non-finite numbers,
unsupported encodings, and inputs over 10 MiB fail closed. Do not provide DICOM,
NIfTI, free-text clinical records, or patient-level tables.

Runtime project, venue, and result data belong in a private `.neuro-audit/`
overlay. The repository ignores that directory and CI rejects committed PDFs
and common private-profile paths.

## Preprocessing safety boundary

`neuro-preprocess` is separate from the read-only audit workflows. It is
activated only when a user requests MRI preprocessing. A cluster profile is not
created at install time or during ordinary Neuro-Audit use: initialization is
offered only after the user selects cluster execution and no suitable profile
exists.

Each user supplies their own SSH alias, approved input/output roots, Slurm
settings, resource ceilings, and container aliases through an interactive
initializer. The resulting profile lives in the user's private config home,
not this repository. The skill must not read it with a generic file tool; the
broker returns only aliases, ceilings, a permission state, and a fingerprint.

```bash
python scripts/manage_cluster_profile.py init accre
python scripts/manage_cluster_profile.py status accre
```

The initializer must be run by the user in a terminal they control and never
accepts credentials or PHI. Phase 0 can compile an alias-only execution plan,
but every plan remains `dry_run` and blocked from submission.

If the user's reviewed SSH configuration gives `Host accre` the intended tunnel
or connection-reuse behavior, the user may manually run:

```bash
ssh -fN accre
```

This is a user-specific connection prerequisite, not a command for the skill to
execute. Neuro-Preprocess never reads SSH configuration or credentials.

## Repository layout

```text
.claude-plugin/                 Claude Code package metadata
.codex-plugin/                  Codex package metadata
commands/                       thin Claude command adapters
skills/                         canonical host-neutral workflows
shared/core/                    MRI invariants and rigor catalog
shared/evidence/                versioned source and domain-rule registries
shared/contracts/               evidence, private-profile, and dry-run schemas
scripts/                        ingestion, validation, firewall, and evals
tests/                          deterministic contract and normalization tests
```

Platform adapters contain no separate scientific logic. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the trust boundaries.

## Validation

```bash
pip install -r requirements.txt
python scripts/lint_no_journal_content.py
python scripts/validate_profile.py --selftest
python scripts/validate_evidence_registry.py
python scripts/validate_pitfall_sources.py
python scripts/run_evals.py --ci
python -m unittest discover -s tests -v
```

## Next development step

Implement a local/WSL single-subject fMRIPrep/MRIQC pilot behind a deterministic
tool adapter. It must consume an approved plan, mount BIDS input read-only,
write only to a new derivatives/run directory, and produce provenance and QC
artifacts. ACCRE script rendering remains deferred until that pilot passes.

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
