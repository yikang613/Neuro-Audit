# Contributing to Neuro-Audit

Neuro-Audit is a cross-host skill package with a public scientific framework and
a private runtime data plane. Contributions must preserve that boundary.

## Ground rules

1. **Never commit private content.** No manuscript/project artifacts, real
   runtime venue profiles, result overlays, PDFs, imaging files, or identifiable
   clinical data. Synthetic fixtures must be visibly fictional.
2. **Ground every value.** A statistic must cite a supplied artifact and exact
   locator, or remain an explicit placeholder. A normalized cell proves
   provenance, not correctness or meaning.
3. **Do not overstate source verification.** DOI/PMID matching is
   `identifier_verified`. Use `content_verified` only after reviewing and
   recording the relevant content scope.
4. **Missing means `not_checked`.** Missing inputs are not evidence of a flaw.
   Do not invent manuscript text, project facts, venue requirements, or rule
   applicability.
5. **Respect modality boundaries.** Current domain depth is MRI. Do not adapt an
   MRI rule to CT or ultrasound without field-specific sources, limitations, and
   acceptance cases.
6. **Separate audit from preprocessing.** `neuro-audit` does not execute
   pipelines or read DICOM/NIfTI. `neuro-preprocess` may run only reviewed fixed
   local adapters after plan-specific user approval, or plan a cluster run
   through the private alias boundary. It never inherits the audit skill's
   evidence-reading authority.
7. **Keep local runs private.** Never commit a real local request, plan, approval,
   path, participant label, command/log provenance, image, or derivative.
   Synthetic fixtures must use visibly fictional paths and data.
8. **Clean-room reuse.** Reuse concepts, not differently licensed files.

## Adding a source or rule

- Add source metadata to `shared/evidence/sources.json` and a rule card to
  `shared/evidence/rules.json`.
- State applicability, required inputs, missing-input behavior, limitations,
  human-review requirement, and external-support level.
- Keep identifiers lowercase/canonical and link PMID to its exact PubMed URL.
- Add a negative test for the failure mode the rule or validator prevents.
- Do not commit copyrighted full text. Record only necessary metadata and your
  own concise rule description.

## Adding a workflow

New workflows need a concrete researcher pain point, a narrow input/output
contract, a synthetic or de-identified acceptance case, and a passing test or
behavioral eval. Use `skills/` for canonical host-neutral instructions and keep
platform adapters thin.

## Development checks

```bash
pip install -r requirements.txt
python scripts/lint_no_journal_content.py
python scripts/validate_profile.py --selftest
python scripts/validate_evidence_registry.py
python scripts/validate_pitfall_sources.py
python scripts/run_evals.py --ci
python -m unittest discover -s tests -v
```

Real venue rules belong in a private `.neuro-audit/` profile until a
source-grounded, redistribution-safe public process exists. The journal name
alone is never evidence for a requirement.
