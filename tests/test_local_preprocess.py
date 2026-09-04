from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from scripts import local_preprocess, validate_profile


class LocalPreprocessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name).resolve()
        self.bids = self.root / "bids"
        participant = self.bids / "sub-PILOTSECRET" / "func"
        participant.mkdir(parents=True)
        (self.bids / "dataset_description.json").write_text(
            json.dumps({"Name": "Synthetic pilot", "BIDSVersion": "1.10.0"}),
            encoding="utf-8",
        )
        (participant / "sub-PILOTSECRET_task-rest_bold.nii.gz").write_bytes(b"")
        (participant / "sub-PILOTSECRET_task-rest_bold.json").write_text(
            json.dumps({"TaskName": "rest"}), encoding="utf-8"
        )
        self.templateflow = self.root / "templateflow"
        self.templateflow.mkdir()
        (self.templateflow / "synthetic.txt").write_text("fixture", encoding="utf-8")
        self.output_parent = self.root / "derivatives"
        self.work_parent = self.root / "work"
        self.output_parent.mkdir()
        self.work_parent.mkdir()
        self.output = self.output_parent / "mriqc-pilot"
        self.work = self.work_parent / "mriqc-pilot"
        self.state_home = self.root / "private-state"
        self.request = {
            "schema_version": "1.0.0",
            "bids_input": {
                "path": str(self.bids),
                "deidentified_bids_confirmed": True,
            },
            "output_dir": {"path": str(self.output), "must_not_exist": True},
            "work_dir": {"path": str(self.work), "must_not_exist": True},
            "templateflow_dir": {
                "path": str(self.templateflow),
                "mount_mode": "read_only",
            },
            "bids_validator": {
                "application": "bids-validator",
                "version": "1.14.7",
            },
            "runtime": {
                "kind": "docker",
                "image_reference": "nipreps/mriqc:24.0.1@sha256:" + "a" * 64,
                "application": "mriqc",
                "version": "24.0.1",
            },
            "pipeline": {
                "name": "mriqc",
                "version": "24.0.1",
                "participant_label": "PILOTSECRET",
                "resources": {
                    "cpus": 4,
                    "omp_threads": 2,
                    "memory_gb": 16,
                    "timeout_minutes": 120,
                },
            },
            "privacy": {
                "network_access": False,
                "telemetry": False,
                "surface_reconstruction": False,
            },
        }

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def _plan(self) -> dict:
        return local_preprocess.build_plan(copy.deepcopy(self.request))

    def _save_and_approve(self, plan: dict) -> None:
        local_preprocess.save_plan(plan, state_home=self.state_home)
        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            with redirect_stdout(io.StringIO()):
                local_preprocess.approve_plan(
                    plan["plan_id"],
                    state_home=self.state_home,
                    input_fn=lambda _prompt: f"APPROVE {plan['plan_id']}",
                )

    def _executor(self, calls: list[list[str]], *, validator_report: bool = True):
        def execute(
            argv: list[str],
            stdout_path: Path,
            stderr_path: Path,
            **_kwargs: object,
        ) -> int:
            calls.append(list(argv))
            stderr_path.write_text("", encoding="utf-8")
            if argv[-1] == "--version":
                version = "1.14.7" if argv[0] == "bids-validator" else "MRIQC 24.0.1"
                stdout_path.write_text(version + "\n", encoding="utf-8")
            elif argv[0] == "bids-validator":
                stdout_path.write_text("synthetic validation\n", encoding="utf-8")
                if validator_report:
                    report = Path(argv[argv.index("--outfile") + 1])
                    report.write_text("{}\n", encoding="utf-8")
            else:
                stdout_path.write_text("synthetic pipeline\n", encoding="utf-8")
                (self.output / "sub-PILOTSECRET_report.html").write_text(
                    "synthetic output", encoding="utf-8"
                )
            return 0

        return execute

    def test_plan_is_deterministic_valid_and_public_summary_is_redacted(self) -> None:
        first = self._plan()
        second = self._plan()
        self.assertEqual(first, second)
        self.assertEqual(local_preprocess.plan_errors(first), [])

        summary = local_preprocess.redacted_plan_summary(first)
        text = json.dumps(summary, sort_keys=True)
        for private_value in (
            str(self.bids),
            str(self.output),
            str(self.templateflow),
            "PILOTSECRET",
            self.request["runtime"]["image_reference"],
        ):
            self.assertNotIn(private_value, text)
        self.assertFalse(summary["raw_paths_disclosed"])
        self.assertFalse(summary["argv_disclosed"])

    def test_docker_argv_is_fixed_networkless_and_mounts_inputs_read_only(self) -> None:
        plan = self._plan()
        argv = local_preprocess.build_pipeline_argv(plan)
        text = " ".join(argv)
        self.assertEqual(argv[:2], ["docker", "run"])
        self.assertIn("--pull never", text)
        self.assertIn("--network none", text)
        self.assertIn("--read-only", argv)
        self.assertIn("--cap-drop ALL", text)
        self.assertIn(f"src={self.bids},dst=/data,readonly", text)
        self.assertIn(f"src={self.templateflow},dst=/templateflow,readonly", text)
        self.assertIn("--no-sub", argv)
        self.assertIn("--notrack", argv)
        self.assertNotIn("sh", argv)
        self.assertNotIn("bash", argv)

    def test_apptainer_image_digest_and_read_only_binds_are_enforced(self) -> None:
        image = self.root / "containers" / "fmriprep.sif"
        image.parent.mkdir()
        image.write_bytes(b"synthetic container")
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        request = copy.deepcopy(self.request)
        request["runtime"] = {
            "kind": "apptainer",
            "image_path": str(image),
            "image_sha256": digest,
            "application": "fmriprep",
            "version": "25.2.5",
        }
        request["pipeline"]["name"] = "fmriprep"
        request["pipeline"]["version"] = "25.2.5"
        plan = local_preprocess.build_plan(request)
        argv = local_preprocess.build_pipeline_argv(plan)
        text = " ".join(argv)
        self.assertEqual(argv[:2], ["apptainer", "run"])
        self.assertIn("--cleanenv", argv)
        self.assertIn("--containall", argv)
        self.assertIn(f"{self.bids}:/data:ro", text)
        self.assertIn(f"{self.templateflow}:/templateflow:ro", text)
        self.assertIn("--fs-no-reconall", argv)

        request["runtime"]["image_sha256"] = "0" * 64
        with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "SHA-256"):
            local_preprocess.build_plan(request)

    def test_paths_extra_arguments_and_resource_escalation_fail_closed(self) -> None:
        overlap = copy.deepcopy(self.request)
        overlap["output_dir"]["path"] = str(self.bids / "derivatives")
        with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "disjoint"):
            local_preprocess.build_plan(overlap)

        arbitrary = copy.deepcopy(self.request)
        arbitrary["pipeline"]["extra_args"] = ["--unknown"]
        self.assertTrue(local_preprocess.request_errors(arbitrary))

        resources = copy.deepcopy(self.request)
        resources["pipeline"]["resources"]["cpus"] = 65
        self.assertTrue(local_preprocess.request_errors(resources))

    def test_approval_is_exact_private_and_one_time(self) -> None:
        plan = self._plan()
        local_preprocess.save_plan(plan, state_home=self.state_home)
        with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "already exists"):
            local_preprocess.save_plan(plan, state_home=self.state_home)

        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            with redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "cancelled"):
                    local_preprocess.approve_plan(
                        plan["plan_id"],
                        state_home=self.state_home,
                        input_fn=lambda _prompt: "yes",
                    )
                receipt = local_preprocess.approve_plan(
                    plan["plan_id"],
                    state_home=self.state_home,
                    input_fn=lambda _prompt: f"APPROVE {plan['plan_id']}",
                )
        self.assertTrue(receipt["interactive_user_receipt"])
        self.assertNotIn(str(self.bids), json.dumps(receipt))

    def test_run_without_separate_approval_is_blocked(self) -> None:
        plan = self._plan()
        local_preprocess.save_plan(plan, state_home=self.state_home)
        calls: list[list[str]] = []
        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "approval"):
                local_preprocess.run_approved_plan(
                    plan["plan_id"],
                    state_home=self.state_home,
                    executor=self._executor(calls),
                )
        self.assertEqual(calls, [])
        self.assertFalse(self.output.exists())

    def test_approved_synthetic_run_records_exact_private_provenance(self) -> None:
        plan = self._plan()
        self._save_and_approve(plan)
        calls: list[list[str]] = []
        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            record = local_preprocess.run_approved_plan(
                plan["plan_id"],
                state_home=self.state_home,
                executor=self._executor(calls),
            )
        self.assertEqual(record["status"], "succeeded")
        self.assertEqual([item["stage"] for item in record["commands"]], [
            "container_version",
            "validator_version",
            "bids_validation",
            "pipeline",
        ])
        self.assertEqual(len(calls), 4)
        self.assertEqual(record["output_inventory"]["file_count"], 1)
        self.assertEqual(local_preprocess._schema_errors(record, "local_run_record"), [])

        public = json.dumps(local_preprocess.redacted_run_summary(record), sort_keys=True)
        self.assertNotIn(str(self.bids), public)
        self.assertNotIn("PILOTSECRET", public)
        self.assertNotIn("docker", public)

        stored = self.state_home / "runs" / plan["plan_id"].split(":", 1)[1]
        stored_record = json.loads((stored / "run-record.json").read_text(encoding="utf-8"))
        self.assertEqual(stored_record["commands"][3]["argv"], calls[3])

    def test_missing_validator_json_stops_before_pipeline(self) -> None:
        plan = self._plan()
        self._save_and_approve(plan)
        calls: list[list[str]] = []
        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            record = local_preprocess.run_approved_plan(
                plan["plan_id"],
                state_home=self.state_home,
                executor=self._executor(calls, validator_report=False),
            )
        self.assertEqual(record["status"], "failed")
        self.assertEqual(len(calls), 3)
        self.assertFalse(self.output.joinpath("sub-PILOTSECRET_report.html").exists())

    def test_container_version_mismatch_stops_before_validator(self) -> None:
        plan = self._plan()
        self._save_and_approve(plan)
        calls: list[list[str]] = []

        def mismatched(
            argv: list[str],
            stdout_path: Path,
            stderr_path: Path,
            **_kwargs: object,
        ) -> int:
            calls.append(list(argv))
            stdout_path.write_text("MRIQC 0.0.0\n", encoding="utf-8")
            stderr_path.write_text("", encoding="utf-8")
            return 0

        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            record = local_preprocess.run_approved_plan(
                plan["plan_id"],
                state_home=self.state_home,
                executor=mismatched,
            )
        self.assertEqual(record["status"], "failed")
        self.assertEqual(len(calls), 1)
        self.assertEqual(record["commands"][0]["stage"], "container_version")

    def test_input_change_after_approval_stops_before_execution(self) -> None:
        plan = self._plan()
        self._save_and_approve(plan)
        (self.bids / "sub-PILOTSECRET" / "new.json").write_text("{}", encoding="utf-8")
        calls: list[list[str]] = []
        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "changed"):
                local_preprocess.run_approved_plan(
                    plan["plan_id"],
                    state_home=self.state_home,
                    executor=self._executor(calls),
                )
        self.assertEqual(calls, [])
        self.assertFalse(self.output.exists())

    def test_same_size_input_change_is_detected_by_content_fingerprint(self) -> None:
        plan = self._plan()
        self._save_and_approve(plan)
        sidecar = (
            self.bids
            / "sub-PILOTSECRET"
            / "func"
            / "sub-PILOTSECRET_task-rest_bold.json"
        )
        before = sidecar.stat().st_size
        sidecar.write_text(json.dumps({"TaskName": "task"}), encoding="utf-8")
        self.assertEqual(sidecar.stat().st_size, before)

        calls: list[list[str]] = []
        with mock.patch.object(local_preprocess, "_private_permissions", return_value=True):
            with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "changed"):
                local_preprocess.run_approved_plan(
                    plan["plan_id"],
                    state_home=self.state_home,
                    executor=self._executor(calls),
                )
        self.assertEqual(calls, [])

    def test_plan_hash_tampering_is_detected(self) -> None:
        plan = self._plan()
        plan["request"]["pipeline"]["resources"]["memory_gb"] = 32
        self.assertIn("immutable", local_preprocess.plan_errors(plan)[0])

    @unittest.skipUnless(os.name == "nt", "Windows-specific fail-closed boundary")
    def test_windows_cannot_approve_when_private_acl_is_unverified(self) -> None:
        plan = self._plan()
        local_preprocess.save_plan(plan, state_home=self.state_home)
        with self.assertRaisesRegex(local_preprocess.LocalPreprocessError, "Linux/WSL"):
            local_preprocess.approve_plan(
                plan["plan_id"],
                state_home=self.state_home,
                input_fn=lambda _prompt: f"APPROVE {plan['plan_id']}",
            )


class LocalContractExampleTests(unittest.TestCase):
    def test_examples_validate(self) -> None:
        repository = Path(__file__).resolve().parent.parent
        for kind in (
            "local_preprocess_request",
            "local_execution_plan",
            "local_run_record",
        ):
            with self.subTest(kind=kind):
                path = repository / "shared" / "contracts" / f"{kind}.example.json"
                ok, detail = validate_profile.validate_one(path, kind)
                self.assertTrue(ok, detail)


if __name__ == "__main__":
    unittest.main()
