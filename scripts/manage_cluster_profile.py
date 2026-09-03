#!/usr/bin/env python3
"""Create and inspect opaque Neuro-Preprocess cluster profiles.

The public CLI intentionally has no command that prints a profile. ``status``
returns aliases, limits, and a fingerprint only. Profile initialization is an
explicit, interactive action performed after a user invokes neuro-preprocess
and chooses cluster execution; importing this module has no side effects.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Callable

REPO = Path(__file__).resolve().parent.parent
SCHEMA = REPO / "shared" / "contracts" / "cluster_profile.schema.json"
PROFILE_ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,31}$")


class ProfileError(ValueError):
    """A cluster profile failed closed."""


def default_profile_home() -> Path:
    configured = os.environ.get("NEURO_PREPROCESS_HOME")
    if configured:
        return Path(configured).expanduser()
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            raise ProfileError(
                "LOCALAPPDATA is unavailable; set NEURO_PREPROCESS_HOME outside the agent"
            )
        return Path(base) / "neuro-preprocess"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "neuro-preprocess"


def profile_path(profile_id: str, *, profile_home: Path | None = None) -> Path:
    if not PROFILE_ID_RE.fullmatch(profile_id):
        raise ProfileError("invalid profile id")
    home = (profile_home or default_profile_home()).resolve()
    repository = REPO.resolve()
    if home == repository or repository in home.parents:
        raise ProfileError("profile home must be outside the public repository")
    if home == Path(home.anchor):
        raise ProfileError("profile home cannot be a filesystem root")
    return home / "profiles" / f"{profile_id}.json"


def canonical_json_bytes(data: Any) -> bytes:
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def profile_fingerprint(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(data)).hexdigest()


def _path_parts(value: str) -> tuple[str, tuple[str, ...]]:
    if re.match(r"^[A-Za-z]:[\\/]", value) or value.startswith("\\\\"):
        path = PureWindowsPath(value)
        if not path.is_absolute():
            raise ProfileError("path is not absolute")
        parts = tuple(part.casefold() for part in path.parts)
        style = "windows"
    else:
        path = PurePosixPath(value)
        if not path.is_absolute():
            raise ProfileError("path is not absolute")
        parts = path.parts
        style = "posix"
    if any(part == ".." for part in parts):
        raise ProfileError("path traversal is not allowed")
    if len(parts) <= 1:
        raise ProfileError("filesystem roots are not allowed")
    return style, parts


def _paths_overlap(left: str, right: str) -> bool:
    left_style, left_parts = _path_parts(left)
    right_style, right_parts = _path_parts(right)
    if left_style != right_style:
        return False
    shorter = min(len(left_parts), len(right_parts))
    return left_parts[:shorter] == right_parts[:shorter]


def schema_errors(data: Any) -> list[str]:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise ProfileError("jsonschema is required; install requirements.txt") from exc

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema).iter_errors(data),
        key=lambda error: list(error.absolute_path),
    )
    rendered: list[str] = []
    for error in errors:
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        rendered.append(f"{location}: {error.message}")
    return rendered


def semantic_errors(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    path_aliases: set[str] = set()
    inputs = data.get("paths", {}).get("input_roots", [])
    outputs = data.get("paths", {}).get("output_roots", [])

    for group_name, entries in (("input_roots", inputs), ("output_roots", outputs)):
        for entry in entries:
            alias = entry.get("alias")
            if alias in path_aliases:
                errors.append(f"duplicate path alias: {alias}")
            path_aliases.add(alias)
            try:
                _path_parts(entry.get("path", ""))
            except ProfileError as exc:
                errors.append(f"{group_name}.{alias}: {exc}")

    image_aliases: set[str] = set()
    for image in data.get("runtime", {}).get("images", []):
        alias = image.get("alias")
        if alias in image_aliases:
            errors.append(f"duplicate container alias: {alias}")
        image_aliases.add(alias)
        try:
            _path_parts(image.get("path", ""))
        except ProfileError as exc:
            errors.append(f"runtime.images.{alias}: {exc}")

    for input_entry in inputs:
        for output_entry in outputs:
            try:
                if _paths_overlap(input_entry["path"], output_entry["path"]):
                    errors.append(
                        "input and output roots must not contain one another: "
                        f"{input_entry['alias']} / {output_entry['alias']}"
                    )
            except (KeyError, ProfileError):
                continue
    return errors


def validate_profile_data(data: Any) -> list[str]:
    errors = schema_errors(data)
    if errors or not isinstance(data, dict):
        return errors
    return semantic_errors(data)


def permissions_verified(path: Path) -> bool:
    """Verify POSIX group/world denial; Windows ACL verification is deferred."""
    if os.name == "nt":
        return False
    return stat.S_IMODE(path.stat().st_mode) & 0o077 == 0


def write_private_profile(
    data: dict[str, Any],
    *,
    profile_home: Path | None = None,
) -> Path:
    errors = validate_profile_data(data)
    if errors:
        raise ProfileError(errors[0])

    destination = profile_path(data["profile_id"], profile_home=profile_home)
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        destination.parent.chmod(0o700)
    except OSError as exc:
        raise ProfileError("could not restrict the private profile directory") from exc
    if destination.exists():
        raise ProfileError("profile already exists; this tool will not overwrite it")

    payload = json.dumps(data, indent=2, sort_keys=True) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{data['profile_id']}-", suffix=".tmp", dir=destination.parent
    )
    temporary = Path(temporary_name)
    linked = False
    try:
        os.chmod(temporary, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            descriptor = -1
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, destination)
        linked = True
        temporary.unlink()
        os.chmod(destination, 0o600)
    except Exception:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)
        if linked:
            destination.unlink(missing_ok=True)
        raise
    return destination


def read_private_profile(
    profile_id: str,
    *,
    profile_home: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    path = profile_path(profile_id, profile_home=profile_home)
    if not path.is_file():
        raise ProfileError(f"profile not found: {profile_id}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProfileError("profile cannot be read as valid JSON") from exc
    errors = validate_profile_data(data)
    if errors:
        raise ProfileError("stored profile failed validation; recreate it in a user terminal")
    private = permissions_verified(path)
    if os.name != "nt" and not private:
        raise ProfileError("profile permissions are broader than the owning user")
    return data, private


def redacted_summary(data: dict[str, Any], *, private: bool) -> dict[str, Any]:
    """Return no host, paths, account, QoS, or container locations."""
    return {
        "schema_version": data["schema_version"],
        "profile_id": data["profile_id"],
        "profile_fingerprint": profile_fingerprint(data),
        "permissions_verified": private,
        "connection_configured": True,
        "input_aliases": [item["alias"] for item in data["paths"]["input_roots"]],
        "output_aliases": [item["alias"] for item in data["paths"]["output_roots"]],
        "container_aliases": [item["alias"] for item in data["runtime"]["images"]],
        "runtime_kind": data["runtime"]["kind"],
        "resource_ceilings": data["slurm"]["limits"],
        "raw_profile_disclosed": False,
    }


def _ask_nonempty(prompt: str, input_fn: Callable[[str], str]) -> str:
    while True:
        value = input_fn(prompt).strip()
        if value:
            return value
        print("A value is required.", file=sys.stderr)


def _ask_int(prompt: str, input_fn: Callable[[str], str]) -> int:
    while True:
        value = _ask_nonempty(prompt, input_fn)
        try:
            return int(value)
        except ValueError:
            print("Enter an integer.", file=sys.stderr)


def interactive_profile(profile_id: str, input_fn: Callable[[str], str] = input) -> dict[str, Any]:
    print("Do not enter a password, token, private key, Patient ID, or PHI.")
    print("Use only de-identified BIDS roots and project-owned derivative roots.")
    host_alias = _ask_nonempty("SSH Host alias: ", input_fn)
    input_alias = _ask_nonempty("Approved input alias: ", input_fn)
    input_path = _ask_nonempty("Approved absolute BIDS input root: ", input_fn)
    output_alias = _ask_nonempty("Approved output alias: ", input_fn)
    output_path = _ask_nonempty("Approved absolute derivatives root: ", input_fn)
    account = _ask_nonempty("Slurm account (from slurm_resources): ", input_fn)
    partition = _ask_nonempty("Slurm partition: ", input_fn)
    qos_value = input_fn("Slurm QoS (blank if none): ").strip() or None
    runtime = _ask_nonempty("Container runtime [apptainer/singularity]: ", input_fn)
    container_alias = _ask_nonempty("Container alias: ", input_fn)
    application = _ask_nonempty("Container application [fmriprep/mriqc/qsiprep]: ", input_fn)
    version = _ask_nonempty("Container application version: ", input_fn)
    container_path = _ask_nonempty("Approved absolute container path: ", input_fn)
    digest_value = input_fn("Container SHA-256 (blank keeps execution blocked): ").strip() or None
    profile = {
        "schema_version": "1.0.0",
        "profile_id": profile_id,
        "connection": {
            "transport": "ssh",
            "host_alias": host_alias,
            "establish_manually": True,
        },
        "paths": {
            "input_roots": [{"alias": input_alias, "path": input_path}],
            "output_roots": [{"alias": output_alias, "path": output_path}],
        },
        "slurm": {
            "account": account,
            "partition": partition,
            "qos": qos_value,
            "limits": {
                "max_array_size": _ask_int("Maximum job-array size: ", input_fn),
                "max_cpus_per_task": _ask_int("Maximum CPUs per task: ", input_fn),
                "max_memory_gb": _ask_int("Maximum memory (GiB): ", input_fn),
                "max_walltime_minutes": _ask_int("Maximum walltime (minutes): ", input_fn),
            },
        },
        "runtime": {
            "kind": runtime,
            "images": [
                {
                    "alias": container_alias,
                    "application": application,
                    "version": version,
                    "path": container_path,
                    "sha256": digest_value,
                }
            ],
        },
        "privacy": {
            "llm_visibility": "opaque",
            "reveal_paths_to_llm": False,
            "contains_credentials": False,
            "user_reviewed": True,
        },
    }
    errors = validate_profile_data(profile)
    if errors:
        raise ProfileError(errors[0])
    confirmation = input_fn(f"Type CREATE {profile_id} to store this private profile: ").strip()
    if confirmation != f"CREATE {profile_id}":
        raise ProfileError("profile creation cancelled")
    return profile


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser("init", help="interactively create a private profile")
    init_parser.add_argument("profile_id")
    status_parser = subparsers.add_parser("status", help="return only a redacted profile summary")
    status_parser.add_argument("profile_id")
    args = parser.parse_args()

    try:
        if args.command == "init":
            data = interactive_profile(args.profile_id)
            path = write_private_profile(data)
            private = permissions_verified(path)
            print(json.dumps(redacted_summary(data, private=private), indent=2, sort_keys=True))
            if os.name == "nt":
                print(
                    "Windows ACL privacy must be confirmed by the user before remote execution.",
                    file=sys.stderr,
                )
        else:
            data, private = read_private_profile(args.profile_id)
            print(json.dumps(redacted_summary(data, private=private), indent=2, sort_keys=True))
    except (OSError, ProfileError) as exc:
        print(f"cluster profile: FAIL ({exc})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
