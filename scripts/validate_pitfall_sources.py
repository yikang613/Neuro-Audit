#!/usr/bin/env python3
"""Validate MRI pitfall coverage and links to central evidence registries.

This is an offline integrity check. It does not upgrade identifier-linked
sources to semantically content-verified evidence.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    from scripts import validate_evidence_registry
except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
    import validate_evidence_registry  # type: ignore

REPO = Path(__file__).resolve().parent.parent
CORE = REPO / "shared" / "core"
PROVENANCE = CORE / "pitfall-provenance.json"
HEADING = re.compile(r"^###\s+(\d+)\.\s+", re.MULTILINE)
SOURCE = re.compile(r"^\*\*Source:\*\*\s+(.+)$", re.MULTILINE)
SOURCE_ID = re.compile(r"<!--\s*source-id:\s*([a-z0-9-]+)\s*-->")


def _resolve_registry(relative: str) -> Path:
    return (CORE / relative).resolve()


def validate() -> list[str]:
    errors: list[str] = []
    try:
        provenance = json.loads(PROVENANCE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load {PROVENANCE.relative_to(REPO)}: {exc}"]
    if provenance.get("schema_version") != "1.0.0":
        errors.append("pitfall provenance schema_version must be 1.0.0")
    modules = provenance.get("modules")
    if not isinstance(modules, list) or not modules:
        return errors + ["pitfall provenance modules must be a non-empty list"]

    source_path = _resolve_registry(str(provenance.get("source_registry", "")))
    rule_path = _resolve_registry(str(provenance.get("rule_registry", "")))
    registry_errors = validate_evidence_registry.validate(source_path, rule_path)
    errors.extend(f"registry: {error}" for error in registry_errors)
    if registry_errors:
        return errors

    source_doc = json.loads(source_path.read_text(encoding="utf-8"))
    rule_doc = json.loads(rule_path.read_text(encoding="utf-8"))
    sources_by_id = {item["source_id"]: item for item in source_doc["sources"]}
    rules_by_id = {item["rule_id"]: item for item in rule_doc["rules"]}

    total_rules = 0
    linked_source_ids: set[str] = set()
    for module in modules:
        if not isinstance(module, dict):
            errors.append("module record must be an object")
            continue
        path = CORE / str(module.get("path", ""))
        prefix = str(module.get("rule_prefix", ""))
        expected = int(module.get("expected_rules", 0))
        anchor_rule_id = str(module.get("anchor_rule_id", ""))
        anchor_source_id = str(module.get("anchor_source_id", ""))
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

        anchor_found = False
        for index, match in enumerate(headings):
            number = int(match.group(1))
            rule_id = f"{prefix}_{number:02d}"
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
                if source_id not in sources_by_id:
                    errors.append(f"{path.relative_to(REPO)} {rule_id}: unknown source-id {source_id}")
                if rule_id == anchor_rule_id and source_id == anchor_source_id:
                    anchor_found = True

        registered_rule = rules_by_id.get(anchor_rule_id)
        if registered_rule is None:
            errors.append(f"{path.relative_to(REPO)}: missing registered anchor rule {anchor_rule_id}")
        elif anchor_source_id not in registered_rule["source_ids"]:
            errors.append(f"{anchor_rule_id}: registered rule does not link {anchor_source_id}")
        if anchor_source_id not in sources_by_id:
            errors.append(f"{path.relative_to(REPO)}: unknown registered anchor {anchor_source_id}")
        if not anchor_found:
            errors.append(
                f"{path.relative_to(REPO)}: expected {anchor_rule_id} marker for {anchor_source_id}"
            )

    pending = total_rules - len(rules_by_id)
    if not errors:
        print(
            "pitfall provenance:",
            f"{total_rules} rules, {len(linked_source_ids)} identifier-linked MRI anchors,",
            f"{pending} rules pending normalized registry cards",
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
