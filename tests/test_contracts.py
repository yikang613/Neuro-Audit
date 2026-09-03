from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from scripts import run_evals, validate_evidence_registry, validate_pitfall_sources, validate_profile

REPO = Path(__file__).resolve().parent.parent
CONTRACTS = REPO / "shared" / "contracts"


class ContractTests(unittest.TestCase):
    def test_every_contract_example_validates(self) -> None:
        examples = sorted(CONTRACTS.glob("*.example.json"))
        self.assertGreaterEqual(len(examples), 7)
        for example in examples:
            kind = validate_profile._kind_from_filename(example)
            ok, detail = validate_profile.validate_one(example, kind or "")
            self.assertTrue(ok, f"{example.name}: {detail}")

    def test_absence_evidence_cannot_fabricate_a_quote(self) -> None:
        finding = json.loads((CONTRACTS / "finding.example.json").read_text(encoding="utf-8"))
        absence = copy.deepcopy(finding)
        absence["evidence"] = [
            {
                "evidence_kind": "absence",
                "source_kind": "manuscript",
                "source_id": "example-methods",
                "locator": "Methods",
                "rule_id": "VENUE_METHODS_01",
                "inspected_scope": "complete Methods section",
                "quote": "This sentence was never present."
            }
        ]
        errors = run_evals._finding_errors(absence)
        self.assertTrue(any("should not be valid" in error for error in errors), errors)

        del absence["evidence"][0]["quote"]
        self.assertEqual(run_evals._finding_errors(absence), [])

    def test_result_cell_requires_exact_locator_and_hash(self) -> None:
        finding = json.loads((CONTRACTS / "finding.example.json").read_text(encoding="utf-8"))
        finding["evidence"] = [
            {
                "evidence_kind": "result_cell",
                "source_kind": "results_artifact",
                "source_id": "synthetic-result",
                "locator": "numeric_index",
                "source_hash_sha256": "a" * 64,
                "cell_id": "r1.value",
                "canonical_decimal": "0.81",
            }
        ]
        self.assertEqual(run_evals._finding_errors(finding), [])
        del finding["evidence"][0]["cell_id"]
        errors = run_evals._finding_errors(finding)
        self.assertTrue(any("cell_id" in error for error in errors), errors)


class EvalTests(unittest.TestCase):
    def test_all_committed_eval_cases_pass(self) -> None:
        files = run_evals.discover()
        self.assertGreaterEqual(len(files), 2)
        for path in files:
            count, errors = run_evals.check_file(path)
            self.assertGreater(count, 0)
            self.assertEqual(errors, [], f"{path}: {errors}")

    def test_hallucinated_quote_fails_grounding_check(self) -> None:
        finding = json.loads((CONTRACTS / "finding.example.json").read_text(encoding="utf-8"))
        finding["evidence"][0]["source_id"] = "tiny-source"
        finding["evidence"][0]["quote"] = "not present"
        case = {
            "id": "negative-grounding",
            "name": "negative grounding fixture",
            "type": "audit",
            "source_id": "tiny-source",
            "source_text": "Only this text exists.",
            "response": "response.json",
            "assertions": {"required_rule_ids": ["CORE_01"], "minimum_findings": 1}
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "response.json").write_text(json.dumps({"findings": [finding]}), encoding="utf-8")
            errors = run_evals.grade_audit(case, root)
        self.assertTrue(any("not verbatim" in error for error in errors), errors)

    def test_unapproved_number_fails_draft_eval(self) -> None:
        case = {
            "response": "response.txt",
            "assertions": {
                "required_substrings": [],
                "forbidden_patterns": [],
                "allowed_numeric_literals": ["10", "5"]
            }
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "response.txt").write_text("We used 10 seeds, 5 folds, and invented n = 99.", encoding="utf-8")
            errors = run_evals.grade_draft(case, root)
        self.assertTrue(any("99" in error for error in errors), errors)


class ProvenanceTests(unittest.TestCase):
    def test_evidence_registries_are_internally_consistent(self) -> None:
        self.assertEqual(validate_evidence_registry.validate(), [])

    def test_pitfall_catalog_has_complete_sources_and_verified_anchors(self) -> None:
        self.assertEqual(validate_pitfall_sources.validate(), [])


class PackagingTests(unittest.TestCase):
    def test_only_implemented_skills_are_exposed(self) -> None:
        names = {path.name for path in (REPO / "skills").iterdir() if path.is_dir()}
        self.assertEqual(
            names,
            {"neuro-audit", "neuro-preprocess", "neuro-review", "neuro-write"},
        )

    def test_manifest_resource_paths_exist(self) -> None:
        for skill_dir in sorted(path for path in (REPO / "skills").iterdir() if path.is_dir()):
            skill_name = skill_dir.name
            manifest = yaml.safe_load((skill_dir / "manifest.yaml").read_text(encoding="utf-8"))
            paths = list(manifest.get("always_load", []))
            for item in manifest.get("references", {}).get("on_demand", []):
                paths.append(item["path"])
            for relative in paths:
                resolved = (skill_dir / relative).resolve()
                self.assertTrue(resolved.exists(), f"{skill_name}: missing {relative}")

    def test_platform_manifest_versions_match(self) -> None:
        codex = json.loads((REPO / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(codex["name"], claude["name"])
        self.assertEqual(codex["version"], claude["version"])


if __name__ == "__main__":
    unittest.main()
