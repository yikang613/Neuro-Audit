from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from scripts import build_preprocess_plan, manage_cluster_profile, validate_profile

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / "shared" / "contracts" / "cluster_profile.example.json"


class ClusterProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_example_has_schema_and_semantic_validity(self) -> None:
        self.assertEqual(manage_cluster_profile.validate_profile_data(self.profile), [])

    def test_input_and_output_roots_cannot_overlap(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["paths"]["output_roots"][0]["path"] = "/example/project/bids/derivatives"
        errors = manage_cluster_profile.validate_profile_data(profile)
        self.assertTrue(any("must not contain" in error for error in errors), errors)

    def test_filesystem_root_and_relative_paths_fail_closed(self) -> None:
        for unsafe in ("/", "relative/path", "C:\\"):
            with self.subTest(path=unsafe):
                profile = copy.deepcopy(self.profile)
                profile["paths"]["input_roots"][0]["path"] = unsafe
                errors = manage_cluster_profile.validate_profile_data(profile)
                self.assertTrue(errors)

    def test_profile_home_cannot_be_the_public_repository(self) -> None:
        with self.assertRaisesRegex(manage_cluster_profile.ProfileError, "outside"):
            manage_cluster_profile.profile_path("accre", profile_home=REPO)

    def test_raw_ssh_command_and_llm_visibility_are_not_configurable(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["connection"]["ssh_command"] = "ssh host && arbitrary-command"
        profile["privacy"]["reveal_paths_to_llm"] = True
        errors = manage_cluster_profile.validate_profile_data(profile)
        self.assertTrue(any("ssh_command" in error for error in errors), errors)
        self.assertTrue(any("False was expected" in error for error in errors), errors)

    def test_private_write_refuses_overwrite_and_status_redacts_values(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            profile_home = Path(directory)
            path = manage_cluster_profile.write_private_profile(
                self.profile, profile_home=profile_home
            )
            stored, private = manage_cluster_profile.read_private_profile(
                self.profile["profile_id"], profile_home=profile_home
            )
            summary = manage_cluster_profile.redacted_summary(stored, private=private)

            with self.assertRaisesRegex(manage_cluster_profile.ProfileError, "will not overwrite"):
                manage_cluster_profile.write_private_profile(
                    self.profile, profile_home=profile_home
                )

        summary_text = json.dumps(summary, sort_keys=True)
        self.assertNotIn("/example/project/bids", summary_text)
        self.assertNotIn("/example/containers", summary_text)
        self.assertNotIn("example_lab", summary_text)
        self.assertNotIn("ssh-profile-example", summary_text)
        self.assertFalse(summary["raw_profile_disclosed"])
        if os.name != "nt":
            self.assertTrue(private)
            self.assertEqual(path.stat().st_mode & 0o077, 0)


class ExecutionPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def _build(self, **overrides: object) -> dict:
        kwargs = {
            "permissions_are_private": True,
            "input_alias": "bids-input",
            "output_alias": "derivatives",
            "container_alias": "fmriprep-stable",
            "pipeline": "fmriprep",
            "version": "25.1.1",
            "participant_labels": ["01"],
            "cpus_per_task": 4,
            "memory_gb": 16,
            "walltime_minutes": 120,
        }
        kwargs.update(overrides)
        return build_preprocess_plan.build_cluster_plan(self.profile, **kwargs)

    def test_dry_run_is_deterministic_schema_valid_and_opaque(self) -> None:
        first = self._build()
        second = self._build()
        self.assertEqual(first, second)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "execution_plan.json"
            output.write_text(json.dumps(first), encoding="utf-8")
            ok, detail = validate_profile.validate_one(output, "execution_plan")
        self.assertTrue(ok, detail)

        text = json.dumps(first, sort_keys=True)
        for private_value in (
            "/example/project/bids",
            "/example/project/derivatives",
            "/example/containers/fmriprep.sif",
            "example_lab",
            "ssh-profile-example",
        ):
            self.assertNotIn(private_value, text)
        self.assertNotIn("ssh", text.lower())
        self.assertNotIn("sbatch", text.lower())
        self.assertEqual(first["approval"]["state"], "dry_run")
        self.assertIn("human_submission_approval_pending", first["blockers"])

    def test_missing_digest_and_unverified_permissions_remain_blockers(self) -> None:
        plan = self._build(permissions_are_private=False)
        self.assertIn("container_digest_unverified", plan["blockers"])
        self.assertIn("profile_permissions_unverified", plan["blockers"])

        self.profile["runtime"]["images"][0]["sha256"] = "c" * 64
        declared_only = self._build()
        self.assertIn("container_digest_unverified", declared_only["blockers"])

    def test_resource_ceiling_is_enforced(self) -> None:
        with self.assertRaisesRegex(build_preprocess_plan.PlanError, "exceeds"):
            self._build(memory_gb=65)

    def test_plan_fingerprint_detects_tampering(self) -> None:
        plan = self._build()
        plan["resources"]["memory_gb"] = 32
        self.assertTrue(build_preprocess_plan.plan_errors(plan))

    def test_unapproved_alias_and_pipeline_version_fail_closed(self) -> None:
        with self.assertRaisesRegex(build_preprocess_plan.PlanError, "unknown input alias"):
            self._build(input_alias="other-lab")
        with self.assertRaisesRegex(build_preprocess_plan.PlanError, "does not match"):
            self._build(version="latest")
        with self.assertRaisesRegex(build_preprocess_plan.PlanError, "de-identified"):
            self._build(participant_labels=["Patient_01"])


if __name__ == "__main__":
    unittest.main()
