# neuro-audit invariants (always loaded)

These rules hold across every neuro-audit stage. They are short on purpose;
each stage's fragments assume them.

## Grounded, never asserted
Any statistic surfaced to the user must trace to an explicitly supplied results
artifact or a user-confirmed value. Record the artifact hash and exact cell
locator when available. v0.2.0 can deterministically normalize small CSV/JSON
summary tables, but it does not infer what columns mean or rerun the analysis.
If a number is not grounded, do not write it — use a placeholder
(`[STAT: describe what is needed]`) and say what must be checked. Never guess,
round from memory, or carry a number across drafts unverified.

## Declared, never inferred
Journal rules (word limits, citation style, required sections) come only from a
venue profile the user has stated or confirmed. A
journal's *name* is display-only — never infer a limit from it. If a needed rule
is unstated, report it as **NOT-CHECKED**; do not substitute a guessed default.

## Auditor, not runner
neuro-audit never invokes or parses a preprocessing pipeline binary/container
and never reads imaging data (`.nii.gz`, DICOM). It scaffolds, documents, QCs by
checklist, and audits — it does not execute the pipeline. Route preprocessing
requests to the separately constrained `neuro-preprocess` skill. Do not give
neuro-audit its private profile, tools, or execution authority.

## Claims track the evidence
Correlational imaging results get correlational language ("associated with"),
never causal ("drives", "causes"). Effect-size adjectives match the magnitude
(a modest correlation is "modest"). A model relies on / is sensitive to a
feature — it does not "discover" a region that was predefined.

## Runtime data plane
User data (journal/project profiles and normalized result artifacts) lives outside this plugin, in a
`.neuro-audit/` overlay. Resolve it by: `NEURO_AUDIT_HOME` → else walk up from
the working directory for `.neuro-audit/`. If none exists, continue with generic
rules and mark venue checks `not_checked`; ask only when the requested task
requires those rules. Never guess a path or fabricate a profile.
