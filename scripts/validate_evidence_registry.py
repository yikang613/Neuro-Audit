#!/usr/bin/env python3
"""Validate evidence registries and their deterministic cross-references offline."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
CONTRACTS = REPO / "shared" / "contracts"
DEFAULT_SOURCES = REPO / "shared" / "evidence" / "sources.json"
DEFAULT_RULES = REPO / "shared" / "evidence" / "rules.json"
PUBMED_URL = re.compile(r"^https://pubmed\.ncbi\.nlm\.nih\.gov/([0-9]+)/$")


def _load(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"cannot load {path}: {exc}"
    if not isinstance(value, dict):
        return None, f"{path}: root must be an object"
    return value, None


def _schema_errors(data: dict[str, Any], schema_name: str) -> list[str]:
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        return ["jsonschema is required; install requirements.txt"]
    schema_path = CONTRACTS / f"{schema_name}.schema.json"
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load schema {schema_path}: {exc}"]
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = []
    for error in sorted(validator.iter_errors(data), key=lambda item: list(item.absolute_path)):
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        errors.append(f"{schema_name}.{location}: {error.message}")
    return errors


def validate(source_path: Path = DEFAULT_SOURCES, rule_path: Path = DEFAULT_RULES) -> list[str]:
    errors: list[str] = []
    sources_doc, load_error = _load(source_path)
    if load_error:
        return [load_error]
    rules_doc, load_error = _load(rule_path)
    if load_error:
        return [load_error]
    assert sources_doc is not None and rules_doc is not None

    errors.extend(_schema_errors(sources_doc, "source_registry"))
    errors.extend(_schema_errors(rules_doc, "domain_rule_registry"))
    if errors:
        return errors
    if sources_doc["registry_version"] != rules_doc["registry_version"]:
        errors.append("source and rule registry_version values must match")

    sources_by_id: dict[str, dict[str, Any]] = {}
    for source in sources_doc["sources"]:
        source_id = source["source_id"]
        if source_id in sources_by_id:
            errors.append(f"duplicate source_id: {source_id}")
        sources_by_id[source_id] = source
        doi = source["identifiers"].get("doi")
        if doi and doi != doi.strip().lower():
            errors.append(f"{source_id}: DOI must be trimmed and lowercase")
        pmid = source["identifiers"].get("pmid")
        official_url = source["identifiers"].get("official_url")
        pubmed_match = PUBMED_URL.fullmatch(official_url or "")
        if pmid and pubmed_match and pmid != pubmed_match.group(1):
            errors.append(f"{source_id}: PMID does not match official PubMed URL")

    rule_ids: set[str] = set()
    referenced_sources: set[str] = set()
    for rule in rules_doc["rules"]:
        rule_id = rule["rule_id"]
        if rule_id in rule_ids:
            errors.append(f"duplicate rule_id: {rule_id}")
        rule_ids.add(rule_id)
        support = rule["evidence_policy"]["external_support"]
        for source_id in rule["source_ids"]:
            referenced_sources.add(source_id)
            source = sources_by_id.get(source_id)
            if source is None:
                errors.append(f"{rule_id}: unknown source_id {source_id}")
                continue
            source_status = source["verification"]["status"]
            if support == "identifier_linked" and source_status not in {
                "identifier_verified", "content_verified"
            }:
                errors.append(f"{rule_id}: {source_id} is not identifier-verified")
            if support == "content_verified" and source_status != "content_verified":
                errors.append(f"{rule_id}: {source_id} is not content-verified")

    for source_id in sorted(set(sources_by_id) - referenced_sources):
        errors.append(f"{source_id}: source is not referenced by any registered rule")
    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("validate_evidence_registry: FAIL")
        for error in errors:
            print(f"  - {error}")
        return 1
    source_count = len(json.loads(DEFAULT_SOURCES.read_text(encoding="utf-8"))["sources"])
    rule_count = len(json.loads(DEFAULT_RULES.read_text(encoding="utf-8"))["rules"])
    print(
        "validate_evidence_registry: OK",
        f"({source_count} identifier records, {rule_count} MRI seed rules; no content-verified rules yet)",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
