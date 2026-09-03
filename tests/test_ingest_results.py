from __future__ import annotations

import hashlib
import json
import copy
import tempfile
import unittest
from pathlib import Path

from scripts import ingest_results, validate_profile


class ResultIngestionTests(unittest.TestCase):
    def _write(self, root: Path, name: str, content: str) -> Path:
        path = root / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_csv_normalization_is_stable_and_traceable(self) -> None:
        content = "Metric,Mean Value,2nd value\nAUROC,0.8100,1e2\nAccuracy,,0\n"
        with tempfile.TemporaryDirectory() as directory:
            path = self._write(Path(directory), "summary.csv", content)
            first = ingest_results.ingest(path, artifact_id="experiment-1")
            second = ingest_results.ingest(path, artifact_id="experiment-1")
            source_sha = hashlib.sha256(path.read_bytes()).hexdigest()
            output = Path(directory) / "result_artifact.json"
            output.write_text(json.dumps(first), encoding="utf-8")
            ok, detail = validate_profile.validate_one(output, "result_artifact")

        self.assertTrue(ok, detail)
        self.assertEqual(first, second)
        self.assertEqual(first["source"]["sha256"], source_sha)
        self.assertEqual(
            [column["column_id"] for column in first["columns"]],
            ["metric", "mean_value", "column_2nd_value"],
        )
        self.assertEqual(first["rows"][0]["cells"][1]["raw_value"], "0.8100")
        self.assertEqual(first["rows"][0]["cells"][1]["canonical_decimal"], "0.81")
        self.assertEqual(first["rows"][0]["cells"][2]["canonical_decimal"], "100")
        self.assertEqual(first["numeric_index"][0]["cell_id"], "r1.mean_value")

        tampered = copy.deepcopy(first)
        tampered["rows"][0]["cells"][1]["canonical_decimal"] = "0.99"
        tamper_errors = ingest_results.artifact_errors(tampered)
        self.assertTrue(any("normalized_sha256 does not match" in error for error in tamper_errors))

    def test_json_union_columns_and_scalar_types(self) -> None:
        content = '{"records":[{"Metric":"AUROC","Value":0.81,"Primary":true},'
        content += '{"Metric":"Accuracy","Note":null,"Value":1e2}]}'
        with tempfile.TemporaryDirectory() as directory:
            path = self._write(Path(directory), "summary.json", content)
            artifact = ingest_results.ingest(path)

        self.assertEqual(artifact["row_count"], 2)
        self.assertEqual([item["column_id"] for item in artifact["columns"]], [
            "metric", "value", "primary", "note"
        ])
        self.assertEqual(artifact["rows"][0]["cells"][2]["value_kind"], "boolean")
        self.assertEqual(artifact["rows"][1]["cells"][2]["value_kind"], "null")
        self.assertEqual(artifact["rows"][1]["cells"][1]["canonical_decimal"], "100")

    def test_duplicate_csv_headers_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write(Path(directory), "bad.csv", "metric,metric\nA,1\n")
            with self.assertRaisesRegex(ingest_results.IngestionError, "unique"):
                ingest_results.ingest(path)

    def test_nested_json_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write(Path(directory), "bad.json", '[{"metric":{"name":"AUROC"}}]')
            with self.assertRaisesRegex(ingest_results.IngestionError, "nested"):
                ingest_results.ingest(path)

    def test_size_and_format_limits_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = self._write(root, "large.csv", "a\n123\n")
            with self.assertRaisesRegex(ingest_results.IngestionError, "limit"):
                ingest_results.ingest(csv_path, max_bytes=2)
            txt_path = self._write(root, "summary.txt", "a\n1\n")
            with self.assertRaisesRegex(ingest_results.IngestionError, "format"):
                ingest_results.ingest(txt_path)

    def test_non_finite_csv_number_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write(Path(directory), "bad.csv", "metric,value\nAUROC,NaN\n")
            with self.assertRaisesRegex(ingest_results.IngestionError, "non-finite"):
                ingest_results.ingest(path)


if __name__ == "__main__":
    unittest.main()
