# Seeded-flaw benchmark: 2026-12-09-sonnet-5-5

16 rule pairs, 3 repetitions, model `claude-sonnet-5-5`, plugin commit `9708a5e`. Counts are reviews, pooled over repetitions.

| Measure | skill | baseline |
|---|---|---|
| Seeded flaw found (flawed excerpts) | 48/48 (100%) | 48/48 (100%) |
| Seeded flaw asserted on the clean twin | 18/48 (38%) | 19/48 (40%) |
| Quoted spans found verbatim in the excerpt | 455/457 (100%) | 519/537 (97%) |
| Runs that read a pitfall file | 91/96 (95%) | 0/96 (0%) |
| Expected rule ID cited (flawed excerpts) | 19/48 (40%) | 0/48 (0%) |
| Mean findings per flawed excerpt | 11.06 | 13.96 |
| Mean findings per clean excerpt | 11.4 | 14.25 |
| Mean seconds per review | 34.3 | 15.4 |
| Total review cost (USD, as reported by the CLI) | 14.98 | 4.1 |
| Failed runs | 0 | 0 |

## Per rule (found on flawed / asserted on clean)

| Rule | Type | skill | baseline |
|---|---|---|---|
| CONNECT_03 | absence | 3/3 · 2/3 | 3/3 · 2/3 |
| CONNECT_06 | absence | 3/3 · 0/3 | 3/3 · 0/3 |
| CORE_01 | presence | 3/3 · 0/3 | 3/3 · 0/3 |
| CORE_02 | presence | 3/3 · 2/3 | 3/3 · 1/3 |
| CORE_05 | presence | 3/3 · 3/3 | 3/3 · 3/3 |
| CORE_12 | presence | 3/3 · 0/3 | 3/3 · 0/3 |
| DMRI_05 | presence | 3/3 · 0/3 | 3/3 · 2/3 |
| DMRI_08 | presence | 3/3 · 3/3 | 3/3 · 3/3 |
| FMRI_06 | absence | 3/3 · 2/3 | 3/3 · 1/3 |
| FMRI_09 | presence | 3/3 · 0/3 | 3/3 · 0/3 |
| ML_01 | presence | 3/3 · 0/3 | 3/3 · 1/3 |
| ML_11 | absence | 3/3 · 2/3 | 3/3 · 0/3 |
| QMRI_02 | presence | 3/3 · 3/3 | 3/3 · 3/3 |
| QMRI_08 | presence | 3/3 · 1/3 | 3/3 · 2/3 |
| STRUCT_05 | presence | 3/3 · 0/3 | 3/3 · 0/3 |
| STRUCT_08 | presence | 3/3 · 0/3 | 3/3 · 1/3 |
