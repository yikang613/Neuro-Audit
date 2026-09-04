#!/usr/bin/env python3
"""Content firewall: fail if private runtime content is committed.

The public-framework / private-content boundary (see NOTICE) says the repo may
contain only:
  - the framework code/docs;
  - synthetic example profiles named ``*.example.yaml``.

No real journal, project, or cluster profile ships in-tree. Anything that looks
like a real runtime profile, any exemplar PDF, or any committed private overlay
is a leak. This runs in CI and locally.

Exit 0 = clean. Exit 1 = a boundary violation was found.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# YAML profiles allowed in-tree: synthetic examples only (``*.example.yaml``).
# No real journal or project profile ships — those live only in a user's
# private ``.neuro-audit/`` overlay.

# Markers that identify a file as a *real* (declared) venue/project profile
# rather than a synthetic example or a schema.
PROFILE_MARKERS = ("declared_by:", "venue_name:")
CLUSTER_PROFILE_MARKERS = ('"llm_visibility": "opaque"', '"establish_manually": true')
LOCAL_REQUEST_MARKERS = ('"deidentified_bids_confirmed": true', '"must_not_exist": true')


def _contains_pair(data: object, key: str, value: object) -> bool:
    if isinstance(data, dict):
        return data.get(key) == value or any(
            _contains_pair(item, key, value) for item in data.values()
        )
    if isinstance(data, list):
        return any(_contains_pair(item, key, value) for item in data)
    return False


def _tracked_or_working_files() -> list[Path]:
    """All files under the repo, excluding .git and Python caches."""
    out: list[Path] = []
    for p in REPO.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(REPO).as_posix()
        if rel.startswith(".git/") or "__pycache__/" in rel:
            continue
        out.append(p)
    return out


def main() -> int:
    violations: list[str] = []

    for path in _tracked_or_working_files():
        rel = path.relative_to(REPO).as_posix()

        # 1) No exemplar PDFs, ever.
        if path.suffix.lower() == ".pdf":
            violations.append(f"{rel}: PDF committed (exemplars must stay private)")
            continue

        # 2) No committed runtime overlay or exemplars directory.
        if (
            rel.startswith(".neuro-audit/")
            or rel.startswith(".neuro-preprocess/")
            or "/exemplars/" in rel
        ):
            violations.append(f"{rel}: private runtime overlay committed")
            continue

        # 3) YAML profiles: allow *.example.yaml only; deny anything that looks
        #    like a real (declared) venue/project profile.
        if path.suffix.lower() in (".yaml", ".yml"):
            if path.name.endswith(".example.yaml"):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = ""
            if any(m in text for m in PROFILE_MARKERS):
                violations.append(
                    f"{rel}: real journal/project profile committed (keep it in a "
                    f"private .neuro-audit/ overlay)"
                )

        # 4) Real cluster profiles are JSON and live outside the repository.
        if path.suffix.lower() == ".json" and not (
            path.name.endswith(".example.json") or path.name.endswith(".schema.json")
        ):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = ""
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                data = None
            if all(marker in text for marker in CLUSTER_PROFILE_MARKERS):
                violations.append(
                    f"{rel}: private cluster profile committed (keep it in the "
                    f"user's Neuro-Preprocess config home)"
                )
            is_local_request = (
                all(marker in text for marker in LOCAL_REQUEST_MARKERS)
                or (
                    _contains_pair(data, "deidentified_bids_confirmed", True)
                    and _contains_pair(data, "must_not_exist", True)
                )
            )
            is_local_run_record = (
                isinstance(data, dict)
                and isinstance(data.get("run_id"), str)
                and data["run_id"].startswith("local-run-")
                and "commands" in data
                and "output_inventory" in data
            )
            if is_local_request or is_local_run_record:
                violations.append(
                    f"{rel}: private local preprocessing request/plan committed "
                    f"(keep it in the user's Neuro-Preprocess state home)"
                )

    if violations:
        print("content firewall: FAIL")
        for v in violations:
            print(f"  - {v}")
        return 1

    print("content firewall: OK (no private runtime content committed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
