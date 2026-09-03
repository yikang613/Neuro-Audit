#!/usr/bin/env python3
"""Normalize small CSV/JSON summary-result tables into a stable evidence artifact.

This parser is deliberately narrow. It records source bytes, cell text, and
deterministic numeric forms; it does not infer the scientific meaning of a
column or accept nested/patient-level imaging data.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

DEFAULT_MAX_BYTES = 10 * 1024 * 1024
ARTIFACT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]+$")


class IngestionError(ValueError):
    """Raised when an input cannot be represented without guessing."""


def _canonical_decimal(value: Decimal) -> str:
    if not value.is_finite():
        raise IngestionError("non-finite numbers are not supported")
    if value == 0:
        return "0"
    rendered = format(value, "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return rendered


def _decimal_or_none(text: str) -> Decimal | None:
    stripped = text.strip()
    if not stripped:
        return None
    try:
        value = Decimal(stripped)
    except InvalidOperation:
        return None
    if not value.is_finite():
        raise IngestionError("non-finite numbers are not supported")
    return value


def _column_id(name: str, index: int, used: set[str]) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    base = re.sub(r"[^a-z0-9]+", "_", ascii_name.lower()).strip("_")
    if not base or not base[0].isalpha():
        base = f"column_{index + 1}" if not base else f"column_{base}"
    candidate = base
    suffix = 2
    while candidate in used:
        candidate = f"{base}_{suffix}"
        suffix += 1
    used.add(candidate)
    return candidate


def _read_csv(text: str) -> tuple[list[str], list[dict[str, Any]]]:
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        rows = list(reader)
    except csv.Error as exc:
        raise IngestionError(f"invalid CSV: {exc}") from exc
    if not rows:
        raise IngestionError("CSV must contain a header row")
    headers = [header.strip() for header in rows[0]]
    if not headers or any(not header for header in headers):
        raise IngestionError("CSV headers must be non-empty")
    if len(headers) != len(set(headers)):
        raise IngestionError("CSV headers must be unique")
    records: list[dict[str, Any]] = []
    for row_number, row in enumerate(rows[1:], start=2):
        if len(row) != len(headers):
            raise IngestionError(
                f"CSV row {row_number} has {len(row)} cells; expected {len(headers)}"
            )
        records.append(dict(zip(headers, row)))
    return headers, records


def _reject_json_constant(token: str) -> None:
    raise IngestionError(f"non-standard JSON number {token!r} is not supported")


def _read_json(text: str) -> tuple[list[str], list[dict[str, Any]]]:
    try:
        value = json.loads(
            text,
            parse_float=Decimal,
            parse_int=Decimal,
            parse_constant=_reject_json_constant,
        )
    except json.JSONDecodeError as exc:
        raise IngestionError(f"invalid JSON: {exc.msg}") from exc
    if isinstance(value, dict) and set(value) == {"records"}:
        value = value["records"]
    if not isinstance(value, list) or not value:
        raise IngestionError("JSON must be a non-empty array of objects or {'records': [...]} ")
    if not all(isinstance(item, dict) for item in value):
        raise IngestionError("every JSON record must be an object")

    headers: list[str] = []
    seen: set[str] = set()
    records = []
    for row_number, item in enumerate(value, start=1):
        record: dict[str, Any] = {}
        for key, cell in item.items():
            if not isinstance(key, str) or not key.strip():
                raise IngestionError(f"JSON row {row_number} has a non-string or empty key")
            if isinstance(cell, (dict, list)):
                raise IngestionError(
                    f"JSON row {row_number}, field {key!r} is nested; only scalar summary cells are supported"
                )
            if key not in seen:
                seen.add(key)
                headers.append(key)
            record[key] = cell
        records.append(record)
    if not headers:
        raise IngestionError("JSON records must contain at least one field")
    return headers, records


def _cell(value: Any, *, csv_input: bool) -> dict[str, str]:
    if csv_input:
        raw = str(value)
        if raw == "":
            return {"value_kind": "empty", "raw_value": ""}
        decimal = _decimal_or_none(raw)
        if decimal is not None:
            return {
                "value_kind": "number",
                "raw_value": raw,
                "canonical_decimal": _canonical_decimal(decimal),
            }
        return {"value_kind": "string", "raw_value": raw}

    if value is None:
        return {"value_kind": "null", "raw_value": "null"}
    if isinstance(value, bool):
        return {"value_kind": "boolean", "raw_value": "true" if value else "false"}
    if isinstance(value, Decimal):
        canonical = _canonical_decimal(value)
        return {"value_kind": "number", "raw_value": canonical, "canonical_decimal": canonical}
    if isinstance(value, str):
        return {"value_kind": "empty" if value == "" else "string", "raw_value": value}
    raise IngestionError(f"unsupported JSON scalar type: {type(value).__name__}")


def _inferred_kind(cells: list[dict[str, str]]) -> tuple[str, int]:
    kinds = {cell["value_kind"] for cell in cells if cell["value_kind"] not in {"empty", "null"}}
    nonempty = sum(cell["value_kind"] not in {"empty", "null"} for cell in cells)
    if not kinds:
        return "empty", nonempty
    if len(kinds) == 1:
        return next(iter(kinds)), nonempty
    return "mixed", nonempty


def normalized_sha256(artifact: dict[str, Any]) -> str:
    payload = {key: value for key, value in artifact.items() if key != "normalized_sha256"}
    canonical_bytes = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(canonical_bytes).hexdigest()


def artifact_errors(artifact: dict[str, Any]) -> list[str]:
    """Check invariants JSON Schema cannot express, including tamper evidence."""
    errors: list[str] = []
    columns = artifact.get("columns", [])
    rows = artifact.get("rows", [])
    numeric_index = artifact.get("numeric_index", [])
    if artifact.get("column_count") != len(columns):
        errors.append("column_count does not match columns length")
    if artifact.get("row_count") != len(rows):
        errors.append("row_count does not match rows length")

    column_ids = [column.get("column_id") for column in columns if isinstance(column, dict)]
    if len(column_ids) != len(set(column_ids)):
        errors.append("column_id values must be unique")
    expected_indices = list(range(len(columns)))
    if [column.get("index") for column in columns if isinstance(column, dict)] != expected_indices:
        errors.append("column indices must be contiguous and ordered from zero")

    expected_numeric: list[dict[str, Any]] = []
    for expected_row_number, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            continue
        if row.get("row_number") != expected_row_number:
            errors.append("row_number values must be contiguous and ordered from one")
        cells = row.get("cells", [])
        if [cell.get("column_id") for cell in cells if isinstance(cell, dict)] != column_ids:
            errors.append(f"row {expected_row_number} cells must match column order exactly")
        for cell in cells:
            if isinstance(cell, dict) and cell.get("value_kind") == "number":
                column_id = cell.get("column_id")
                expected_numeric.append(
                    {
                        "cell_id": f"r{expected_row_number}.{column_id}",
                        "row_number": expected_row_number,
                        "column_id": column_id,
                        "canonical_decimal": cell.get("canonical_decimal"),
                    }
                )
    if numeric_index != expected_numeric:
        errors.append("numeric_index does not exactly match numeric cells")

    if artifact.get("normalized_sha256") != normalized_sha256(artifact):
        errors.append("normalized_sha256 does not match artifact content")
    return errors


def ingest(path: Path, *, artifact_id: str | None = None, source_label: str | None = None,
           max_bytes: int = DEFAULT_MAX_BYTES) -> dict[str, Any]:
    if max_bytes <= 0:
        raise IngestionError("max_bytes must be positive")
    try:
        size = path.stat().st_size
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise IngestionError(f"cannot read input: {exc}") from exc
    if size > max_bytes:
        raise IngestionError(f"input is {size} bytes; limit is {max_bytes} bytes")
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise IngestionError("input must be UTF-8 encoded") from exc

    suffix = path.suffix.lower()
    if suffix == ".csv":
        headers, records = _read_csv(text)
        source_format = "csv"
    elif suffix == ".json":
        headers, records = _read_json(text)
        source_format = "json"
    else:
        raise IngestionError("unsupported input format; use .csv or .json")

    source_sha = hashlib.sha256(raw_bytes).hexdigest()
    resolved_id = artifact_id or f"result-{source_sha[:12]}"
    if not ARTIFACT_ID.fullmatch(resolved_id):
        raise IngestionError("artifact_id must match ^[a-z0-9][a-z0-9._-]+$")
    resolved_label = source_label or path.name
    if not resolved_label.strip():
        raise IngestionError("source_label must be non-empty")

    used_ids: set[str] = set()
    column_ids = [_column_id(header, index, used_ids) for index, header in enumerate(headers)]
    rows: list[dict[str, Any]] = []
    column_cells: list[list[dict[str, str]]] = [[] for _ in headers]
    numeric_index: list[dict[str, Any]] = []
    for row_number, record in enumerate(records, start=1):
        cells: list[dict[str, str]] = []
        for index, (header, column_id) in enumerate(zip(headers, column_ids)):
            raw_cell = record.get(header, None)
            normalized = _cell(raw_cell, csv_input=source_format == "csv")
            cell = {"column_id": column_id, **normalized}
            cells.append(cell)
            column_cells[index].append(cell)
            if cell["value_kind"] == "number":
                numeric_index.append(
                    {
                        "cell_id": f"r{row_number}.{column_id}",
                        "row_number": row_number,
                        "column_id": column_id,
                        "canonical_decimal": cell["canonical_decimal"],
                    }
                )
        rows.append({"row_number": row_number, "cells": cells})

    columns = []
    for index, (source_name, column_id) in enumerate(zip(headers, column_ids)):
        inferred_kind, nonempty_count = _inferred_kind(column_cells[index])
        columns.append(
            {
                "index": index,
                "source_name": source_name,
                "column_id": column_id,
                "inferred_kind": inferred_kind,
                "nonempty_count": nonempty_count,
            }
        )

    artifact: dict[str, Any] = {
        "schema_version": "1.0.0",
        "artifact_id": resolved_id,
        "source": {"source_name": resolved_label, "format": source_format, "sha256": source_sha},
        "row_count": len(rows),
        "column_count": len(columns),
        "columns": columns,
        "rows": rows,
        "numeric_index": numeric_index,
        "warnings": [
            "Column meanings were not inferred; scientific interpretation requires user confirmation.",
            "This artifact records supplied summary values and is not an independent statistical verification.",
        ],
    }
    artifact["normalized_sha256"] = normalized_sha256(artifact)
    return artifact


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 CSV or JSON summary-result table")
    parser.add_argument("--output", type=Path, help="write JSON here; stdout when omitted")
    parser.add_argument("--artifact-id")
    parser.add_argument("--source-label", help="non-sensitive source label stored instead of a full path")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--force", action="store_true", help="replace an existing output file")
    args = parser.parse_args()
    try:
        artifact = ingest(
            args.input,
            artifact_id=args.artifact_id,
            source_label=args.source_label,
            max_bytes=args.max_bytes,
        )
        rendered = json.dumps(artifact, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            if args.output.exists() and not args.force:
                raise IngestionError(f"output already exists: {args.output}; use --force to replace it")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
            print(f"wrote {args.output}")
        else:
            print(rendered, end="")
    except IngestionError as exc:
        print(f"ingest_results: FAIL ({exc})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
