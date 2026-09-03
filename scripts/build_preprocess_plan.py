#!/usr/bin/env python3
"""Build an opaque, non-executable cluster preprocessing dry-run plan.

This phase-0 compiler resolves a private cluster profile internally and emits
aliases and policy decisions only. It never emits remote paths, SSH details,
Slurm account names, container paths, or a shell command, and it cannot submit
a job.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from typing import Any

try:
    from scripts import manage_cluster_profile
except ModuleNotFoundError:  # Direct execution: scripts/ is sys.path[0].
    import manage_cluster_profile  # type: ignore


class PlanError(ValueError):
    """A requested plan violates a private profile or phase-0 boundary."""


def _by_alias(entries: list[dict[str, Any]], alias: str, kind: str) -> dict[str, Any]:
    matches = [entry for entry in entries if entry["alias"] == alias]
    if len(matches) != 1:
        raise PlanError(f"unknown {kind} alias: {alias}")
    return matches[0]


def _validate_resources(requested: dict[str, int], ceilings: dict[str, int]) -> None:
    mapping = {
        "array_size": "max_array_size",
        "cpus_per_task": "max_cpus_per_task",
        "memory_gb": "max_memory_gb",
        "walltime_minutes": "max_walltime_minutes",
    }
    for requested_name, ceiling_name in mapping.items():
        value = requested[requested_name]
        if value < 1:
            raise PlanError(f"{requested_name} must be positive")
        if value > ceilings[ceiling_name]:
            raise PlanError(f"{requested_name} exceeds the private profile ceiling")


def _plan_id(plan_without_id: dict[str, Any]) -> str:
    digest = hashlib.sha256(
        manage_cluster_profile.canonical_json_bytes(plan_without_id)
    ).hexdigest()
    return f"plan-sha256:{digest}"


def build_cluster_plan(
    profile: dict[str, Any],
    *,
    permissions_are_private: bool,
    input_alias: str,
    output_alias: str,
    container_alias: str,
    pipeline: str,
    version: str,
    participant_labels: list[str],
    cpus_per_task: int,
    memory_gb: int,
    walltime_minutes: int,
) -> dict[str, Any]:
    profile_errors = manage_cluster_profile.validate_profile_data(profile)
    if profile_errors:
        raise PlanError(profile_errors[0])
    if not participant_labels:
        raise PlanError("at least one de-identified BIDS participant label is required")
    if len(set(participant_labels)) != len(participant_labels):
        raise PlanError("participant labels must be unique")
    if any(not re.fullmatch(r"[A-Za-z0-9]+", label) for label in participant_labels):
        raise PlanError("participant labels must be de-identified BIDS labels")

    _by_alias(profile["paths"]["input_roots"], input_alias, "input")
    _by_alias(profile["paths"]["output_roots"], output_alias, "output")
    container = _by_alias(profile["runtime"]["images"], container_alias, "container")
    if container["application"] != pipeline or container["version"] != version:
        raise PlanError("pipeline name/version does not match the approved container alias")

    resources = {
        "array_size": len(participant_labels),
        "cpus_per_task": cpus_per_task,
        "memory_gb": memory_gb,
        "walltime_minutes": walltime_minutes,
    }
    _validate_resources(resources, profile["slurm"]["limits"])

    blockers = [
        "container_digest_unverified",
        "remote_paths_unverified",
        "bids_validation_pending",
        "single_subject_pilot_pending",
        "human_submission_approval_pending",
    ]
    if not permissions_are_private:
        blockers.insert(0, "profile_permissions_unverified")

    body = {
        "schema_version": "1.0.0",
        "mode": "cluster",
        "profile_ref": {
            "profile_id": profile["profile_id"],
            "profile_fingerprint": manage_cluster_profile.profile_fingerprint(profile),
        },
        "input_ref": {
            "alias": input_alias,
            "mount_mode": "read_only",
            "bids_validation_required": True,
        },
        "output_ref": {"alias": output_alias, "overwrite": False},
        "pipeline": {
            "name": pipeline,
            "version": version,
            "container_alias": container_alias,
            "participant_labels": participant_labels,
        },
        "resources": resources,
        "approval": {"state": "dry_run", "required_before_submit": True},
        "blockers": blockers,
    }
    return {"plan_id": _plan_id(body), **body}


def plan_errors(plan: Any) -> list[str]:
    if not isinstance(plan, dict):
        return ["execution plan must be an object"]
    if "plan_id" not in plan:
        return ["plan_id is required"]
    body = dict(plan)
    observed = body.pop("plan_id")
    expected = _plan_id(body)
    if observed != expected:
        return ["plan_id does not match the canonical dry-run plan"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile-id", required=True)
    parser.add_argument("--input-alias", required=True)
    parser.add_argument("--output-alias", required=True)
    parser.add_argument("--container-alias", required=True)
    parser.add_argument("--pipeline", choices=("fmriprep", "mriqc", "qsiprep"), required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--participant-label", action="append", required=True)
    parser.add_argument("--cpus-per-task", type=int, required=True)
    parser.add_argument("--memory-gb", type=int, required=True)
    parser.add_argument("--walltime-minutes", type=int, required=True)
    args = parser.parse_args()

    try:
        profile, private = manage_cluster_profile.read_private_profile(args.profile_id)
        plan = build_cluster_plan(
            profile,
            permissions_are_private=private,
            input_alias=args.input_alias,
            output_alias=args.output_alias,
            container_alias=args.container_alias,
            pipeline=args.pipeline,
            version=args.version,
            participant_labels=args.participant_label,
            cpus_per_task=args.cpus_per_task,
            memory_gb=args.memory_gb,
            walltime_minutes=args.walltime_minutes,
        )
        print(json.dumps(plan, indent=2, sort_keys=True))
    except (OSError, manage_cluster_profile.ProfileError, PlanError) as exc:
        print(f"execution plan: FAIL ({exc})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
