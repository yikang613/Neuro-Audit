---
name: neuro-preprocess
description: >-
  Plan safe, auditable MRI preprocessing for a local pilot or an approved
  Slurm cluster profile. Use when the user explicitly asks to preprocess MRI,
  run fMRIPrep/MRIQC/QSIPrep, or prepare a cluster preprocessing run. The
  current implementation creates opaque cluster profiles and dry-run plans;
  it does not submit jobs or read imaging data.
---

# Neuro Preprocess

Create a constrained preprocessing plan without exposing cluster configuration
or granting the model direct data-plane access. Read `manifest.yaml` and every
`always_load` item before proceeding.

## 1. Activate only for preprocessing

Determine whether the user wants a local/WSL pilot or cluster execution. Do not
create a cluster profile merely because the plugin was installed or because the
user invoked `neuro-audit`, `neuro-review`, or `neuro-write`.

Local execution is not implemented in phase 0; provide a checklist and mark it
`not_executed`. Do not fall back to arbitrary shell commands.

## 2. Initialize a cluster profile only when needed

If and only if the user invoked `neuro-preprocess`, selected cluster execution,
and has no suitable profile, read `references/cluster-profile.md` and guide the
user through the private initializer. The user runs initialization in a terminal
they control. Never collect credentials or PHI in chat and never run the
interactive initializer on the user's behalf.

Do not open, print, summarize, copy, or search the stored profile with generic
filesystem or shell tools. The permitted interface is:

```bash
python scripts/manage_cluster_profile.py status PROFILE_ID
```

It returns aliases, resource ceilings, permission state, and a fingerprint but
not host, path, Slurm account/QoS, or container location values.

## 3. Build an opaque dry-run plan

Use `scripts/build_preprocess_plan.py` with only user-confirmed aliases, an
approved pipeline/version, de-identified BIDS participant labels, and bounded
resources. The compiler validates the private profile internally.

Return the plan ID, selected aliases, requested resources, approval state, and
all blockers. Never reconstruct or reveal values hidden behind aliases. A phase
0 plan is non-executable and must retain `human_submission_approval_pending`.

## 4. Stop at the phase-0 boundary

Do not establish SSH, run `ssh -fN`, render or submit `sbatch`, inspect remote
paths, run a container, read NIfTI/DICOM, or claim BIDS/QC success. Explain which
blockers a later deterministic executor must verify. Route completed QC and
provenance artifacts back to `neuro-audit`; do not grant that skill execution
authority.
