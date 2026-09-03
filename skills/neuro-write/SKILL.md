---
name: neuro-write
description: >-
  Drafts or revises MRI and neuroimaging manuscript sections using explicit
  project evidence, placeholders for ungrounded statistics and citations, and
  user-confirmed venue rules. Use when the user explicitly names neuro-audit or
  asks to use neuro-write. Supports Methods, Results, Discussion, Abstract,
  Introduction, and Conclusion sections.
---

# Neuro Write

Draft neuroimaging prose without inventing study facts, statistics, citations,
or journal requirements.

Read `manifest.yaml` first, then follow this workflow.

## 1. Load only the relevant rules

Load every path in `manifest.yaml` under `always_load`. Detect the requested
section, paper type, modality, and target venue. Load the generic journal
fragment unless the request explicitly uses the synthetic `example` fixture.
Load on-demand references only when their listed condition applies.

## 2. Resolve and validate runtime evidence

Resolve `.neuro-audit/` from `NEURO_AUDIT_HOME` or the nearest ancestor of the
working directory. If no overlay exists, continue with generic discipline rules
and mark venue-specific constraints `not_checked`.

Validate project and venue profiles with `scripts/validate_profile.py`. Apply
rules in this order:

1. Shared scientific integrity rules.
2. Validated, user-confirmed venue rules.
3. User-confirmed project terminology and notation.
4. Optional style preferences that do not conflict with the above.

The venue name alone is never a source of venue rules.

## 3. Draft with explicit provenance

- Use only facts present in the manuscript, supplied results artifacts, or the
  validated project profile.
- Preserve an unverified number as `[STAT: describe needed value and source]`.
- Preserve an unverified reference as `[CITE: describe needed evidence]`.
- Use `[FIG: N]` and `[TABLE: N]` until their identifiers are confirmed.
- Do not silently complete missing sample sizes, effect sizes, confidence
  intervals, software versions, acquisition parameters, or preprocessing steps.
- Separate suggestions from manuscript prose so a suggestion cannot be mistaken
  for a fact.

## 4. Review and revise

After drafting, invoke the Neuro Review workflow in a fresh context when the
host supports it. Parallel independent review passes are preferred when
available; sequential fresh passes are acceptable. Revise only supported
issues. Stop after the reviewers pass, remaining edits are cosmetic, or three
iterations have completed.

Return the final draft together with a compact provenance note listing unresolved
`[STAT:]`, `[CITE:]`, `[FIG:]`, and `[TABLE:]` placeholders and venue checks left
`not_checked`. Do not conceal reviewer criticisms or unresolved evidence gaps.
