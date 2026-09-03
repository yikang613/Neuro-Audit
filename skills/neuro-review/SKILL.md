---
name: neuro-review
description: >-
  Audits MRI and neuroimaging manuscript sections for methodological rigor,
  statistical validity, biological overclaim, coherence, style, and declared
  venue compliance. Use when the user explicitly names neuro-audit or asks to
  use neuro-review. Returns structured, evidence-linked candidate findings and
  never edits the manuscript silently.
---

# Neuro Review

Audit a manuscript with the shared Neuro-Audit rules. Treat every result as a
candidate for human review, not as an authoritative verdict.

Read `manifest.yaml` first, then follow this workflow.

## 1. Load the shared rules

Load every file in `manifest.yaml` under `always_load`. When assessing methods,
also load `../../shared/core/rigor-pitfall-catalog.md` and only the modality packs
that match the manuscript. Do not load unrelated modality packs.

## 2. Establish the audit scope

Identify the supplied artifact, section, paper type, and modality or modalities.
State these detected values briefly so the user can correct them. Do not infer
facts that are not present in the supplied artifact or a user-confirmed project
profile.

Resolve runtime profiles in this order:

1. `NEURO_AUDIT_HOME`, if explicitly configured.
2. The nearest `.neuro-audit/` directory found while walking upward from the
   working directory.
3. If neither exists, continue with the generic rules and mark venue-specific
   checks `not_checked`; ask for a profile only when venue compliance is central
   to the request.

Validate any runtime profile with `scripts/validate_profile.py` before relying
on it. A missing or invalid value remains unknown.

## 3. Run independent review passes

Use the reviewer selection in `static/core/panel-weights.md`. When the host
supports independent subagents, run the selected passes in parallel and give
each reviewer only the draft and rules it needs. Otherwise, perform separate
fresh passes sequentially. Keep the generation context distinct from the audit
context whenever the host makes that possible.

The methodology and biological-claims passes must apply the shared pitfall
catalog before free-form editorial observations. Free-form novelty and
significance judgments are out of scope.

## 4. Enforce the finding contract

Return findings conforming to
`../../shared/contracts/finding.schema.json`.

- For a statement that is present and problematic, use `evidence_kind: excerpt`
  and quote the smallest exact span from the source. The quote must be found
  verbatim in the referenced artifact.
- For required information that is absent, use `evidence_kind: absence`, name
  the declared rule that makes it required, and record the scope inspected.
  Never fabricate a quotation for missing text.
- A venue requirement is enforceable only when it is in a validated,
  user-confirmed or source-grounded venue profile.
- Unsupported concerns are omitted from findings and listed separately as
  `not_checked`; they are not upgraded into findings.
- Do not assert a new statistic or citation from memory.

## 5. Synthesize without hiding disagreement

Present the selected review passes, a prioritized finding list, reviewer
agreements or disagreements, checks that passed, and checks left `not_checked`.
Include data-sufficiency limitations. Reviewers remain read-only unless the user
separately asks for revisions.

For a pre-submission screen, optionally load
`static/core/desk-reject-screen.md`; keep its scope/novelty assessment clearly
separate from evidence-backed correctness findings.
