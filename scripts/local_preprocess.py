#!/usr/bin/env python3
"""Plan, approve, run, and inspect a local single-subject MRI pilot.

Real-data plans and provenance stay in the private Neuro-Preprocess state home.
The public CLI never prints the plan, paths, participant label, image reference,
or exact argv. Execution uses fixed argv templates and ``shell=False``.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

try:
    from scripts import manage_cluster_profile
except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
    import manage_cluster_profile  # type: ignore

REPO = Path(__file__).resolve().parent.parent
CONTRACTS = REPO / "shared" / "contracts"
PLAN_ID_RE = re.compile(r"^local-plan-sha256:([a-f0-9]{64})$")
MAX_DATASET_DESCRIPTION_BYTES = 64 * 1024
MAX_INVENTORY_FILES = 100_000
MAX_OUTPUT_INVENTORY_FILES = 1_000_000
MAX_VERSION_LOG_BYTES = 1024 * 1024
MAX_VALIDATION_REPORT_BYTES = 10 * 1024 * 1024


class LocalPreprocessError(ValueError):
    """A local request, plan, approval, or run failed closed."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical_bytes(data: Any) -> bytes:
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path, *, max_bytes: int | None = None) -> str:
    digest = hashlib.sha256()
    observed = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            observed += len(chunk)
            if max_bytes is not None and observed > max_bytes:
                raise LocalPreprocessError("file exceeds the allowed validation size")
            digest.update(chunk)
    return digest.hexdigest()


def _schema_errors(data: Any, kind: str) -> list[str]:
    try:
        from jsonschema import Draft202012Validator
        from referencing import Registry, Resource
    except ImportError as exc:
        raise LocalPreprocessError("jsonschema is required; install requirements.txt") from exc
    schema = json.loads((CONTRACTS / f"{kind}.schema.json").read_text(encoding="utf-8"))
    registry = Registry()
    for schema_path in CONTRACTS.glob("*.schema.json"):
        referenced = json.loads(schema_path.read_text(encoding="utf-8"))
        if isinstance(referenced.get("$id"), str):
            registry = registry.with_resource(
                referenced["$id"], Resource.from_contents(referenced)
            )
    errors = sorted(
        Draft202012Validator(schema, registry=registry).iter_errors(data),
        key=lambda error: list(error.absolute_path),
    )
    rendered: list[str] = []
    for error in errors:
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        rendered.append(f"{location}: {error.message}")
    return rendered


def _path_is_within(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def _absolute_without_symlinks(value: str, *, must_exist: bool) -> Path:
    raw = Path(value).expanduser()
    if not raw.is_absolute():
        raise LocalPreprocessError("all local paths must be absolute")
    if any(character in value for character in ("\r", "\n", "\0", ",")):
        raise LocalPreprocessError("local paths contain a forbidden character")
    absolute = Path(os.path.abspath(raw))
    try:
        resolved = raw.resolve(strict=must_exist)
    except OSError as exc:
        raise LocalPreprocessError("a required local path does not exist") from exc
    if os.path.normcase(str(absolute)) != os.path.normcase(str(resolved)):
        raise LocalPreprocessError("symlinks are not accepted in local pilot paths")
    if resolved == Path(resolved.anchor):
        raise LocalPreprocessError("filesystem roots are not accepted")
    return resolved


def _new_directory_path(value: str) -> Path:
    candidate = _absolute_without_symlinks(value, must_exist=False)
    if candidate.exists():
        raise LocalPreprocessError("output and work directories must not already exist")
    parent = _absolute_without_symlinks(str(candidate.parent), must_exist=True)
    if not parent.is_dir():
        raise LocalPreprocessError("output and work parents must be directories")
    return parent / candidate.name


def _assert_disjoint(named_paths: dict[str, Path]) -> None:
    items = list(named_paths.items())
    for index, (left_name, left_path) in enumerate(items):
        for right_name, right_path in items[index + 1 :]:
            if _path_is_within(left_path, right_path) or _path_is_within(right_path, left_path):
                raise LocalPreprocessError(
                    f"local paths must be disjoint: {left_name} and {right_name}"
                )


def _validate_dataset_description(bids_input: Path) -> str:
    path = bids_input / "dataset_description.json"
    if not path.is_file() or path.is_symlink():
        raise LocalPreprocessError("dataset_description.json is required and cannot be a symlink")
    try:
        payload = path.read_bytes()
        if len(payload) > MAX_DATASET_DESCRIPTION_BYTES:
            raise LocalPreprocessError("dataset_description.json exceeds the validation limit")
        data = json.loads(payload.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LocalPreprocessError("dataset_description.json must be small valid UTF-8 JSON") from exc
    if not isinstance(data, dict):
        raise LocalPreprocessError("dataset_description.json must be an object")
    if not isinstance(data.get("Name"), str) or not isinstance(data.get("BIDSVersion"), str):
        raise LocalPreprocessError("dataset_description.json requires Name and BIDSVersion")
    return _sha256_bytes(payload)


def _stable_file_fingerprint(path: Path) -> tuple[int, str]:
    before = path.stat()
    digest = _sha256_file(path)
    after = path.stat()
    before_identity = (before.st_size, before.st_mtime_ns, getattr(before, "st_ino", 0))
    after_identity = (after.st_size, after.st_mtime_ns, getattr(after, "st_ino", 0))
    if before_identity != after_identity:
        raise LocalPreprocessError("an input file changed while it was fingerprinted")
    return after.st_size, digest


def _tree_inventory(
    root_path: Path,
    *,
    require_nifti: bool = False,
    max_files: int = MAX_INVENTORY_FILES,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    imaging_files = 0
    for root, directories, files in os.walk(root_path, followlinks=False):
        current = Path(root)
        for directory in directories:
            if (current / directory).is_symlink():
                raise LocalPreprocessError("symlinks are not accepted in fingerprinted inputs")
        for filename in files:
            path = current / filename
            if path.is_symlink():
                raise LocalPreprocessError("symlinks are not accepted in fingerprinted inputs")
            size, digest = _stable_file_fingerprint(path)
            rows.append(
                {
                    "relative_path": path.relative_to(root_path).as_posix(),
                    "size_bytes": size,
                    "content_sha256": digest,
                }
            )
            imaging_files += int(filename.endswith((".nii", ".nii.gz")))
            if len(rows) > max_files:
                raise LocalPreprocessError("file inventory exceeds the phase-1 limit")
    if not rows:
        raise LocalPreprocessError("a fingerprinted input directory is empty")
    if require_nifti and imaging_files == 0:
        raise LocalPreprocessError("the participant tree contains no NIfTI-named input")
    rows.sort(key=lambda item: item["relative_path"])
    return {"sha256": _sha256_bytes(_canonical_bytes(rows)), "file_count": len(rows)}


def _participant_inventory(bids_input: Path, participant_label: str) -> dict[str, Any]:
    participant = bids_input / f"sub-{participant_label}"
    if not participant.is_dir() or participant.is_symlink():
        raise LocalPreprocessError("the requested BIDS participant directory is unavailable")
    inventory = _tree_inventory(participant, require_nifti=True)
    return {
        "participant_inventory_sha256": inventory["sha256"],
        "participant_file_count": inventory["file_count"],
    }


def request_errors(data: Any) -> list[str]:
    errors = _schema_errors(data, "local_preprocess_request")
    if errors or not isinstance(data, dict):
        return errors
    runtime = data["runtime"]
    pipeline = data["pipeline"]
    if runtime["application"] != pipeline["name"]:
        errors.append("runtime.application must equal pipeline.name")
    if runtime["version"] != pipeline["version"]:
        errors.append("runtime.version must equal pipeline.version")
    resources = pipeline["resources"]
    if resources["omp_threads"] > resources["cpus"]:
        errors.append("pipeline.resources.omp_threads cannot exceed cpus")
    return errors


def _canonicalize_request(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    errors = request_errors(data)
    if errors:
        raise LocalPreprocessError(errors[0])
    request = copy.deepcopy(data)
    bids_input = _absolute_without_symlinks(request["bids_input"]["path"], must_exist=True)
    templateflow = _absolute_without_symlinks(
        request["templateflow_dir"]["path"], must_exist=True
    )
    if not bids_input.is_dir() or not templateflow.is_dir():
        raise LocalPreprocessError("BIDS and TemplateFlow inputs must be directories")
    output = _new_directory_path(request["output_dir"]["path"])
    work = _new_directory_path(request["work_dir"]["path"])
    paths = {
        "bids_input": bids_input,
        "templateflow": templateflow,
        "output": output,
        "work": work,
    }

    runtime = request["runtime"]
    if runtime["kind"] in ("apptainer", "singularity"):
        image = _absolute_without_symlinks(runtime["image_path"], must_exist=True)
        if not image.is_file():
            raise LocalPreprocessError("the approved container image is not a file")
        paths["container"] = image
        observed = _sha256_file(image)
        if observed.casefold() != runtime["image_sha256"].casefold():
            raise LocalPreprocessError("the container image SHA-256 does not match")
        runtime["image_path"] = str(image)

    _assert_disjoint(paths)
    request["bids_input"]["path"] = str(bids_input)
    request["templateflow_dir"]["path"] = str(templateflow)
    request["output_dir"]["path"] = str(output)
    request["work_dir"]["path"] = str(work)

    description_hash = _validate_dataset_description(bids_input)
    inventory = _participant_inventory(bids_input, request["pipeline"]["participant_label"])
    inventory["dataset_description_sha256"] = description_hash
    templateflow_inventory = _tree_inventory(templateflow)
    inventory["templateflow_inventory_sha256"] = templateflow_inventory["sha256"]
    inventory["templateflow_file_count"] = templateflow_inventory["file_count"]
    return request, inventory


def _plan_id(body: dict[str, Any]) -> str:
    return f"local-plan-sha256:{_sha256_bytes(_canonical_bytes(body))}"


def build_plan(request_data: dict[str, Any]) -> dict[str, Any]:
    request, inventory = _canonicalize_request(request_data)
    body = {
        "schema_version": "1.0.0",
        "mode": "local_single_subject",
        "request": request,
        "input_inventory": inventory,
        "constraints": {
            "shell": False,
            "network_access": False,
            "input_mount": "read_only",
            "templateflow_mount": "read_only",
            "overwrite": False,
            "telemetry": False,
        },
        "approval": {"state": "pending", "interactive_user_receipt_required": True},
        "blockers": [
            "container_version_check_pending",
            "validator_version_check_pending",
            "bids_validation_pending",
            "human_execution_approval_pending",
            "single_subject_pilot_pending",
        ],
    }
    plan = {"plan_id": _plan_id(body), **body}
    errors = plan_errors(plan, recheck_files=False)
    if errors:
        raise LocalPreprocessError(errors[0])
    return plan


def plan_errors(plan: Any, *, recheck_files: bool = False) -> list[str]:
    errors = _schema_errors(plan, "local_execution_plan")
    if errors or not isinstance(plan, dict):
        return errors
    request_validation = request_errors(plan["request"])
    if request_validation:
        return request_validation
    body = dict(plan)
    observed = body.pop("plan_id")
    if observed != _plan_id(body):
        return ["plan_id does not match the immutable local plan"]
    if recheck_files:
        try:
            canonical_request, inventory = _canonicalize_request(plan["request"])
        except LocalPreprocessError as exc:
            return [str(exc)]
        if canonical_request != plan["request"] or inventory != plan["input_inventory"]:
            return ["input, container, or canonical paths changed after planning"]
    return []


def _private_state_home(state_home: Path | None = None) -> Path:
    try:
        home = (state_home or manage_cluster_profile.default_profile_home()).resolve()
    except manage_cluster_profile.ProfileError as exc:
        raise LocalPreprocessError(str(exc)) from exc
    repository = REPO.resolve()
    if home == repository or repository in home.parents or home == Path(home.anchor):
        raise LocalPreprocessError("private state home must be outside the public repository")
    return home


def _plan_directory(plan_id: str, *, state_home: Path | None = None) -> Path:
    match = PLAN_ID_RE.fullmatch(plan_id)
    if not match:
        raise LocalPreprocessError("invalid local plan id")
    return _private_state_home(state_home) / "runs" / match.group(1)


def _write_private_json(path: Path, data: Any, *, refuse_overwrite: bool = True) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    if refuse_overwrite and path.exists():
        raise LocalPreprocessError("private state already exists and will not be overwritten")
    payload = json.dumps(data, indent=2, sort_keys=True) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}-", dir=path.parent)
    temporary = Path(temporary_name)
    linked = False
    try:
        os.chmod(temporary, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            descriptor = -1
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if refuse_overwrite:
            os.link(temporary, path)
            linked = True
            temporary.unlink()
        else:
            os.replace(temporary, path)
        os.chmod(path, 0o600)
    except Exception:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)
        if linked:
            path.unlink(missing_ok=True)
        raise


def save_plan(plan: dict[str, Any], *, state_home: Path | None = None) -> Path:
    directory = _plan_directory(plan["plan_id"], state_home=state_home)
    path = directory / "plan.json"
    _write_private_json(path, plan)
    return path


def _private_permissions(path: Path) -> bool:
    if os.name == "nt":
        return False
    return stat.S_IMODE(path.stat().st_mode) & 0o077 == 0


def load_plan(
    plan_id: str,
    *,
    state_home: Path | None = None,
    require_private: bool = True,
) -> dict[str, Any]:
    path = _plan_directory(plan_id, state_home=state_home) / "plan.json"
    if not path.is_file():
        raise LocalPreprocessError("local plan not found")
    if require_private and not _private_permissions(path):
        raise LocalPreprocessError(
            "private-state permissions are unverified; run local execution inside Linux/WSL"
        )
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LocalPreprocessError("stored local plan is invalid") from exc
    errors = plan_errors(plan)
    if errors:
        raise LocalPreprocessError("stored local plan failed validation")
    if plan["plan_id"] != plan_id:
        raise LocalPreprocessError("stored plan id does not match the request")
    return plan


def redacted_plan_summary(plan: dict[str, Any], *, approved: bool = False) -> dict[str, Any]:
    return {
        "schema_version": plan["schema_version"],
        "plan_id": plan["plan_id"],
        "mode": plan["mode"],
        "pipeline": {
            "name": plan["request"]["pipeline"]["name"],
            "version": plan["request"]["pipeline"]["version"],
            "participant_count": 1,
        },
        "runtime_kind": plan["request"]["runtime"]["kind"],
        "resources": plan["request"]["pipeline"]["resources"],
        "approved_by_user_receipt": approved,
        "blockers": [
            blocker
            for blocker in plan["blockers"]
            if not (approved and blocker == "human_execution_approval_pending")
        ],
        "raw_paths_disclosed": False,
        "participant_label_disclosed": False,
        "image_reference_disclosed": False,
        "argv_disclosed": False,
    }


def approve_plan(
    plan_id: str,
    *,
    state_home: Path | None = None,
    input_fn: Callable[[str], str] = input,
) -> dict[str, Any]:
    plan = load_plan(plan_id, state_home=state_home, require_private=True)
    summary = redacted_plan_summary(plan)
    print(json.dumps(summary, indent=2, sort_keys=True))
    confirmation = input_fn(f"Type APPROVE {plan_id} to permit this one local run: ").strip()
    if confirmation != f"APPROVE {plan_id}":
        raise LocalPreprocessError("local execution approval cancelled")
    receipt = {
        "schema_version": "1.0.0",
        "plan_id": plan_id,
        "approved_at": _utc_now(),
        "interactive_user_receipt": True,
    }
    path = _plan_directory(plan_id, state_home=state_home) / "approval.json"
    _write_private_json(path, receipt)
    return receipt


def _load_approval(plan_id: str, *, state_home: Path | None = None) -> dict[str, Any]:
    path = _plan_directory(plan_id, state_home=state_home) / "approval.json"
    if not path.is_file() or not _private_permissions(path):
        raise LocalPreprocessError("an interactive private approval receipt is required")
    try:
        receipt = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LocalPreprocessError("approval receipt is invalid") from exc
    if receipt != {
        "schema_version": "1.0.0",
        "plan_id": plan_id,
        "approved_at": receipt.get("approved_at"),
        "interactive_user_receipt": True,
    } or not isinstance(receipt.get("approved_at"), str):
        raise LocalPreprocessError("approval receipt is invalid")
    return receipt


def _docker_base(image: str) -> list[str]:
    argv = [
        "docker",
        "run",
        "--rm",
        "--pull",
        "never",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--tmpfs",
        "/run:rw,nosuid,nodev",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev",
    ]
    if hasattr(os, "getuid") and hasattr(os, "getgid"):
        argv.extend(["--user", f"{os.getuid()}:{os.getgid()}"])
    argv.append(image)
    return argv


def build_version_argv(plan: dict[str, Any]) -> list[str]:
    runtime = plan["request"]["runtime"]
    if runtime["kind"] == "docker":
        return [*_docker_base(runtime["image_reference"]), "--version"]
    return [runtime["kind"], "run", "--cleanenv", "--containall", runtime["image_path"], "--version"]


def build_validator_argv(plan: dict[str, Any], validation_output: Path) -> list[str]:
    return [
        "bids-validator",
        plan["request"]["bids_input"]["path"],
        "--json",
        "--ignoreNiftiHeaders",
        "--outfile",
        str(validation_output),
    ]


def build_validator_version_argv(_plan: dict[str, Any]) -> list[str]:
    return ["bids-validator", "--version"]


def _pipeline_arguments(plan: dict[str, Any]) -> list[str]:
    pipeline = plan["request"]["pipeline"]
    resources = pipeline["resources"]
    common = [
        "/data",
        "/out",
        "participant",
        "--participant-label",
        pipeline["participant_label"],
        "--nprocs",
        str(resources["cpus"]),
        "--omp-nthreads",
        str(resources["omp_threads"]),
        "-w",
        "/work",
        "--notrack",
    ]
    if pipeline["name"] == "mriqc":
        return [*common, "--mem", str(resources["memory_gb"]), "--no-sub"]
    return [
        *common,
        "--mem",
        str(resources["memory_gb"] * 1024),
        "--fs-no-reconall",
    ]


def build_pipeline_argv(plan: dict[str, Any]) -> list[str]:
    request = plan["request"]
    runtime = request["runtime"]
    binds = {
        "bids": request["bids_input"]["path"],
        "output": request["output_dir"]["path"],
        "work": request["work_dir"]["path"],
        "templateflow": request["templateflow_dir"]["path"],
    }
    arguments = _pipeline_arguments(plan)
    if runtime["kind"] == "docker":
        base = _docker_base(runtime["image_reference"])
        image = base.pop()
        mounts = [
            "--mount",
            f"type=bind,src={binds['bids']},dst=/data,readonly",
            "--mount",
            f"type=bind,src={binds['output']},dst=/out",
            "--mount",
            f"type=bind,src={binds['work']},dst=/work",
            "--mount",
            f"type=bind,src={binds['templateflow']},dst=/templateflow,readonly",
            "--env",
            "TEMPLATEFLOW_HOME=/templateflow",
        ]
        return [*base, *mounts, image, *arguments]
    bind_args = [
        "--bind",
        f"{binds['bids']}:/data:ro",
        "--bind",
        f"{binds['output']}:/out:rw",
        "--bind",
        f"{binds['work']}:/work:rw",
        "--bind",
        f"{binds['templateflow']}:/templateflow:ro",
        "--env",
        "TEMPLATEFLOW_HOME=/templateflow",
        "--pwd",
        "/work",
    ]
    return [
        runtime["kind"],
        "run",
        "--cleanenv",
        "--containall",
        *bind_args,
        runtime["image_path"],
        *arguments,
    ]


def _safe_subprocess_environment() -> dict[str, str]:
    allowed = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE")
    return {name: os.environ[name] for name in allowed if name in os.environ}


def _default_executor(
    argv: Sequence[str],
    stdout_path: Path,
    stderr_path: Path,
    *,
    cwd: Path,
    timeout_seconds: int,
) -> int:
    try:
        with stdout_path.open("wb") as stdout_handle, stderr_path.open("wb") as stderr_handle:
            completed = subprocess.run(
                list(argv),
                shell=False,
                cwd=cwd,
                env=_safe_subprocess_environment(),
                stdin=subprocess.DEVNULL,
                stdout=stdout_handle,
                stderr=stderr_handle,
                timeout=timeout_seconds,
                check=False,
            )
        return completed.returncode
    except subprocess.TimeoutExpired:
        stderr_path.write_text("command timed out\n", encoding="utf-8")
        return 124
    except OSError as exc:
        stderr_path.write_text(f"command could not start: {type(exc).__name__}\n", encoding="utf-8")
        return 127


def _run_stage(
    stage: str,
    argv: list[str],
    *,
    logs: Path,
    cwd: Path,
    timeout_seconds: int,
    executor: Callable[..., int],
) -> dict[str, Any]:
    stdout_path = logs / f"{stage}.stdout.log"
    stderr_path = logs / f"{stage}.stderr.log"
    exit_code = executor(
        argv,
        stdout_path,
        stderr_path,
        cwd=cwd,
        timeout_seconds=timeout_seconds,
    )
    for private_log in (stdout_path, stderr_path):
        if not private_log.is_file() or private_log.is_symlink():
            raise LocalPreprocessError("executor did not produce a regular private log")
        private_log.chmod(0o600)
    return {
        "stage": stage,
        "argv": list(argv),
        "argv_sha256": _sha256_bytes(_canonical_bytes(list(argv))),
        "exit_code": int(exit_code),
        "stdout_sha256": _sha256_file(stdout_path),
        "stderr_sha256": _sha256_file(stderr_path),
    }


def _logged_version_matches(*, logs: Path, stage: str, expected_version: str) -> bool:
    stdout_path = logs / f"{stage}.stdout.log"
    stderr_path = logs / f"{stage}.stderr.log"
    if stdout_path.stat().st_size + stderr_path.stat().st_size > MAX_VERSION_LOG_BYTES:
        return False
    text = stdout_path.read_text(encoding="utf-8", errors="replace")
    text += "\n" + stderr_path.read_text(encoding="utf-8", errors="replace")
    version = re.escape(expected_version)
    return re.search(rf"(?<![A-Za-z0-9]){version}(?![A-Za-z0-9])", text) is not None


def _validation_report_exists(path: Path) -> bool:
    """Require the validator's bounded JSON artifact, not only an exit code."""
    if not path.is_file() or path.is_symlink():
        return False
    try:
        path.chmod(0o600)
        if path.stat().st_size > MAX_VALIDATION_REPORT_BYTES:
            return False
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return isinstance(report, dict)


def _directory_inventory(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"sha256": _sha256_bytes(b"[]"), "file_count": 0}
    rows: list[dict[str, Any]] = []
    for root, directories, files in os.walk(path, followlinks=False):
        root_path = Path(root)
        directories[:] = [name for name in directories if not (root_path / name).is_symlink()]
        for filename in files:
            file_path = root_path / filename
            if file_path.is_symlink():
                target = os.readlink(file_path)
                rows.append(
                    {
                        "relative_path": file_path.relative_to(path).as_posix(),
                        "symlink_target_sha256": _sha256_bytes(os.fsencode(target)),
                    }
                )
            else:
                size, digest = _stable_file_fingerprint(file_path)
                rows.append(
                    {
                        "relative_path": file_path.relative_to(path).as_posix(),
                        "size_bytes": size,
                        "content_sha256": digest,
                    }
                )
            if len(rows) > MAX_OUTPUT_INVENTORY_FILES:
                raise LocalPreprocessError("output inventory exceeds the phase-1 limit")
    rows.sort(key=lambda item: item["relative_path"])
    return {"sha256": _sha256_bytes(_canonical_bytes(rows)), "file_count": len(rows)}


def run_approved_plan(
    plan_id: str,
    *,
    state_home: Path | None = None,
    executor: Callable[..., int] = _default_executor,
) -> dict[str, Any]:
    plan = load_plan(plan_id, state_home=state_home, require_private=True)
    _load_approval(plan_id, state_home=state_home)
    errors = plan_errors(plan, recheck_files=True)
    if errors:
        raise LocalPreprocessError(errors[0])

    plan_directory = _plan_directory(plan_id, state_home=state_home)
    record_path = plan_directory / "run-record.json"
    if record_path.exists():
        raise LocalPreprocessError("this approved plan has already produced a run record")
    logs = plan_directory / "logs"
    logs.mkdir(mode=0o700)
    output = Path(plan["request"]["output_dir"]["path"])
    work = Path(plan["request"]["work_dir"]["path"])
    output.mkdir(mode=0o700)
    work.mkdir(mode=0o700)

    started_at = _utc_now()
    timeout_seconds = plan["request"]["pipeline"]["resources"]["timeout_minutes"] * 60
    commands: list[dict[str, Any]] = []

    version_command = _run_stage(
        "container_version",
        build_version_argv(plan),
        logs=logs,
        cwd=plan_directory,
        timeout_seconds=min(timeout_seconds, 300),
        executor=executor,
    )
    commands.append(version_command)
    proceed = version_command["exit_code"] == 0 and _logged_version_matches(
        logs=logs,
        stage="container_version",
        expected_version=plan["request"]["pipeline"]["version"],
    )

    if proceed:
        validator_version_command = _run_stage(
            "validator_version",
            build_validator_version_argv(plan),
            logs=logs,
            cwd=plan_directory,
            timeout_seconds=min(timeout_seconds, 60),
            executor=executor,
        )
        commands.append(validator_version_command)
        proceed = validator_version_command["exit_code"] == 0 and _logged_version_matches(
            logs=logs,
            stage="validator_version",
            expected_version=plan["request"]["bids_validator"]["version"],
        )

    if proceed:
        validation_output = plan_directory / "bids-validation.json"
        validator_command = _run_stage(
            "bids_validation",
            build_validator_argv(plan, validation_output),
            logs=logs,
            cwd=plan_directory,
            timeout_seconds=min(timeout_seconds, 900),
            executor=executor,
        )
        commands.append(validator_command)
        proceed = validator_command["exit_code"] == 0 and _validation_report_exists(
            validation_output
        )

    if proceed:
        pipeline_command = _run_stage(
            "pipeline",
            build_pipeline_argv(plan),
            logs=logs,
            cwd=plan_directory,
            timeout_seconds=timeout_seconds,
            executor=executor,
        )
        commands.append(pipeline_command)
        proceed = pipeline_command["exit_code"] == 0

    record = {
        "schema_version": "1.0.0",
        "run_id": f"local-run-{PLAN_ID_RE.fullmatch(plan_id).group(1)[:16]}",  # type: ignore[union-attr]
        "plan_id": plan_id,
        "status": "succeeded" if proceed else "failed",
        "started_at": started_at,
        "finished_at": _utc_now(),
        "commands": commands,
        "output_inventory": _directory_inventory(output),
    }
    record_errors = _schema_errors(record, "local_run_record")
    if record_errors:
        raise LocalPreprocessError(record_errors[0])
    _write_private_json(record_path, record)
    return record


def redacted_run_summary(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": record["schema_version"],
        "run_id": record["run_id"],
        "plan_id": record["plan_id"],
        "status": record["status"],
        "stages": [
            {"stage": command["stage"], "exit_code": command["exit_code"]}
            for command in record["commands"]
        ],
        "output_file_count": record["output_inventory"]["file_count"],
        "raw_paths_disclosed": False,
        "participant_label_disclosed": False,
        "argv_disclosed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    plan_parser = subparsers.add_parser("plan", help="create an immutable private local plan")
    plan_parser.add_argument("request_file")
    approve_parser = subparsers.add_parser(
        "approve", help="interactively approve one immutable local plan"
    )
    approve_parser.add_argument("plan_id")
    run_parser = subparsers.add_parser("run", help="run a plan with an existing approval receipt")
    run_parser.add_argument("plan_id")
    status_parser = subparsers.add_parser("status", help="show a redacted local plan/run status")
    status_parser.add_argument("plan_id")
    args = parser.parse_args()

    try:
        if args.command == "plan":
            request_path = Path(args.request_file).resolve()
            if request_path == REPO.resolve() or REPO.resolve() in request_path.parents:
                if not request_path.name.endswith(".example.json"):
                    raise LocalPreprocessError("real local requests must stay outside the repository")
            request_data = json.loads(request_path.read_text(encoding="utf-8"))
            plan = build_plan(request_data)
            save_plan(plan)
            print(json.dumps(redacted_plan_summary(plan), indent=2, sort_keys=True))
        elif args.command == "approve":
            approve_plan(args.plan_id)
            plan = load_plan(args.plan_id)
            print(json.dumps(redacted_plan_summary(plan, approved=True), indent=2, sort_keys=True))
        elif args.command == "run":
            record = run_approved_plan(args.plan_id)
            print(json.dumps(redacted_run_summary(record), indent=2, sort_keys=True))
        else:
            plan = load_plan(args.plan_id, require_private=False)
            record_path = _plan_directory(args.plan_id) / "run-record.json"
            if record_path.is_file():
                record = json.loads(record_path.read_text(encoding="utf-8"))
                print(json.dumps(redacted_run_summary(record), indent=2, sort_keys=True))
            else:
                approval_path = _plan_directory(args.plan_id) / "approval.json"
                print(
                    json.dumps(
                        redacted_plan_summary(plan, approved=approval_path.is_file()),
                        indent=2,
                        sort_keys=True,
                    )
                )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, LocalPreprocessError) as exc:
        print(f"local preprocess: FAIL ({exc})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
