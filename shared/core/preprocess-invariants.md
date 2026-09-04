# Neuro-Preprocess invariants

These constraints apply to every Neuro-Preprocess planning or execution mode.
They are policy, not values that a user or model may relax in a profile.

## Separate control and data planes

The model may select aliases and propose a structured plan. Only deterministic,
schema-validating tools may resolve aliases into paths or execution settings.
Never give the model a raw cluster profile, arbitrary SSH access, a general
remote shell, or imaging bytes. Tool output must be the minimum redacted
metadata required for the next decision.

## Profiles are private and on demand

Do not create or request a cluster profile during installation, ordinary
Neuro-Audit use, manuscript work, or local-only preprocessing. Initialize one
only after the user invokes `neuro-preprocess`, chooses cluster execution, and
confirms that no suitable profile exists.

Never inspect a profile with a generic file-reading or shell command. Use only
the profile broker's redacted `status` and plan-building interfaces. Profiles
contain no password, token, private key, PHI, Patient ID, or raw DICOM metadata.

## Raw inputs remain read-only

Approved input roots and output roots must be disjoint. Raw/BIDS inputs are
mounted read-only; processing writes only to an approved derivatives/run root
and never overwrites an existing output. Resolve and re-check real paths at the
execution boundary, reject symlink/path traversal, and default-deny anything
outside the profile allowlist.

## No arbitrary execution

Commands come from reviewed templates with argument arrays, never model-written
shell text. Containers, applications, and versions must match approved aliases.
Do not run `sudo`, recursive deletion, ownership/permission changes, broad
filesystem discovery, arbitrary copy/sync, or a user-supplied command string.

The user establishes SSH connectivity manually. The model and skill never run
`ssh -fN`, change SSH configuration, read credentials, or initiate a tunnel.

## Cluster runs are gated

A plan begins as `dry_run` and cannot submit a job. Before a future executor may
submit, it must verify the private profile permissions, remote canonical paths,
container digest, BIDS validation, resource ceilings, and a single-subject
pilot. Submission requires a separate, plan-specific human approval. Monitor
and cancel operations may address only job IDs recorded for that approved plan.

## Provenance is mandatory

Record the immutable plan fingerprint, profile fingerprint, application and
container versions, exact argument vector, input dataset fingerprint, output
location alias, scheduler job IDs, status, logs, and QC artifacts. Logs and
model-visible summaries must redact configured paths and cluster identifiers.

## Local pilots are separately gated

Local planning is not execution permission. Approval must be an exact,
plan-specific receipt typed by the user in a Linux/WSL terminal; the model may
not supply, infer, or replay it. Native Windows execution remains blocked until
private ACLs can be independently verified.

Local containers and the BIDS validator must match declared versions. Docker
images require a digest-pinned reference; Apptainer/Singularity images require
a matching file SHA-256. Disable network access and telemetry, mount BIDS and
TemplateFlow read-only, write only to new disjoint output/work directories, and
run a single participant with a fixed argument vector. Human QC review is
required before any scale-up.
