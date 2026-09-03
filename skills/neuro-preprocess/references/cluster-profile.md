# Private cluster profiles

Read this reference only after a user invokes `neuro-preprocess`, chooses the
cluster mode, and has no suitable profile. Profile creation is not an install or
general first-use step.

## What the user configures

Each user supplies their own SSH host alias, approved input/output roots, Slurm
account/partition/QoS and ceilings, container runtime, and approved application
images. These values are not universal hard rules. The fixed hard rules in
`shared/core/preprocess-invariants.md` constrain how they may be used.

The profile must contain aliases rather than credentials. Never request or
store a password, token, private key, PHI, Patient ID, or raw DICOM metadata.

## Initialize on demand

Ask the user to run this in a terminal they control, outside the model-facing
conversation and only after reviewing the source:

```bash
python scripts/manage_cluster_profile.py init accre
```

The initializer validates the profile, refuses to overwrite an existing one,
uses a private user configuration directory, and emits only a redacted status.
`NEURO_PREPROCESS_HOME` may be configured by the user outside the agent when a
different private config location is required.

On POSIX systems, the profile directory is restricted to mode `0700` and the
profile to `0600`; a broader mode fails closed when the profile is loaded. The
phase-0 Windows implementation stores the profile under the current user's
Local AppData and does not claim to verify Windows ACLs independently. Until a
dedicated broker verifies those ACLs, generated plans retain
`profile_permissions_unverified` and cannot advance to execution.

There is deliberately no `show`, `export`, or arbitrary `--profile-path`
command. The skill may call only:

```bash
python scripts/manage_cluster_profile.py status accre
```

## ACCRE connection prerequisite

If the user's reviewed `~/.ssh/config` defines `Host accre` with the intended
tunnel or connection-reuse behavior, the user may manually establish it:

```bash
ssh -fN accre
```

This is a user-specific prerequisite, not a universal ACCRE command. The skill
must not run it, inspect the SSH configuration, or infer what the alias does.
The profile stores only the alias, never a free-form SSH command.

## Current stopping point

Phase 0 can validate a profile and build an opaque dry-run execution plan. It
cannot verify remote real paths, resolve symlinks, validate BIDS, verify a
container digest on the cluster, run a pilot, or submit/monitor/cancel Slurm
jobs. Those remain explicit blockers rather than assumed successes.
