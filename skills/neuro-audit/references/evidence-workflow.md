# Evidence workflow

## Two independent evidence chains

External evidence connects a rule to a registered paper, guideline, or official
document. `identifier_verified` means the DOI/PMID/official record was matched;
it does **not** mean every sentence of the rule has been verified against the
source. Only `content_verified`, with a recorded content scope, supports that
stronger statement.

Project evidence connects an observation to a user-supplied artifact. Preserve
the artifact ID, SHA-256, and exact locator. For normalized results, use a cell
ID such as `r2.auroc`. A source hash proves which bytes were parsed, not that the
analysis was correct or that the column label has a particular meaning.

## Result-summary ingestion

Supported inputs are small UTF-8 `.csv` files and either of these JSON forms:

```json
[{"metric": "AUROC", "value": 0.81}]
```

```json
{"records": [{"metric": "AUROC", "value": 0.81}]}
```

Run from the repository root:

```bash
python scripts/ingest_results.py summary.csv --output .neuro-audit/results/summary.json
python scripts/validate_profile.py .neuro-audit/results/summary.json --kind result_artifact
```

The default size limit is 10 MiB. Nested JSON, non-finite numbers, duplicate CSV
headers, and non-UTF-8 files fail closed. Use only de-identified aggregate
summaries: no DICOM, NIfTI, clinical free text, direct identifiers, dates of
service, or patient-level tables.

The parser performs syntactic normalization only. Before scientific use, a
human must confirm each relevant column's definition, unit, cohort/split,
aggregation, and analysis version.

## Finding rules

- Existing problematic text: exact `excerpt` from the artifact.
- Required but absent information: `absence`, with rule and inspected scope.
- Numeric result: `result_cell`, with result artifact ID, source hash, cell ID,
  and canonical decimal.
- Missing artifact or semantic definition: `not_checked`; never backfill from
  memory or a nearby result.
