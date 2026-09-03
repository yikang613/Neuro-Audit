---
description: Create a private, gated MRI preprocessing dry-run plan.
argument-hint: [local or cluster target, pipeline, and de-identified BIDS selection]
---

Use the `neuro-preprocess` skill for this request:

$ARGUMENTS

Follow `skills/neuro-preprocess/SKILL.md` as the canonical workflow. Create a
cluster profile only after this skill is invoked and the user chooses cluster
execution. Never read the raw profile, establish SSH, or submit a job.
