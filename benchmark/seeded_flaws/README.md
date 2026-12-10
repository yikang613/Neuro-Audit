# Seeded-flaw benchmark

Does `neuro-review` find a known pitfall, and does the plugin add anything over
the same model without it?

## Design

- `cases.json` holds 16 rule pairs: four core rules and two per MRI module. Each
  pair is a synthetic excerpt with one seeded pitfall and a clean twin in which
  that pitfall is fixed. Twelve flaws are statements in the text; four are
  required information that is missing.
- Each excerpt is reviewed by two arms with the same model, tools, and task
  text: `skill` (this plugin, through `/neuro-audit:neuro-review`) and
  `baseline` (no plugin). User settings, user plugins, and MCP servers are
  switched off in both arms. The plugin copy given to the model excludes this
  folder.
- Each arm answers in free text. A separate call lists its findings, and a judge
  call that is blind to arm and variant decides whether any finding asserts the
  target problem.

```bash
python scripts/run_seeded_benchmark.py --model sonnet --out benchmark/seeded_flaws/results/<name>/rep1
python scripts/summarize_seeded_benchmark.py benchmark/seeded_flaws/results/<name>
```

The runner calls a live model through the `claude` CLI, so it is not part of CI.

## Limits

- The flaws are explicit, sit in one paragraph, and are well known, so detection
  is at ceiling in both arms and cannot separate them.
- The "asserted on the clean twin" count is not a validated false-positive rate.
  On inspection, most of those findings raise a different residual concern on
  the same topic, which the judge counted as a match.
- The excerpts, the extraction step, and the judge all come from the same model
  family as the reviewer.
- One model, three repetitions, 16 pairs.
