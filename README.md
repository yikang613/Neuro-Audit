[![eval-gate](https://github.com/yikang613/Neuro-Audit/actions/workflows/eval-gate.yml/badge.svg)](https://github.com/yikang613/Neuro-Audit/actions/workflows/eval-gate.yml)
![license](https://img.shields.io/badge/license-Apache--2.0-blue)
![version](https://img.shields.io/badge/version-0.1.0-385E8D)

# Neuro-Audit

Neuro-Audit is an evidence-grounded AI skill for drafting and auditing MRI and
neuroimaging manuscripts. It focuses on the failure modes a generic writing
assistant often misses: subject leakage, site and scanner confounding, circular
analysis, cross-validation errors, modality-specific artifacts, and biological
or clinical overclaim.

I started the project after finding a seed/fold provenance mismatch in my own
manuscript that survived several rounds of proofreading. The goal is not to
replace scientific judgment. It is to make each concern inspectable: show the
source span, identify the rule, preserve uncertainty, and leave the decision to
the researcher.

## Honest status: v0.1.0

This is an early, usable **skill layer**, not a complete manuscript platform.

| Capability | Current state |
|---|---|
| `neuro-review` manuscript audit workflow | Available for Claude Code and Codex-compatible skill hosts |
| `neuro-write` grounded drafting workflow | Available; unknown values remain explicit placeholders |
| Shared finding, venue, and project contracts | Available as versioned JSON Schemas |
| MRI rigor catalog | 12 core pitfalls plus 72 modality-specific rules across fMRI, dMRI, structural MRI, qMRI/denoising, ML prediction, and connectomics |
| Offline behavioral-contract evals | Available; CI checks exact evidence grounding and rejects unapproved numeric literals |
| Automatic reconciliation against result files | Not implemented |
| Live-model regression evaluation | Not implemented; the current CI evaluates committed synthetic responses and the grader |
| Preprocessing execution, stats MCP, write-blocking hooks | Not implemented |
| Automatic journal-guideline or literature retrieval | Not implemented |

## The evidence contract

Neuro-Audit uses four boundaries to reduce plausible-sounding but unsupported
output:

1. A concern about text that exists must quote the smallest exact source span.
   The offline grader rejects a quotation that is not verbatim in the supplied
   artifact.
2. Missing required information uses explicit `absence` evidence: the declared
   rule and the scope inspected. It must not contain a fabricated quotation.
3. Journal rules come only from a validated user-confirmed or source-grounded
   venue profile. The journal name itself is not treated as evidence.
4. Unknown statistics and citations remain `[STAT: ...]` and `[CITE: ...]`
   placeholders. The current release relies on this workflow discipline; it
   does not yet verify values against a computation ledger.

These controls reduce unsupported claims but do not make an LLM infallible.
Every finding remains a `candidate` until a human confirms it.

## Workflows

### Review a draft

Invoke `neuro-review` (or `/neuro-review` in the Claude Code adapter) with a
manuscript section or path. The skill detects the section and modality, loads
only the relevant rigor modules, runs independent review passes when supported,
and returns evidence-linked findings plus checks that could not be completed.

### Draft a section

Invoke `neuro-write` (or `/neuro-write` in the Claude Code adapter) with the
section, project evidence, and optional target venue. It drafts from supplied
facts, preserves unresolved values as placeholders, and sends the result
through the review workflow when the host supports a fresh review context.

Runtime project and venue data belong in a private `.neuro-audit/` overlay. The
repository ignores that directory and CI rejects committed manuscript PDFs or
private profiles.

## Platform packaging

- `.claude-plugin/` and `commands/` are the thin Claude Code adapter.
- `.codex-plugin/plugin.json` and each skill's `agents/openai.yaml` are the thin
  Codex adapter.
- `skills/` is the canonical shared implementation. Platform adapters should
  route into it rather than copy its scientific rules.

The plugin is not yet published to a marketplace. Clone it for development and
inspect the platform manifest before local installation. Public installation
instructions will be added only after the release path has been exercised.

## Repository layout

```text
.claude-plugin/                 Claude Code package metadata
.codex-plugin/                  Codex package metadata
commands/                       Claude Code command adapters
agents/                         reviewer/writer role prompts
shared/
  contracts/                    versioned JSON Schemas and synthetic examples
  core/                         invariants, terminology, and rigor catalog
skills/
  neuro-review/                 canonical audit workflow and evals
  neuro-write/                  canonical drafting workflow and evals
scripts/                        validation, content firewall, and eval runner
tests/                          deterministic contract and grounding tests
```

## Validation

Install the small validation dependencies and run:

```bash
pip install -r requirements.txt
python scripts/lint_no_journal_content.py
python scripts/validate_profile.py --selftest
python scripts/validate_pitfall_sources.py
python scripts/run_evals.py --ci
python -m unittest discover -s tests -v
```

The provenance registry currently contains one PubMed/DOI-verified anchor per
modality. All 72 modality rules are checked for a bibliography note, but the
remaining legacy citations have not yet been normalized and re-verified one by
one. The validator and README report that distinction explicitly.

## Near-term roadmap

1. Exercise both platform adapters on the same real, non-sensitive manuscript
   excerpt and add live-model response artifacts to the eval set.
2. Add deterministic result-artifact reconciliation before claiming automatic
   numeric grounding.
3. Add a data/pipeline **audit planning** workflow; do not turn the project into
   a heavy preprocessing runner.
4. Add source-grounded venue-profile creation and, later, full-manuscript review.

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE) for the public-framework
and private-content boundary.
