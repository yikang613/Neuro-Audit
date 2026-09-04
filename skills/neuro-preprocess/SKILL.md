---
name: neuro-preprocess
description: >-
  Plan and gate safe, auditable MRI preprocessing for a local single-subject
  MRIQC/fMRIPrep pilot or an approved Slurm cluster profile. Use when the user
  explicitly asks to preprocess MRI, run fMRIPrep/MRIQC, or prepare a cluster
  preprocessing run. Local execution uses fixed deterministic adapters;
  cluster support remains non-executable and dry-run only.
---

# Neuro Preprocess

Create a constrained preprocessing plan without exposing cluster configuration
or granting the model direct data-plane access. Read `manifest.yaml` and every
`always_load` item before proceeding.

## 1. Activate only for preprocessing

Determine whether the user wants a local/WSL pilot or cluster execution. Do not
create a cluster profile merely because the plugin was installed or because the
user invoked `neuro-audit`, `neuro-review`, or `neuro-write`.

For a local/WSL pilot, read `references/local-pilot.md`. Do not request or open
raw imaging data, a private request, an immutable plan, or private logs. The user
prepares the request outside the repository and receives only redacted CLI
output in the conversation.

## 2. Gate a local pilot

The deterministic adapter may plan one de-identified BIDS participant for
MRIQC or fMRIPrep. Planning does not authorize execution. The user—not the
model—must enter the exact plan-specific approval receipt in a Linux/WSL
terminal. Never automate, infer, or replay that approval.

After approval, the adapter alone may perform version checks, BIDS validation,
and a single fixed container run. Report only its redacted status. A successful
exit code is not QC acceptance; require human review before scale-up.

## 3. Initialize a cluster profile only when needed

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

## 4. Build an opaque cluster dry-run plan

Use `scripts/build_preprocess_plan.py` with only user-confirmed aliases, an
approved pipeline/version, de-identified BIDS participant labels, and bounded
resources. The compiler validates the private profile internally.

Return the plan ID, selected aliases, requested resources, approval state, and
all blockers. Never reconstruct or reveal values hidden behind aliases. A phase
0 plan is non-executable and must retain `human_submission_approval_pending`.

## 5. Stop at the cluster phase-0 boundary

Do not establish SSH, run `ssh -fN`, render or submit `sbatch`, inspect remote
paths, read NIfTI/DICOM, or claim BIDS/QC success. Local execution authority does
not extend to a cluster. Explain which blockers a later deterministic cluster
executor must verify. Route completed QC and provenance artifacts back to
`neuro-audit`; do not grant that skill execution authority.
