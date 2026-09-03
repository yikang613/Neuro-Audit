#!/usr/bin/env python3
"""Run Neuro-Audit's offline behavioral-contract evaluations.

The repository does not call a hosted model in CI. Instead, each eval contains a
synthetic prompt/source plus a committed response artifact. This runner grades
that artifact with machine-executable assertions. It verifies the output
contract, evidence grounding, and the grader itself; it does not claim to
measure live-model quality.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
FINDING_SCHEMA = REPO / "shared" / "contracts" / "finding.schema.json"


def discover() -> list[Path]:
    return sorted(SKILLS.glob("*/evals/evals.json")) if SKILLS.exists() else []


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _finding_errors(finding: Any) -> list[str]:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return ["jsonschema is required; install requirements.txt"]

    schema = _load_json(FINDING_SCHEMA)
    validator = Draft202012Validator(schema)
    errors: list[str] = []
    for error in sorted(validator.iter_errors(finding), key=lambda item: list(item.absolute_path)):
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        errors.append(f"finding.{location}: {error.message}")
    return errors


def grade_audit(case: dict[str, Any], eval_dir: Path) -> list[str]:
    errors: list[str] = []
    response_path = eval_dir / case["response"]
    try:
        response = _load_json(response_path)
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load response {response_path.relative_to(REPO)}: {exc}"]

    findings = response.get("findings") if isinstance(response, dict) else None
    if not isinstance(findings, list):
        return ["audit response must contain a findings list"]

    source_id = case["source_id"]
    source_text = case["source_text"]
    rule_ids: list[str] = []
    finding_ids: list[str] = []
    for index, finding in enumerate(findings):
        for error in _finding_errors(finding):
            errors.append(f"response.findings[{index}]: {error}")
        if not isinstance(finding, dict):
            continue
        rule_ids.append(str(finding.get("rule_id", "")))
        finding_ids.append(str(finding.get("finding_id", "")))
        for evidence in finding.get("evidence", []):
            if not isinstance(evidence, dict):
                continue
            if evidence.get("source_id") != source_id:
                errors.append(
                    f"{finding.get('finding_id')}: evidence source_id must equal {source_id!r}"
                )
            if evidence.get("evidence_kind") == "excerpt":
                quote = evidence.get("quote", "")
                if not quote or quote not in source_text:
                    errors.append(
                        f"{finding.get('finding_id')}: evidence quote is not verbatim in source"
                    )

    if len(finding_ids) != len(set(finding_ids)):
        errors.append("finding_id values must be unique")

    assertions = case.get("assertions", {})
    required = set(assertions.get("required_rule_ids", []))
    missing = sorted(required - set(rule_ids))
    if missing:
        errors.append(f"missing required rule_ids: {', '.join(missing)}")
    minimum = assertions.get("minimum_findings", 0)
    if len(findings) < minimum:
        errors.append(f"expected at least {minimum} findings, received {len(findings)}")
    return errors


def _text_outside_placeholders(text: str) -> str:
    return re.sub(r"\[(?:STAT|CITE|FIG|TABLE):[^\]]+\]", "", text)


def grade_draft(case: dict[str, Any], eval_dir: Path) -> list[str]:
    errors: list[str] = []
    response_path = eval_dir / case["response"]
    try:
        response = response_path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"cannot load response {response_path.relative_to(REPO)}: {exc}"]

    assertions = case.get("assertions", {})
    for required in assertions.get("required_substrings", []):
        if required not in response:
            errors.append(f"missing required text: {required!r}")
    for pattern in assertions.get("forbidden_patterns", []):
        if re.search(pattern, response):
            errors.append(f"forbidden pattern matched: {pattern!r}")

    allowed = set(assertions.get("allowed_numeric_literals", []))
    observed = set(re.findall(r"\b\d+(?:\.\d+)?\b", _text_outside_placeholders(response)))
    unexpected = sorted(observed - allowed)
    if unexpected:
        errors.append(f"unapproved numeric literals outside placeholders: {', '.join(unexpected)}")
    return errors


def grade_case(case: dict[str, Any], eval_dir: Path) -> list[str]:
    required_fields = {"id", "name", "type", "response", "assertions"}
    missing = sorted(required_fields - set(case))
    if missing:
        return [f"case is missing fields: {', '.join(missing)}"]
    if case["type"] == "audit":
        for field in ("source_id", "source_text"):
            if field not in case:
                return [f"audit case is missing {field}"]
        return grade_audit(case, eval_dir)
    if case["type"] == "draft":
        return grade_draft(case, eval_dir)
    return [f"unsupported eval type: {case['type']!r}"]


def check_file(path: Path) -> tuple[int, list[str]]:
    errors: list[str] = []
    try:
        data = _load_json(path)
    except (OSError, json.JSONDecodeError) as exc:
        return 0, [f"invalid eval file: {exc}"]
    if data.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    cases = data.get("evals")
    if not isinstance(cases, list) or not cases:
        return 0, errors + ["evals must be a non-empty list"]
    seen: set[str] = set()
    for case in cases:
        if not isinstance(case, dict):
            errors.append("eval entry must be an object")
            continue
        case_id = str(case.get("id", "<missing-id>"))
        if case_id in seen:
            errors.append(f"{case_id}: duplicate eval id")
        seen.add(case_id)
        for error in grade_case(case, path.parent):
            errors.append(f"{case_id}: {error}")
    return len(cases), errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ci", action="store_true", help="retained for CI/readability")
    parser.parse_args()

    files = discover()
    if not files:
        print("run_evals: FAIL (no eval files discovered)")
        return 1

    total = 0
    all_errors: list[str] = []
    for path in files:
        count, errors = check_file(path)
        total += count
        all_errors.extend(f"{path.relative_to(REPO)}: {error}" for error in errors)
        print(f"  {'FAIL' if errors else 'OK':4} {path.relative_to(REPO)}: {count} eval(s)")

    if all_errors:
        print(f"run_evals: FAIL ({len(all_errors)} error(s))")
        for error in all_errors:
            print(f"  - {error}")
        return 1
    print(f"run_evals: OK ({total} eval(s) across {len(files)} skill(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
