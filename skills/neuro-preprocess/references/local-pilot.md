# Local single-subject pilot

Use this workflow only for a de-identified BIDS dataset and one participant.
Phase 1 supports MRIQC or fMRIPrep through Docker, Apptainer, or Singularity.
Apptainer/Singularity on Windows means running the workflow inside WSL; the
executor does not translate Windows paths or invoke `wsl.exe` itself.

## Prerequisites

- Linux or WSL for approval and execution. Native Windows may create and inspect
  a redacted plan, but execution fails closed because owner-only ACLs are not
  independently verified there.
- `bids-validator` installed on `PATH`, with its exact version declared.
- Docker with a digest-pinned image reference, or a local Apptainer/Singularity
  image with its SHA-256 declared.
- A local TemplateFlow directory. It is mounted read-only and network access is
  disabled, so required templates must already be present.
- New, non-existing output and work paths whose parents already exist.

Do not paste paths, participant labels, the request, plan, logs, or imaging data
into chat. Copy `shared/contracts/local_preprocess_request.example.json` to a
private location outside the repository and edit it in a terminal/editor the
user controls. The `deidentified_bids_confirmed` field is a user attestation,
not an automated PHI guarantee.

## Plan, approve, and run

The user runs these commands in their Linux/WSL terminal:

```bash
python scripts/local_preprocess.py plan /private/path/local-request.json
python scripts/local_preprocess.py approve local-plan-sha256:<fingerprint>
python scripts/local_preprocess.py run local-plan-sha256:<fingerprint>
python scripts/local_preprocess.py status local-plan-sha256:<fingerprint>
```

`plan` performs a bounded structural preflight. The deterministic local tool
hashes participant and TemplateFlow file contents for change detection, but no
imaging bytes or raw inventory enter model context. Its output is a redacted
summary.

`approve` requires the user to type the complete plan-specific receipt. A model,
automation, environment variable, or `--yes` flag must not supply that receipt.
Approval is invalid if the request, participant inventory, container, or
canonical paths change.

`run` executes fixed argument arrays with `shell=False`. It verifies the
container and validator versions, requires a JSON BIDS-validator artifact, then
runs one pipeline. Docker uses no network, no new privileges, dropped
capabilities, a read-only container filesystem, read-only BIDS/TemplateFlow
mounts, and new writable output/work mounts. Apptainer/Singularity uses
`--cleanenv`, `--containall`, and the same explicit mount policy. Telemetry and
FreeSurfer surface reconstruction are disabled.

Exact argv, logs, plan, approval, inventory hashes, and run record stay in the
private Neuro-Preprocess state home. Public/status output omits paths,
participant labels, image references, exact argv, and log contents.

## Stop conditions

Stop without running if any schema check, canonical-path check, digest/version
check, BIDS validation, input recheck, approval, resource ceiling, or permission
check fails. Never work around a failure with an arbitrary shell command. Do not
reuse an existing output, rerun a completed plan, enable network access, or add
unreviewed pipeline arguments.

Successful process exit is not scientific QC acceptance. A human must review
MRIQC/fMRIPrep reports before scaling beyond the single-subject pilot.
