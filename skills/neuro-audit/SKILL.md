---
name: neuro-audit
description: >-
  Evidence-grounded research audit and workflow router for medical imaging.
  Use for MRI research questions, study-design and analysis checks, supplied
  result-table provenance, or routing into Neuro-Audit manuscript review and
  drafting. MRI has the current domain-rule coverage; for CT or ultrasound,
  declare the limited coverage and do not transfer MRI-specific rules.
---

# Neuro Audit

Assess a medical-imaging research question from inspectable project artifacts
and registered external sources. Treat every conclusion as a candidate for
human review.

Read `manifest.yaml`, load every `always_load` item, then use this workflow.

## 1. Establish scope

Identify the modality, research stage, question, supplied artifacts, and desired
output. If modality or task-critical inputs are unknown, state that limitation.
Do not infer a scanner, cohort, acquisition, pipeline, statistic, or venue rule.

Current scientific coverage is MRI-first: fMRI, dMRI, structural MRI,
qMRI/denoising, imaging ML, and connectomics. CT and ultrasound requests may use
the generic evidence discipline, but modality-specific findings are
`not_checked` until validated packs exist. Never apply an MRI rule merely
because no CT/ultrasound rule is available.

## 2. Build the evidence boundary

Load the central source and rule registries when a domain check is requested.
Use a rule only when its applicability matches and its required inputs were
supplied. A missing required input produces `not_checked`, not a negative
finding.

Respect source verification levels:

- `pending`: not usable as external support.
- `identifier_verified`: the publication identity is verified; its semantic
  support for the rule is not yet claimed.
- `content_verified`: the recorded content scope has been reviewed and may
  support the linked rule within its stated limitations.

Do not promote a source or rule to a stronger level from memory.

## 3. Normalize supplied result summaries when needed

For a small UTF-8 CSV or JSON summary table, use
`scripts/ingest_results.py`. The tool creates stable column IDs, preserves raw
cell text, normalizes finite numeric values, and records source and normalized
SHA-256 hashes. Cite a numeric claim by artifact ID, source hash, and `cell_id`.

Do not guess column meaning, map outcomes, calculate missing statistics, or
interpret a value until the user or a validated project profile confirms its
semantics. Do not ingest DICOM, NIfTI, free-text clinical records, or
patient-level tables. Ask the user to provide a de-identified aggregate summary
instead; responsibility for confirming de-identification remains with the user.

## 4. Route the task

- Manuscript criticism or methodological review: follow `neuro-review`.
- Manuscript drafting or revision: follow `neuro-write`.
- Study-design, analysis, or interpretation question: apply only relevant
  registered rules and supplied evidence directly.
- Preprocessing planning: route to `neuro-preprocess`. `neuro-audit` itself
  remains read-only and never receives profile contents, execution authority,
  or imaging volumes. The phase-0 preprocessing workflow stops at dry-run.

## 5. Return an inspectable answer

Separate:

1. scope and evidence received;
2. supported observations with artifact locators;
3. applicable rule IDs and source IDs with their verification level;
4. `not_checked` items and missing inputs;
5. suggested next checks; and
6. limitations and human decisions required.

When returning formal findings, conform to
`../../shared/contracts/finding.schema.json`. A result value uses
`evidence_kind: result_cell`; manuscript text uses exact `excerpt` evidence;
required text that is absent uses `absence` without an invented quote.
