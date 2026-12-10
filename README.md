[![eval-gate](https://github.com/yikang613/Neuro-Audit/actions/workflows/eval-gate.yml/badge.svg)](https://github.com/yikang613/Neuro-Audit/actions/workflows/eval-gate.yml)
![license](https://img.shields.io/badge/license-Apache--2.0-blue)
![version](https://img.shields.io/badge/version-0.4.0-385E8D)

# Neuro-Audit

Neuro-Audit is a Claude Code and Codex plugin that audits MRI research
manuscripts against a catalog of known methodological pitfalls. Every finding
must quote the manuscript or name what is missing, and stays a candidate for a
human to confirm.

It covers fMRI, dMRI, structural MRI, qMRI/denoising, imaging prediction, and
connectomics. It does not judge novelty or significance, and it never re-runs
an analysis.

## Install

```text
/plugin marketplace add yikang613/Neuro-Audit
/plugin install neuro-audit@neuro-audit
```

## Use

| Command | What it does |
|---|---|
| `/neuro-audit:neuro-review <file or text>` | Audits a manuscript section and returns evidence-linked candidate findings. |
| `/neuro-audit:neuro-write <section>` | Drafts or revises a section; unsupported numbers and citations stay as placeholders. |
| `/neuro-audit:neuro-audit <question>` | Answers a study-design or analysis question from the registered rules and routes to the other skills. |

Give the skills only de-identified text and aggregate tables. Private project
and venue profiles go in a `.neuro-audit/` folder, which the repository ignores.

## What is in the box

- **Pitfall catalog.** 12 core rules and 72 modality rules in
  [`shared/core/`](shared/core/). Each rule states the failure mode, what to
  check, what to quote, and what a clean paper looks like.
- **Evidence contract.** A finding carries an exact excerpt, an explicit
  absence, or a result-table cell. A check that cannot be made is reported as
  `not_checked`.
- **Result ingestion.** `scripts/ingest_results.py` turns a small CSV or JSON
  summary table into hashed, addressable cells so a draft's numbers can be
  traced.

## Current limits

- Six of the 72 modality rules have a registry card. Their sources are verified
  by identifier (DOI/PMID) only; no rule has had its source text reviewed.
- CT and ultrasound have no rule packs.
- The CI evals grade stored responses and call no model.

## Benchmark

A seeded-flaw benchmark compares `neuro-review` with the same model and no
plugin on 16 synthetic excerpt pairs (one seeded pitfall, one clean twin), three
repetitions, Claude Sonnet 5.5. See
[`benchmark/seeded_flaws/`](benchmark/seeded_flaws/).

| Measure | With plugin | No plugin |
|---|---|---|
| Seeded flaw found | 48/48 | 48/48 |
| Quoted spans found verbatim in the excerpt | 455/457 | 519/537 |
| Mean findings per excerpt | 11.2 | 14.1 |
| Mean seconds per review | 34 | 15 |

On short excerpts with one explicit, well-known pitfall, the plugin does not
find more than the model alone. It reports fewer findings and quotes slightly
more exactly, and it takes about twice as long. The benchmark does not yet
measure false positives reliably, and it does not cover full manuscripts.

## Develop

```bash
pip install -r requirements.txt
python scripts/lint_no_journal_content.py
python scripts/validate_profile.py --selftest
python scripts/validate_evidence_registry.py
python scripts/validate_pitfall_sources.py
python scripts/run_evals.py --ci
python -m unittest discover -s tests -v
```

Design and trust boundaries are in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md);
changes are in [`CHANGELOG.md`](CHANGELOG.md).

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
