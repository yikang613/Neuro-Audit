#!/usr/bin/env python3
"""Pool the repetitions of a seeded-flaw benchmark run into one report.

    python scripts/summarize_seeded_benchmark.py benchmark/seeded_flaws/results/<name>

Reads ``rep*/raw/*.json`` written by ``run_seeded_benchmark.py`` and writes
``summary.json`` and ``REPORT.md`` next to them. Calls no model.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_seeded_benchmark import ARMS, summarize  # noqa: E402


def _rate(cell: dict) -> str:
    return f"{cell['n']}/{cell['of']}" + (f" ({100 * cell['n'] / cell['of']:.0f}%)" if cell["of"] else "")


def main() -> int:
    root = Path(sys.argv[1])
    reps = sorted(p for p in root.glob("rep*") if p.is_dir())
    records = [json.loads(f.read_text(encoding="utf-8")) for rep in reps for f in sorted((rep / "raw").glob("*.json"))]
    pooled = summarize(records)
    metas = [json.loads((rep / "summary.json").read_text(encoding="utf-8"))["meta"] for rep in reps if (rep / "summary.json").exists()]

    per_rule: dict = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    flaw_types = {}
    for row in pooled["per_case"]:
        flaw_types[row["rule_id"]] = row["flaw_type"]
        if row["asserted"] is None:
            continue
        cell = per_rule[row["rule_id"]][(row["arm"], row["variant"])]
        cell[0] += int(row["asserted"])
        cell[1] += 1

    by_type: dict = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for rule, cells in per_rule.items():
        for key, (n, of) in cells.items():
            by_type[flaw_types[rule]][key][0] += n
            by_type[flaw_types[rule]][key][1] += of

    out = {
        "repetitions": len(reps),
        "meta": metas[0] if metas else {},
        "arms": pooled["arms"],
        "per_rule": {
            rule: {f"{arm}_{variant}": {"n": n, "of": of} for (arm, variant), (n, of) in sorted(cells.items())}
            for rule, cells in sorted(per_rule.items())
        },
        "by_flaw_type": {
            kind: {f"{arm}_{variant}": {"n": n, "of": of} for (arm, variant), (n, of) in sorted(cells.items())}
            for kind, cells in sorted(by_type.items())
        },
    }
    (root / "summary.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Seeded-flaw benchmark: {root.name}",
        "",
        f"{len(per_rule)} rule pairs, {len(reps)} repetitions, model `{', '.join(out['meta'].get('resolved_models', []))}`, "
        f"plugin commit `{out['meta'].get('git_commit', '')[:7]}`. Counts are reviews, pooled over repetitions.",
        "",
        "| Measure | skill | baseline |",
        "|---|---|---|",
    ]
    arms = pooled["arms"]
    for label, key in (
        ("Seeded flaw found (flawed excerpts)", "detected"),
        ("Seeded flaw asserted on the clean twin", "false_alarm"),
        ("Quoted spans found verbatim in the excerpt", "quotes_verbatim"),
        ("Runs that read a pitfall file", "runs_that_read_a_pitfall_file"),
        ("Expected rule ID cited (flawed excerpts)", "expected_rule_id_cited"),
    ):
        lines.append(f"| {label} | " + " | ".join(_rate(arms[a][key]) for a in ARMS) + " |")
    for label, key in (
        ("Mean findings per flawed excerpt", "mean_findings_flawed"),
        ("Mean findings per clean excerpt", "mean_findings_clean"),
        ("Mean seconds per review", "mean_seconds"),
        ("Total review cost (USD, as reported by the CLI)", "cost_usd"),
        ("Failed runs", "failed_runs"),
    ):
        lines.append(f"| {label} | " + " | ".join(str(arms[a][key]) for a in ARMS) + " |")
    lines += ["", "## Per rule (found on flawed / asserted on clean)", "", "| Rule | Type | skill | baseline |", "|---|---|---|---|"]
    for rule, cells in sorted(per_rule.items()):
        row = [
            f"{cells[(a, 'flawed')][0]}/{cells[(a, 'flawed')][1]} · {cells[(a, 'clean')][0]}/{cells[(a, 'clean')][1]}"
            for a in ARMS
        ]
        lines.append(f"| {rule} | {flaw_types[rule]} | {row[0]} | {row[1]} |")
    (root / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
