# rex-pair: Claude writes, Codex reviews

Working notes for a future blog post and open-source repo.

**rex-pair** opens a Rex terminal session with two panes:

- **Left:** Claude Code. It explores the repo, writes the plan, and later writes the code.
- **Right:** a plain interactive **zsh**, not Codex. Claude sends `codex-review …` commands to
  this pane. Each command runs Codex non-interactively (`codex exec`, read-only sandbox) to
  review Claude's plan, or later the diff.

A gate stops Claude from leaving plan mode until Codex says **SHIP**, or until the round limit
is reached and the plan is unchanged since the last review. After implementation, Claude asks
Codex to audit the actual diff against the approved plan.

## Pieces

| Piece | What it is |
|---|---|
| `rex-pair` | A zsh function that creates the two-pane Rex session and starts `claude` with the review env vars set |
| `codex-review` | A bash script (bash 3.2+) that runs review rounds, diff audits, skip, stop, and the gate check |
| ExitPlanMode hook | `~/.claude/hooks/codex-ship-gate.sh` runs `codex-review --check-hook` and blocks ExitPlanMode unless the gate passes |
| `~/.claude/codex-review.md` | The reviewer prompt: adversarial, check claims against the repo, one line per earlier finding, last line `VERDICT: SHIP` or `VERDICT: HOLD` |
| CLAUDE.md rule | The "Codex plan review" loop Claude follows: send the round, wait on `status.json`, check each finding against the code, fold valid ones in, record rejected ones with reasons |

## Prerequisites

- `rex` (the Rex terminal and CLI)
- `codex` with `exec --json`, `exec -o`, and `exec resume -o`
- `jq`, plus `shasum` or `sha256sum`
- Claude Code
- `codex-review --install`, which adds the hook, the rule, and the zsh function

## Files in this folder

- [launching.md](launching.md): how to start a session, and its gotchas
- [workflow.md](workflow.md): the plan → review → implement → audit loop
- [journal-2026-11-29-google-auth.md](journal-2026-11-29-google-auth.md): the first real feature
  built this way (Google sign-in for EyeOnMajors)
- [todo-open-source.md](todo-open-source.md): what to fix before publishing
