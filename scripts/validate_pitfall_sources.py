#!/usr/bin/env python3
"""Validate MRI pitfall coverage and identifier-verified provenance anchors.

This is intentionally an offline integrity check. It confirms that every rule
has a bibliography note and that each modality has a linked PubMed/DOI anchor.
It does not claim that every legacy citation has been semantically re-reviewed.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CORE = REPO / "shared" / "core"
REGISTRY = CORE / "pitfall-provenance.json"
HEADING = re.compile(r"^###\s+(\d+)\.\s+", re.MULTILINE)
SOURCE = re.compile(r"^\*\*Source:\*\*\s+(.+)$", re.MULTILINE)
SOURCE_ID = re.compile(r"<!--\s*source-id:\s*([a-z0-9-]+)\s*-->")
DOI = re.compile(r"^10\.\d{4,9}/\S+$")


def validate() -> list[str]:
    errors: list[str] = []
    try:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load {REGISTRY.relative_to(REPO)}: {exc}"]

    if registry.get("schema_version") != "1.0.0":
        errors.append("registry schema_version must be 1.0.0")
    modules = registry.get("modules")
    verified = registry.get("verified_sources")
    if not isinstance(modules, list) or not modules:
        return errors + ["registry modules must be a non-empty list"]
    if not isinstance(verified, list) or not verified:
        return errors + ["registry verified_sources must be a non-empty list"]

    verified_by_id: dict[str, dict[str, object]] = {}
    for record in verified:
        if not isinstance(record, dict):
            errors.append("verified source record must be an object")
            continue
        source_id = str(record.get("source_id", ""))
        if not source_id or source_id in verified_by_id:
            errors.append(f"invalid or duplicate source_id: {source_id!r}")
            continue
        verified_by_id[source_id] = record
        if record.get("verification_status") != "identifier_verified":
            errors.append(f"{source_id}: verification_status must be identifier_verified")
        if not DOI.match(str(record.get("doi", ""))):
            errors.append(f"{source_id}: invalid DOI")
        if not str(record.get("pmid", "")).isdigit():
            errors.append(f"{source_id}: invalid PMID")
        if not str(record.get("url", "")).startswith("https://pubmed.ncbi.nlm.nih.gov/"):
            errors.append(f"{source_id}: URL must be an HTTPS PubMed record")

    known_rule_ids: set[str] = set()
    linked_source_ids: set[str] = set()
    total_rules = 0
    for module in modules:
        if not isinstance(module, dict):
            errors.append("module record must be an object")
            continue
        path = CORE / str(module.get("path", ""))
        prefix = str(module.get("rule_prefix", ""))
        expected = int(module.get("expected_rules", 0))
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"cannot read {path.relative_to(REPO)}: {exc}")
            continue
        headings = list(HEADING.finditer(text))
        numbers = [int(match.group(1)) for match in headings]
        if numbers != list(range(1, expected + 1)):
            errors.append(f"{path.relative_to(REPO)}: expected headings 1..{expected}, got {numbers}")
        if "[CITE:" in text or "TODO" in text.upper():
            errors.append(f"{path.relative_to(REPO)}: unresolved citation placeholder")

        for index, match in enumerate(headings):
            number = int(match.group(1))
            rule_id = f"{prefix}_{number:02d}"
            known_rule_ids.add(rule_id)
            total_rules += 1
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            block = text[match.start():end]
            notes = SOURCE.findall(block)
            if len(notes) != 1:
                errors.append(f"{path.relative_to(REPO)} {rule_id}: expected exactly one Source line")
            elif not re.search(r"\b(?:19|20)\d{2}\b", notes[0]):
                errors.append(f"{path.relative_to(REPO)} {rule_id}: Source line needs a publication year")
            for source_id in SOURCE_ID.findall(block):
                linked_source_ids.add(source_id)
                record = verified_by_id.get(source_id)
                if record is None:
                    errors.append(f"{path.relative_to(REPO)} {rule_id}: unknown source-id {source_id}")
                elif record.get("rule_id") != rule_id:
                    errors.append(f"{source_id}: registry rule_id does not match {rule_id}")

        linked_prefixes = {
            str(record.get("rule_id", "")).split("_", 1)[0]
            for source_id, record in verified_by_id.items()
            if source_id in linked_source_ids
        }
        if prefix not in linked_prefixes:
            errors.append(f"{path.relative_to(REPO)}: no linked identifier-verified anchor")

    for source_id, record in verified_by_id.items():
        if source_id not in linked_source_ids:
            errors.append(f"{source_id}: verified source is not linked from a pitfall rule")
        if str(record.get("rule_id", "")) not in known_rule_ids:
            errors.append(f"{source_id}: unknown rule_id {record.get('rule_id')!r}")

    pending = total_rules - len({verified_by_id[source_id]["rule_id"] for source_id in linked_source_ids if source_id in verified_by_id})
    print(
        "pitfall provenance:",
        f"{total_rules} rules, {len(linked_source_ids)} identifier-verified anchors,",
        f"{pending} rules pending identifier-linked anchors",
    )
    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("validate_pitfall_sources: FAIL")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("validate_pitfall_sources: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
