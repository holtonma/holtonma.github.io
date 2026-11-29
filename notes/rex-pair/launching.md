# Launching rex-pair

```sh
rex-pair            # current folder
rex-pair ~/git/golfmajors
```

What it does (the zsh function, abridged):

1. `rex new <repo-name> -c <repo> --window review --interactive --json -- env CODEX_REVIEW_REPO=<repo> zsh -i`
   creates a session whose first pane is the **review pane**, a plain zsh.
2. `rex split … --split=left --ratio 50 --label claude -- env CODEX_REVIEW=1 CODEX_REVIEW_SESSION=<sid> CODEX_REVIEW_PANE=<block> CODEX_REVIEW_REPO=<repo> claude`
   puts Claude on the left, with the review pane's address in its environment.
3. `rex do session.select session_id=<sid>` tries to switch you into the new session.

## Environment Claude gets

| Var | Meaning |
|---|---|
| `CODEX_REVIEW=1` | Turns on the plan-review loop in CLAUDE.md |
| `CODEX_REVIEW_SESSION` | The Rex session ID that holds the review pane |
| `CODEX_REVIEW_PANE` | The Rex block ID of the review pane (`rex send -s … -b …`) |
| `CODEX_REVIEW_REPO` | The repo Codex reads. `codex-review` takes it from here, never from the command line |

## Gotchas (from the first real session)

- **The review pane is a shell, not Codex.** Codex only runs when Claude sends
  `codex-review …`. If you start `codex` there by hand (we did), the pane shows
  `› Ask Codex to do anything`. Claude's rule is to check for a shell prompt first, so it
  stopped and asked. The user said "exit it for you", and Claude sent `ctrl+c ctrl+c`.
  **Leave the pane at the prompt.**
- **`rex send-key` key syntax is `ctrl+c`**, not `ctrl-c` (that fails with
  `invalid key "ctrl-c"`).
- **rex-pair doesn't put you in the new session.** It opens the two-pane session, but you stay
  where you were. The switch command's output goes to `/dev/null`, and it only works when
  **Remote Control** is on (Rex Settings > General). Otherwise it prints a fallback hint that is
  easy to miss. See todo-open-source.md.
- **Model and effort come from `~/.codex/config.toml`.** `codex-review` passes no model flags.
  In our session that was `model = "gpt-6-astra"` and `model_reasoning_effort = "medium"`. To
  review at higher effort today, point `CODEX_REVIEW_CODEX` at a wrapper script that adds
  `-c model_reasoning_effort="high"`.
