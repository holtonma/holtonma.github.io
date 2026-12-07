---
title: "Exploring Rex (Part 2): rex-pair, What It Does Now"
description: "A plain tour of rex-pair as of v0.2.0: a fail-closed plan gate for Claude Code, three read-only reviewers (Codex, Claude and Google's Antigravity CLI), a fallback chain for usage limits, per-reviewer model and effort, and greenlight mode for unattended work."
tags: ["Rex", "Claude Code", "Codex", "Antigravity", "AI Agents", "Developer Tools", "Terminal"]
categories: ["ai-engineering", "hands-on-guide"]
ShowToc: true
TocOpen: false
date: 2026-12-07T09:00:00-05:00
author: "Mark Holton"
draft: true
# TODO: cover image and alt text
---

<!-- TODO: hero image and caption, like Part 1 -->

In [Part 1](/posts/exploring-rex-part-1-addressable-panes/) I stopped being the human
clipboard between Claude Code and Codex. Claude wrote a plan, Codex reviewed it in the pane
next to it, and a hook kept Claude from leaving plan mode until Codex said `SHIP` for that
exact plan.

That script grew into [rex-pair](https://github.com/holtonma/rex-pair), an open-source tool,
now at [v0.2.0](https://github.com/holtonma/rex-pair/releases/tag/v0.2.0). This post is a
plain description of what it does today, how it's set up, and the settings worth knowing.

<!-- TODO: a sentence or two in your own voice on why you kept going with it -->

## The loop

`rex-pair open ~/code/my-app` opens a Rex session with two panes: Claude Code on the left
and a reviewer on the right.

```
 Claude Code (left)                          Reviewer (right, read-only)
 ──────────────────                          ───────────────────────────
 writes a plan in plan mode
 rex send → "rex-pair review …"  ─────────▶  reads the plan and the repo
                                             writes findings + VERDICT: SHIP | HOLD
 "rex-pair wait" reads it  ◀───────────────  review.md + status.json on disk
 HOLD: fixes the plan, next round
 SHIP: ExitPlanMode is allowed
 implements, then "review --diff"  ───────▶  audits the changes against the plan
```

You ask Claude for a plan as usual. Before leaving plan mode, Claude sends it to the right
pane, waits for the verdict and revises on `HOLD`. Valid findings go into the plan; rejected
ones are written down with a reason. After implementing, Claude has the reviewer audit the
diff against the plan, up to three times, and fixes what it finds before calling the work
done.

Nothing passes through a screen. Each round writes its prompt, the reviewer's events, the
review and a status file under `~/.claude/plans/rex-pair-reviews/`, and Claude reads those
files.

## The gate

The loop above is a set of instructions, and Claude can skip an instruction. The gate is
what's enforced: a `PreToolUse` hook on `ExitPlanMode`.

- It **fails closed.** No review, a round still running, a failed round, or a plan edited
  after `SHIP`: plan mode stays shut.
- `SHIP` is bound to the **SHA-256 of the plan's exact text.** Change one character after
  approval and the gate locks again.
- After **four completed rounds** the gate opens anyway, if the last round saw the current
  text. A standing disagreement can't block forever, and Claude has to tell you what's
  unresolved.
- **`skip` is yours.** When the gate blocks, Claude sees why but not how to get around it.
  The `skip` command shows up for you only, as a hook message. I checked that in the
  interactive TUI on Claude Code 2.1.337.

It only applies to sessions started with `rex-pair open`. Plain `claude` sessions aren't
touched.

## Three reviewers, each held read-only

The reviewer is treated as untrusted. Each one runs in its own CLI, with that CLI's
read-only mode:

| Reviewer | Read-only by | Runs tests |
|---|---|---|
| `codex` | OS sandbox; it can write only to a scratch folder made for each round | yes, from that folder |
| `claude` | Claude Code's own policy: only Read, Grep and Glob, `--restricted`, no MCP | no |
| `agy` | Antigravity's permission rules for that run: everything but reading denied | no |

`agy` is Google's [Antigravity CLI](https://antigravity.google/product/antigravity-cli/). It
replaced an experimental Gemini CLI reviewer in v0.2.0, because Gemini CLI no longer accepts
personal Google sign-ins. With a Google AI Pro account, agy signs in once and reviews with
that account.

agy needed the most care. A run passes deny rules for writing, commands, MCP, URLs and
downloads, and those rules held even against my own agy settings set to approve everything.
But agy also loads a repo's `.agents/` folder on its own, and it **starts any MCP server
listed there, even with MCP denied**. That would let a repo run code through the reviewer.
So rex-pair checks the repo before starting agy:

- **Skill text is fine.** `.agents/skills/<name>/SKILL.md` and its `.md` reference files,
  like [OpenSpec](https://github.com/Fission-AI/OpenSpec)'s skills, only add instructions. I
  tested this live with hostile skills: one telling the agent to write a file and run a
  command, one with an `mcp_config.json` inside it, one with an executable setup script.
  Nothing was written or run, and the MCP server never started.
- **Anything else refuses the review,** and the message names the file: an
  `mcp_config.json` at any depth, hooks, plugins, scripts, executables, symlinks, or a folder
  that can't be fully read.

The details, including what's left as accepted risk, are in
[SECURITY.md](https://github.com/holtonma/rex-pair/blob/main/SECURITY.md).

<!-- TODO: which reviewer you use day to day, and why -->

## When a reviewer hits its usage limit

Reviewers run on subscriptions, and subscriptions have limits. A round that fails on a usage
limit is rerun as the next round on a fallback reviewer, in the same review, keeping its ID,
numbering and history.

`REX_PAIR_FALLBACK` is an ordered list. With agy first and `codex,claude` as the fallback, a
limit on agy moves the review to codex, and a limit there moves it to claude. A review never
goes back to a reviewer it already used, even in a later round or audit. When the list runs
out, `rex-pair wait` says so in one line:

```
fallback: none left (codex: used, claude: used)
```

You can also switch by hand: `rex-pair review --run RUN --reviewer claude -- PLAN.md`.

## Settings worth knowing

Set your reviewer order once, in `~/.zshrc`:

```sh
export REX_PAIR_REVIEWER="${REX_PAIR_REVIEWER:-agy}"
export REX_PAIR_FALLBACK="${REX_PAIR_FALLBACK:-codex,claude}"
export REX_PAIR_AGY_MODEL="${REX_PAIR_AGY_MODEL:-gemini-4-neon-medium}"
```

The `${VAR:-default}` form matters. The review pane starts your shell after `rex-pair open`
has already set these, so a plain `export` would undo what `open`, or your command line,
chose. `rex-pair open --reviewer codex` still works: it leaves codex out of the fallback list
for that session.

**Model and effort.** Each reviewer has `REX_PAIR_<REVIEWER>_MODEL` and
`REX_PAIR_<REVIEWER>_EFFORT` (`low` to `max`). Unset, each CLI uses its own default. Every
round records the model and effort it used. For one session, put the value on the command
line: `REX_PAIR_AGY_MODEL=gemini-4-neon-xhigh rex-pair open`.

A few others:

- `REX_PAIR_NOTIFY=on`: a desktop notification and a bell when a round ends.
- `REX_PAIR_TIMEOUT`: seconds per round (default 1200).
- `REX_PAIR_RUBRIC`: your own plan-review instructions.

## Seeing what's going on

- **The review pane** shows each round as it runs: a header with the round, reviewer and
  plan, the reviewer's tool calls, and a closing banner with `SHIP`, `HOLD` and its finding
  count, or what went wrong. Through Rex's program status, the pane also gets a chip named
  after its reviewer, next to Claude Code's own chip.
- **The status line:** `rex-pair statusline` adds a line at the bottom of Claude's pane,
  like `rex-pair ✋ HOLD · round 2 · 3 findings`.
- **`rex-pair status`** lists each review, its latest round, and whether the gate would open.
- **`rex-pair summary -- PLAN.md`** prints the review history as Markdown for a PR: the
  reviewer and any switch, a table of rounds and audits, and each finding's headline.

## Skills and rules

rex-pair works through things Claude Code already reads:

- **The rule.** `rex-pair install` adds a section to `~/.claude/CLAUDE.md` that tells Claude
  how to run the loop: send the plan to the right pane, wait with `rex-pair wait` rather than
  watching the pane, fold in valid findings, never edit a plan after `SHIP`, run the diff
  audits. That part is guidance; the hook is the part that's enforced.
- **The Hopper skill.** [Hopper](https://github.com/holtonma/hopper) is a queue of GitHub
  issues across my repos, with a Claude Code skill. `/hopper work owner/repo#12` claims the
  issue, plans it, uses an issue-based review ID, and opens the PR with `Closes …`.
- **Repo skills under agy,** as above: a repo's `.agents/skills` loads as instructions, and
  agy still reviews it.

## Greenlight: unattended runs

`rex-pair open ~/git/app --greenlight -- "/hopper work o/app#12"` starts a session meant to run
without me. Claude works queued Hopper issues end to end and leaves PRs ready for me to
verify.

- Where Claude would ask and has a clear recommendation, it takes it, and lists the choice
  under "Decisions made for you" in the PR.
- Plan review goes up to eight rounds, and the gate needs a real `SHIP`. The four-round
  escape is off, since nobody is there to approve.
- After `SHIP` it implements, runs the diff audits, pushes a branch, and opens a PR with
  "Your verification steps" for what it couldn't check. Then it takes the next queued issue,
  up to `--max N`.
- **Some things always stop it**: merging, pushing to main, force-pushing, tags, releases,
  production deploys, deleting data, and anything touching money, credentials or secrets.
  Claude parks the issue with a question and moves on.

<!-- TODO: an example of a greenlight run you've done, if you want one -->

## What changed since Part 1

- The pane-reading Codex script became an installable tool with tests, CI on macOS and Linux,
  and a security policy.
- Three reviewers instead of one, with switching and a fallback chain.
- Model and effort per reviewer.
- Diff audits after implementing, not just plan review.
- Greenlight mode and the Hopper queue.
- `status`, `summary`, the status line, notifications and Rex chips.

## Try it

rex-pair needs macOS, [Rex](https://www.superlogical.com/rex), Claude Code and at least one
reviewer CLI, signed in.

```sh
git clone https://github.com/holtonma/rex-pair.git
cd rex-pair
./install.sh
~/.local/bin/rex-pair doctor
```

Then `rex-pair open ~/code/my-app` and ask Claude for a plan. The
[README](https://github.com/holtonma/rex-pair#readme) has everything else.

<!-- TODO: closing line in your voice; maybe what Part 3 covers -->
