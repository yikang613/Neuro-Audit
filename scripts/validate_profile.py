#!/usr/bin/env python3
"""Validate Neuro-Audit JSON/YAML data against the shipped JSON Schemas.

Usage:
  validate_profile.py --selftest
  validate_profile.py <profile.json|yaml> [--kind venue_profile|project_profile|finding]

JSON examples are dependency-light; YAML input additionally requires PyYAML.
Validation never reports success when a required parser or validator is absent.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
CONTRACTS = REPO / "shared" / "contracts"


def _kind_from_filename(path: Path) -> str | None:
    name = path.name
    for suffix in (".example.json", ".example.yaml", ".example.yml", ".json", ".yaml", ".yml"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return None


def _load_data(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise RuntimeError("PyYAML is required to validate YAML profiles") from exc
    return yaml.safe_load(text)


def validate_one(path: Path, kind: str) -> tuple[bool, str]:
    try:
        from jsonschema import Draft202012Validator, FormatChecker
        from referencing import Registry, Resource
    except ImportError:
        return False, "jsonschema is required; install requirements.txt"

    schema_path = CONTRACTS / f"{kind}.schema.json"
    if not schema_path.exists():
        return False, f"schema not found: {schema_path.relative_to(REPO)}"

    try:
        data = _load_data(path)
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        registry = Registry()
        for candidate in CONTRACTS.glob("*.schema.json"):
            referenced = json.loads(candidate.read_text(encoding="utf-8"))
            if isinstance(referenced.get("$id"), str):
                registry = registry.with_resource(
                    referenced["$id"], Resource.from_contents(referenced)
                )
        errors = sorted(
            Draft202012Validator(
                schema,
                format_checker=FormatChecker(),
                registry=registry,
            ).iter_errors(data),
            key=lambda error: list(error.absolute_path),
        )
    except (OSError, json.JSONDecodeError, RuntimeError) as exc:
        return False, str(exc)
    if errors:
        first = errors[0]
        location = ".".join(str(part) for part in first.absolute_path) or "<root>"
        return False, f"{location}: {first.message}"
    if kind == "result_artifact":
        try:
            from scripts.ingest_results import artifact_errors
        except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
            from ingest_results import artifact_errors  # type: ignore
        semantic_errors = artifact_errors(data)
        if semantic_errors:
            return False, semantic_errors[0]
    if kind == "execution_plan":
        try:
            from scripts.build_preprocess_plan import plan_errors
        except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
            from build_preprocess_plan import plan_errors  # type: ignore
        semantic_errors = plan_errors(data)
        if semantic_errors:
            return False, semantic_errors[0]
    if kind == "local_preprocess_request":
        try:
            from scripts.local_preprocess import request_errors
        except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
            from local_preprocess import request_errors  # type: ignore
        semantic_errors = request_errors(data)
        if semantic_errors:
            return False, semantic_errors[0]
    if kind == "local_execution_plan":
        try:
            from scripts.local_preprocess import plan_errors as local_plan_errors
        except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
            from local_preprocess import plan_errors as local_plan_errors  # type: ignore
        semantic_errors = local_plan_errors(data)
        if semantic_errors:
            return False, semantic_errors[0]
    return True, "valid"


def selftest() -> int:
    examples = sorted(CONTRACTS.glob("*.example.*"))
    if not examples:
        print("validate_profile --selftest: FAIL (no examples found)")
        return 1

    failed = False
    seen_kinds: set[str] = set()
    for example in examples:
        kind = _kind_from_filename(example) or ""
        seen_kinds.add(kind)
        ok, detail = validate_one(example, kind)
        print(f"  {'OK' if ok else 'FAIL':4} {example.relative_to(REPO)} ({detail})")
        failed = failed or not ok

    schema_kinds = {path.name.removesuffix(".schema.json") for path in CONTRACTS.glob("*.schema.json")}
    missing_examples = sorted(schema_kinds - seen_kinds)
    for kind in missing_examples:
        print(f"  FAIL {kind}.schema.json (no matching example)")
        failed = True

    print("validate_profile --selftest:", "FAIL" if failed else "OK")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", help="JSON or YAML document to validate")
    parser.add_argument("--kind", help="schema stem, e.g. venue_profile")
    parser.add_argument("--selftest", action="store_true", help="validate every shipped example")
    args = parser.parse_args()

    if args.selftest:
        return selftest()
    if not args.file:
        parser.error("provide a file or --selftest")

    path = Path(args.file)
    kind = args.kind or _kind_from_filename(path) or ""
    ok, detail = validate_one(path, kind)
    print(f"{'OK' if ok else 'FAIL'}: {path} ({detail})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
