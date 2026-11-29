# The rex-pair workflow

## 1. Plan (Claude, plan mode)

Claude explores the repo and writes a plan to `~/.claude/plans/<name>.md`. The plan includes
a "Codex rounds" table.

## 2. Plan review rounds (Codex)

Claude makes up a review ID (`RUN`, 8–64 chars of `a-z0-9-`) once per plan, checks that the
review pane is at a shell prompt (`rex capture --trim`), then sends:

```sh
codex-review --start --run RUN -- '<plan path>'   # round 1
codex-review --run RUN -- '<plan path>'           # rounds 2+ (resumes the same Codex session)
```

Results land in `~/.claude/plans/reviews/<sha256 of plan real path>/runs/RUN/`:

```
run.json              plan, repo, Codex session ID
round-N.plan.md       frozen copy of the plan that was reviewed
round-N.prompt.txt
round-N.events.jsonl  Codex JSON events; the last turn.completed line has token usage
round-N.stderr.txt
round-N.review.md     the review; last line is VERDICT: SHIP or VERDICT: HOLD
round-N.status.json   outcome (running/ok/failed/timeout/…), verdict, head, dirty, plan_sha, …
```

Claude waits in a **background** Bash loop on `round-N.status.json`. It never polls the pane.

**On HOLD,** Claude checks each finding against the code itself, folds in the valid ones,
records rejected ones with a reason in the round table, and runs the next round.

## 3. The ExitPlanMode gate

`codex-review --check-hook` (wired up as a PreToolUse hook on ExitPlanMode) lets Claude out only
when one of these holds:

- the last round's `plan_sha` equals the current plan **and** its verdict is SHIP; or
- the last round's `plan_sha` equals the current plan **and** there have been at least
  `MAX_ROUNDS` (4) ok rounds; or
- `codex-review --skip -- PLAN` was run for the current plan text.

The hash check comes first (`codex-review` lines 366–369). So **after round 4, folding in that
round's fixes always needs another round, or a skip.** The cap only lets a plan through
unreviewed if you accept the last HOLD without editing. We hit this: the gate said "the plan
changed after round 4 was reviewed", and the user chose to run round 5.

**Don't edit the plan after SHIP.** The gate checks the exact text Codex approved. In our session
Codex's SHIP came with one Low cleanup (a stranded bullet). We left the text alone and handled
it during implementation.

## 4. Implement (Claude)

Normal Claude Code work, with tests.

## 5. Diff audits (Codex)

```sh
codex-review --diff --run RUN -- '<plan path>'
```

Codex audits the working-tree changes against the approved plan.

The prompt the human used to kick off this step (EyeOnMajors, 2026-11-29):

> Run the rex-pair diff review on the current EyeOnMajors changes. Use the same run ID and plan
> path as the plan review. On HOLD, verify each finding, fix the valid ones, rerun the tests, and
> send the updated diff back to Codex. Stop on SHIP or after three audits. Summarize what changed
> and anything still unresolved.

Files: `diff-N.*`, including `diff-N.patch`. Claude fixes valid findings, reruns the tests, and
audits again, up to 3 times.

## Other commands

- `codex-review --skip -- PLAN`: let ExitPlanMode through for this exact plan text
- `codex-review --stop -- PLAN`: kill a Codex left running after a crash
- `codex-review --check -- PLAN`: print what the gate would decide (exit 0 or 2)
