# Before open-sourcing rex-pair

- [ ] **Switch into the new session reliably.** `rex do session.select` output goes to
      `/dev/null` and needs Remote Control. Detect failure and print a prominent hint, or use
      another switch mechanism.
- [ ] **Say in the launch output that the right pane is a shell**, and that Codex runs there only
      when Claude sends `codex-review`.
- [ ] **Per-review model and effort:** add `--effort` / `CODEX_REVIEW_EFFORT` (and maybe
      `--model`) passed as `-c model_reasoning_effort=…`. Today it's global
      `~/.codex/config.toml`, or a wrapper via `CODEX_REVIEW_CODEX`.
- [ ] **Token accounting:** write each round's usage, and its change from the previous round,
      into `round-N.status.json`. `turn.completed` usage on a resumed session appears to be a
      running total, so per-round cost has to be computed by hand today.
- [ ] **Document the gate's hash-first rule**: after max rounds, edits still need another round
      or `--skip`.
- [ ] Decide on Codex sitting in an interactive session in the review pane: detect it and tell the
      user, rather than relying on Claude's rule to stop and ask.
