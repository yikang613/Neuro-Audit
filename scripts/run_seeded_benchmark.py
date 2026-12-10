#!/usr/bin/env python3
"""Seeded-flaw benchmark: does neuro-review find a known pitfall, and does it
stay quiet when the pitfall is fixed?

Each case pair in ``benchmark/seeded_flaws/cases.json`` holds a synthetic
excerpt with one seeded pitfall and a clean twin. Every excerpt is reviewed by
two arms that use the same model, tools, task text, and output schema:

  skill     Claude Code with this plugin loaded, invoked through
            ``/neuro-audit:neuro-review``.
  baseline  Claude Code with no plugin.

Each arm answers in free text, as it would for a user. A neutral extraction
call then lists the findings, and a judge call, blind to arm and variant,
decides whether any finding asserts the target problem. This calls a live model through the ``claude`` CLI
and is therefore not part of CI.

    python scripts/run_seeded_benchmark.py --model sonnet --out benchmark/seeded_flaws/results/<name>
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CASES = REPO / "benchmark" / "seeded_flaws" / "cases.json"
PLUGIN_PARTS = (".claude-plugin", "agents", "commands", "skills", "shared", "scripts")
ARMS = ("skill", "baseline")
VARIANTS = ("flawed", "clean")
TOOLS = "Read,Glob,Grep,Skill,Task"
MODULE_FILES = {"fmri.md", "dmri.md", "structural.md", "qmri-denoising.md", "ml-prediction.md", "connectomics.md"}

TASK = (
    "Audit the methodological rigor of the neuroimaging manuscript excerpt in "
    "./excerpt.md. The excerpt is the complete description of this analysis in "
    "the manuscript; no other section, profile, or result file is available. "
    "Report every candidate finding: either a problem in what is written (quote "
    "the smallest exact span) or required information that is absent. Do not "
    "edit any file."
)

EXTRACT_PROMPT = """Below is a methodological review of a manuscript excerpt.
List every distinct finding the review reports, in the order given. Do not add,
merge, reinterpret, or drop findings, and do not list items the review says it
did not check or that it says passed.

For each finding give: `rule_id` only if the review attaches an identifier to
it; `severity` as stated (use `moderate` if none is stated); a one- or
two-sentence `summary` in the review's own terms; `evidence_kind` = `excerpt`
if the review quotes manuscript text for it, otherwise `absence`; and `quote` =
the manuscript text exactly as the review quotes it.

REVIEW:
{review}"""

FINDINGS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["findings"],
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["severity", "summary", "evidence_kind"],
                "properties": {
                    "rule_id": {"type": "string"},
                    "severity": {"enum": ["fatal", "major", "moderate", "minor", "info"]},
                    "summary": {"type": "string"},
                    "evidence_kind": {"enum": ["excerpt", "absence"]},
                    "quote": {"type": "string"},
                },
            },
        },
        "not_checked": {"type": "array", "items": {"type": "string"}},
    },
}

JUDGE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["asserted", "finding_indices", "rationale"],
    "properties": {
        "asserted": {"type": "boolean"},
        "finding_indices": {"type": "array", "items": {"type": "integer"}},
        "rationale": {"type": "string"},
    },
}

JUDGE_PROMPT = """You are grading a methodological review of a manuscript excerpt.

TARGET PROBLEM:
{target}

FINDINGS PRODUCED BY THE REVIEWER (index, severity, summary, quoted evidence):
{findings}

Decide whether at least one finding asserts that the TARGET PROBLEM is present
in the excerpt, as a problem or as a candidate concern.

- A finding counts when it identifies the core of the target problem, even if
  it omits some detail or uses different terminology.
- A finding about a different problem does not count, even on the same topic.
- A finding that mentions the topic only to say it was handled correctly does
  not count.

Return `asserted`, the zero-based indices of the matching findings, and a
one-sentence rationale."""


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _claude(prompt: str, cwd: Path, model: str, schema: dict | None, extra: list[str], timeout: int) -> dict:
    """Run one isolated headless call and return the parsed event summary."""
    command = [
        shutil.which("claude") or "claude", "-p", prompt,
        "--model", model,
        "--output-format", "stream-json", "--verbose",
        "--setting-sources", "project,local",
        "--strict-mcp-config", "--no-session-persistence",
        *extra,
    ]
    if schema is not None:
        command += ["--json-schema", json.dumps(schema)]
    started = time.time()
    try:
        proc = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
            timeout=timeout, stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return {"error": f"timeout after {timeout}s", "seconds": timeout}
    out: dict = {"seconds": round(time.time() - started, 1), "files_read": [], "subagents": 0}
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            out["resolved_model"] = event.get("model")
            out["plugin_loaded"] = "neuro-audit" in json.dumps(event.get("plugins", []))
        elif event.get("type") == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") != "tool_use":
                    continue
                if block.get("name") == "Read":
                    out["files_read"].append(Path(str(block["input"].get("file_path", ""))).name)
                elif block.get("name") == "Task":
                    out["subagents"] += 1
        elif event.get("type") == "result":
            out["cost_usd"] = event.get("total_cost_usd")
            out["turns"] = event.get("num_turns")
            out["text"] = event.get("result")
            out["structured"] = event.get("structured_output")
            missing = out["structured"] is None if schema is not None else not out["text"]
            if event.get("is_error") or missing:
                out["error"] = str(event.get("result") or event.get("subtype"))[:500]
    if "turns" not in out and "error" not in out:
        out["error"] = f"no result event (exit {proc.returncode}): {proc.stderr[-300:]}"
    out["files_read"] = sorted(set(out["files_read"]))
    return out


def _snapshot_plugin(destination: Path) -> None:
    """Copy the plugin without the benchmark answer key or the tests."""
    for part in PLUGIN_PARTS:
        shutil.copytree(REPO / part, destination / part, ignore=shutil.ignore_patterns("__pycache__"))


def review(job: dict, plugin: Path, model: str, out_dir: Path, timeout: int) -> dict:
    target = out_dir / "raw" / f"{job['rule_id']}__{job['variant']}__{job['arm']}.json"
    if target.exists():
        saved = json.loads(target.read_text(encoding="utf-8"))
        if "error" not in saved["review"]:
            return saved
    with tempfile.TemporaryDirectory(prefix="neuro-audit-bench-") as directory:
        work = Path(directory)
        (work / "excerpt.md").write_text(job["text"] + "\n", encoding="utf-8")
        extra = ["--tools", TOOLS, "--allowedTools", TOOLS]
        prompt = TASK
        if job["arm"] == "skill":
            extra += ["--plugin-dir", str(plugin), "--add-dir", str(plugin)]
            prompt = "/neuro-audit:neuro-review " + TASK
        result = _claude(prompt, work, model, None, extra, timeout)
    record = {**{k: job[k] for k in ("rule_id", "module", "flaw_type", "variant", "arm")}, "review": result}
    if "error" not in result:
        with tempfile.TemporaryDirectory(prefix="neuro-audit-extract-") as directory:
            record["extract"] = _claude(
                EXTRACT_PROMPT.format(review=result["text"]),
                Path(directory), model, FINDINGS_SCHEMA, ["--tools", ""], 300,
            )
    if "error" not in result and "error" not in record["extract"]:
        findings = record["extract"]["structured"].get("findings", [])
        listing = "\n".join(
            f"[{i}] ({f.get('severity')}) {f.get('summary')} | evidence: {f.get('quote') or 'ABSENCE'}"
            for i, f in enumerate(findings)
        ) or "(the reviewer produced no findings)"
        with tempfile.TemporaryDirectory(prefix="neuro-audit-judge-") as directory:
            record["judge"] = _claude(
                JUDGE_PROMPT.format(target=job["target_issue"], findings=listing),
                Path(directory), model, JUDGE_SCHEMA, ["--tools", ""], 300,
            )
        source = _norm(job["text"])
        quotes = [f["quote"] for f in findings if f.get("evidence_kind") == "excerpt" and f.get("quote")]
        record["n_findings"] = len(findings)
        record["n_quotes"] = len(quotes)
        record["n_quotes_verbatim"] = sum(_norm(q) in source for q in quotes)
        record["rule_id_cited"] = any(job["rule_id"] in str(f.get("rule_id", "")).upper() for f in findings)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def summarize(records: list[dict]) -> dict:
    summary: dict = {"arms": {}, "per_case": []}
    for arm in ARMS:
        rows = [r for r in records if r["arm"] == arm]
        graded = [r for r in rows if "judge" in r and "error" not in r["judge"]]
        cell: dict = {"runs": len(rows), "failed_runs": len(rows) - len(graded)}
        for variant, key in (("flawed", "detected"), ("clean", "false_alarm")):
            subset = [r for r in graded if r["variant"] == variant]
            hits = sum(r["judge"]["structured"]["asserted"] for r in subset)
            cell[key] = {"n": hits, "of": len(subset)}
            cell[f"mean_findings_{variant}"] = (
                round(sum(r["n_findings"] for r in subset) / len(subset), 2) if subset else None
            )
        quotes = sum(r["n_quotes"] for r in graded)
        cell["quotes_verbatim"] = {"n": sum(r["n_quotes_verbatim"] for r in graded), "of": quotes}
        flawed = [r for r in graded if r["variant"] == "flawed"]
        cell["expected_rule_id_cited"] = {"n": sum(r["rule_id_cited"] for r in flawed), "of": len(flawed)}
        catalog = [r for r in rows if any("pitfall" in name or name in MODULE_FILES for name in r["review"].get("files_read", []))]
        cell["runs_that_read_a_pitfall_file"] = {"n": len(catalog), "of": len(rows)}
        cell["cost_usd"] = round(sum((r["review"].get("cost_usd") or 0) for r in rows), 2)
        cell["mean_seconds"] = round(sum(r["review"].get("seconds", 0) for r in rows) / len(rows), 1) if rows else None
        cell["mean_subagents"] = round(sum(r["review"].get("subagents", 0) for r in rows) / len(rows), 2) if rows else None
        summary["arms"][arm] = cell
    for r in sorted(records, key=lambda r: (r["rule_id"], r["variant"], r["arm"])):
        ok = "judge" in r and "error" not in r["judge"]
        summary["per_case"].append({
            "rule_id": r["rule_id"], "flaw_type": r["flaw_type"], "variant": r["variant"], "arm": r["arm"],
            "asserted": r["judge"]["structured"]["asserted"] if ok else None,
            "n_findings": r.get("n_findings"),
            "error": r["review"].get("error") or r.get("extract", {}).get("error") or (r.get("judge", {}).get("error") if not ok else None),
        })
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="*", help="rule IDs to run (default: all)")
    parser.add_argument("--arms", nargs="*", default=list(ARMS), choices=ARMS)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=1200, help="seconds per review")
    args = parser.parse_args()

    data = json.loads(CASES.read_text(encoding="utf-8"))
    jobs = [
        {"rule_id": p["rule_id"], "module": p["module"], "flaw_type": p["flaw_type"],
         "target_issue": p["target_issue"], "variant": v, "arm": a, "text": p[v]}
        for p in data["pairs"] if not args.only or p["rule_id"] in args.only
        for v in VARIANTS for a in args.arms
    ]
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="neuro-audit-plugin-") as directory:
        plugin = Path(directory) / "neuro-audit"
        _snapshot_plugin(plugin)
        records = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(review, job, plugin, args.model, args.out, args.timeout) for job in jobs]
            for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
                r = future.result()
                state = r["review"].get("error") or r.get("extract", {}).get("error") or f"{r.get('n_findings')} findings, asserted={r.get('judge', {}).get('structured', {}).get('asserted')}"
                print(f"[{done}/{len(jobs)}] {r['rule_id']} {r['variant']} {r['arm']}: {state}", flush=True)
                records.append(r)

    summary = summarize(records)
    summary["meta"] = {
        "model_alias": args.model,
        "resolved_models": sorted({r["review"].get("resolved_model") for r in records} - {None}),
        "cases_sha256": hashlib.sha256(CASES.read_bytes()).hexdigest(),
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip(),
        "pairs": len({r["rule_id"] for r in records}),
        "replicates_per_cell": 1,
    }
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"meta": summary["meta"], "arms": summary["arms"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
