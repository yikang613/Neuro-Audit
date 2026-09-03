from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts import validate_evidence_registry


class EvidenceRegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sources = json.loads(validate_evidence_registry.DEFAULT_SOURCES.read_text(encoding="utf-8"))
        self.rules = json.loads(validate_evidence_registry.DEFAULT_RULES.read_text(encoding="utf-8"))

    def _validate(self, sources: dict, rules: dict) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_path = root / "sources.json"
            rule_path = root / "rules.json"
            source_path.write_text(json.dumps(sources), encoding="utf-8")
            rule_path.write_text(json.dumps(rules), encoding="utf-8")
            return validate_evidence_registry.validate(source_path, rule_path)

    def test_committed_registry_is_valid(self) -> None:
        self.assertEqual(validate_evidence_registry.validate(), [])

    def test_unknown_source_reference_fails(self) -> None:
        rules = copy.deepcopy(self.rules)
        rules["rules"][0]["source_ids"] = ["missing-source"]
        errors = self._validate(self.sources, rules)
        self.assertTrue(any("unknown source_id missing-source" in error for error in errors), errors)

    def test_content_verified_rule_requires_content_verified_source(self) -> None:
        rules = copy.deepcopy(self.rules)
        rules["rules"][0]["evidence_policy"]["external_support"] = "content_verified"
        errors = self._validate(self.sources, rules)
        self.assertTrue(any("not content-verified" in error for error in errors), errors)

    def test_pubmed_url_must_match_pmid(self) -> None:
        sources = copy.deepcopy(self.sources)
        sources["sources"][0]["identifiers"]["official_url"] = (
            "https://pubmed.ncbi.nlm.nih.gov/123/"
        )
        errors = self._validate(sources, self.rules)
        self.assertTrue(any("PMID does not match" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
