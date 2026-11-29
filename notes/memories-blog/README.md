# Claude Code memories: what they are, how to use them, and a real example

Working notes for a blog post. The example is a real handoff from a long Claude Code session
on 2026-11-29 (EyeOnMajors). Hostnames, IPs, emails and exact user counts are generalized.

---

## What a "memory" is

Claude Code keeps a small, **file-based memory per project**: a folder of Markdown files that
Claude writes and reads on your behalf.

- **Location:** `~/.claude/projects/<project-slug>/memory/`. The slug is the project path with
  `/` turned into `-`, e.g. `~/.claude/projects/-Users-me-git-golfmajors/memory/`.
- **One fact per file.** Each file has a short frontmatter header and a body:
  ```markdown
  ---
  name: fetch-before-branching
  description: Always git fetch and compare with origin before branching or deploying
  metadata:
    type: feedback
  ---

  <the fact; for feedback/project: a **Why:** and a **How to apply:** line>
  ```
- **An index:** `MEMORY.md`, one line per memory (`- [Title](file.md) — hook`). The index is
  what gets loaded into Claude's context at the start of each session in that project. The
  individual files are read when they're relevant.
- **Links:** a memory can point at others with `[[name]]`. A link to a memory that doesn't
  exist yet is fine; it marks something worth writing later.

### The four types

| Type | What goes in it | Example |
|---|---|---|
| `user` | Who you are: role, expertise, preferences | "Prefers plain-language summaries; writes a blog about the tools" |
| `feedback` | How Claude should work: corrections and confirmed approaches, **with the why** | "Fetch before branching (a stale `main` nearly rolled prod back)" |
| `project` | Ongoing work, goals and constraints that aren't in the code or git history (absolute dates) | "Free-model plan: Part 0 shipped 2026-11-29; Parts A–C next" |
| `reference` | Pointers and recipes: where things live, how to run things | "Run tests locally with asdf Ruby + `PARALLEL_WORKERS=1`" |

## What memory is *not* for

- **Things the repo already records.** Code structure, past fixes, git history, and
  `CLAUDE.md` content belong in the repo, not in memory. If you ask Claude to "remember" one of
  those, a good response is to ask what was non-obvious about it and save *that*.
- **Conversation-only details** that won't matter next session.
- **Duplicates.** Update the existing file instead; delete memories that turn out to be wrong.

### Memory vs `CLAUDE.md`

| | `CLAUDE.md` | Memory |
|---|---|---|
| Lives in | the repo (team-visible, versioned) | your home dir (personal, per project) |
| Holds | instructions and conventions for anyone working on the code | what *this* user and Claude learned: gotchas, preferences, in-flight status |
| Written by | you (or Claude at your request) | Claude, usually when you say "remember…" or at a handoff |

Rule of thumb: if a teammate should follow it, put it in `CLAUDE.md`. If it's "what we learned
the hard way" or "where we left off", it's a memory.

## How to use them

- **Ask for it.** "Remember that…", "save that as a memory", or at the end of a long session,
  "save what you'd need to pick this up fresh."
- **Let Claude decide the type and the file.** It should check for an existing memory first,
  then add one line to `MEMORY.md`.
- **Treat recalled memories as background, not orders.** They reflect what was true when
  written. If a memory names a file, flag or command, Claude should verify it still exists
  before relying on it.
- **Prune them.** Ask "what's in memory?" now and then, and delete stale ones.

## Why bother: the fresh-session handoff

Long sessions get expensive. Every turn re-sends the whole context, and the oldest details may
get summarized away. The fix is to **start a fresh session**, but a fresh session forgets
everything that wasn't written down.

Memories are the bridge:
1. Near the end of a long session, ask Claude to save the practical knowledge it would need
   next time: environment recipes, gotchas, status, where the plan lives.
2. Start a new session and give it a one-line instruction. The index loads automatically, and
   the details come in when needed.

You keep the hard-won knowledge, and you shed the token cost of the history.

---

## Worked example: handing off a long session (EyeOnMajors, 2026-11-29)

### The situation

One long day in Claude Code, pair-reviewed with Codex via rex-pair:
- Shipped Google sign-in.
- Ran a cleanup plan (staging isolation, small security fixes, a green test suite).
- Found and hot-fixed a live authorization bug (anyone could edit or delete anyone's fantasy
  golf team).
- Freed ~68 GB on a nearly full Podman VM.
- Planned the next feature ("EyeOnMajors goes free"), which Codex reviewed and approved.

The context was huge. The user asked: *"any preference for now or a new fresh session? any
benefits?"*

### Claude's recommendation

Fresh session, because:
1. The context is long and expensive to resend.
2. The approved plan is already in a file, and Codex's review history is on disk.
3. A fresh Codex conversation for the next code audits avoids the usage limit hit earlier in
   the day.

The one cost was losing the day's practical knowledge, so Claude proposed saving it to memory
first. The user said: *"yes save those memories, and can you open a new session in
rex-pair?"*

### What got saved (5 memories + index)

`MEMORY.md`, the index loaded every session:
```markdown
- [Free-model plan status](free-model-plan-status.md) — approved plan path; Part 0 shipped, Parts A–C to implement next
- [Local test recipe](local-test-recipe.md) — asdf Ruby + local Postgres env vars, PARALLEL_WORKERS=1, chromedriver PATH trick
- [Mac mini ops](mac-mini-ops.md) — sandbox-disabled SSH, separate staging/prod Podman projects, VM disk/RAM notes
- [Codex diff audits on committed work](codex-diff-audit-committed-work.md) — soft-reset trick; usage-limit gotcha
- [Fetch before branching](fetch-before-branching.md) — stale-main near miss; always compare with origin before branch/deploy
```

#### 1. `local-test-recipe.md` (type: `reference`)
A recipe that took real digging to work out. The shell defaulted to the wrong Ruby. The test
DB credentials pointed at Docker. Forked parallel test workers hung on macOS. A stale
Homebrew chromedriver broke browser tests.
```markdown
---
name: local-test-recipe
description: How to run the golfmajors test suite and system tests locally with plain bin/rails (not Docker)
metadata:
  type: reference
---
export PATH=~/.asdf/installs/ruby/3.3.6/bin:$PATH   # shell defaults to Ruby 4.0.9
export PG_USERNAME=<local-user> PG_PASSWORD= DB_HOST=localhost RAILS_ENV=test PARALLEL_WORKERS=1
bin/rails test        # forked parallel workers hang on macOS -> PARALLEL_WORKERS=1
- System tests: remove Homebrew's stale chromedriver from PATH so Selenium Manager fetches a matching one
- Gem sources live under ~/.asdf/.../gems/ (check them before trusting citations)
- Suite was 160 runs / 0 failures on 2026-11-29; any failure is new
```
*Why it's a good memory:* none of this is in the repo (CLAUDE.md says "use `make test` in
Docker"), and rediscovering it cost about 30 minutes.

#### 2. `mac-mini-ops.md` (type: `project`)
Operating facts about the home server that hosts production and staging:
```markdown
- SSH <user>@<mini-ip>: Claude Code's sandbox blocks LAN addresses ("No route to host");
  disable the sandbox for ssh/curl to the mini.
- Deploys: push staging -> self-hosted runner -> make staging-deploy-podman; push main ->
  backup + make prod-deploy-podman. Migrations run on container start (db:prepare).
- Since 2026-11-29 staging is its own podman-compose project; never run
  `down --remove-orphans` (removes every container with the project label, including prod).
- Podman VM: 2 -> 6 GB RAM; staging containers capped at 1 GB each.
- VM disk hit 97% from never-pruned build images and broke a deploy; ~68 GB reclaimed.
  Never prune infra images or volumes.
**Why:** these cost real time to discover. **How to apply:** check VM disk before deploys;
keep prod untouched when working on staging.
```
*Why it's a good memory:* it's environment knowledge, not code. The shared-pod hazard and the
full disk would bite again.

#### 3. `codex-diff-audit-committed-work.md` (type: `feedback`)
A tool limitation plus its workaround:
```markdown
`codex-review --diff` builds its patch from `git diff HEAD` + untracked files, so committed
work is invisible to the audit. Workaround: save the branch tip, `git reset --soft origin/main`
(working tree unchanged, changes become staged), run the audit, then `git reset --soft <tip>`.
Also: one run resumes one Codex conversation, which grows large and can exhaust Codex's
5-hour window; failed rounds show the reason only in round-N.events.jsonl.
**Why:** an empty diff means Codex audits nothing. **How to apply:** soft-reset first;
prefer new runs for new plans.
```
*Why it's a good memory:* without it, the next session would get a meaningless "SHIP" on an
empty diff.

#### 4. `fetch-before-branching.md` (type: `feedback`)
A near miss turned into a rule:
```markdown
Run `git fetch origin` and confirm main == origin/main before branching, and confirm
fast-forward before pushing staging or main.
**Why:** the Google sign-in branch was built on a local main 16 commits behind GitHub (the
owner's own summer work, already in production); deploying it as-is would have rolled
production back. Caught only at deploy time.
**How to apply:** fetch at session start and before every staging/production push.
```
*Why it's a good memory:* it's a correction with the reason attached, so the next session
applies the spirit of the rule, not just the letter.

#### 5. `free-model-plan-status.md` (type: `project`)
Where the work stands, so the next session starts in the right place:
```markdown
Approved plan (Codex SHIP, round 4): ~/.claude/plans/<plan-file>.md
- Part 0 (team authorization hotfix): SHIPPED to production 2026-11-29, verified.
- Parts A–C: NOT STARTED. A = free caps (3 groups/100 players, grandfather paid plans,
  enforce only on joins under locks). B = pricing page -> one Free card + "Bigger group? email
  support". C = email confirmation + verified-or-established gate (never backfill
  email_verified_at; sign-in linking trusts it), invite caps with a durable ledger, Turnstile,
  rate limits, dry-run cleanup.
- Owner's direction: free "open door"; caps only stop spam; paid "Boost" later.
- Global pool is a read-only leaderboard, not an entry target.
Related: [[local-test-recipe]], [[mac-mini-ops]], [[codex-diff-audit-committed-work]],
[[fetch-before-branching]]
```
*Why it's a good memory:* the plan file holds the *what*. The memory holds the *status* and
the product intent behind it, plus the one security subtlety (don't backfill the verified
flag) that's easy to get wrong.

### Then: the new session

Claude launched a new pair session (`rex-pair ~/git/golfmajors`). The new Claude only needs
one line:

> Implement the approved free-model plan, Parts A–C (Part 0 already shipped). Plan: `<path>`.
> Use a fresh Codex run for the diff audits.

It starts with the memory index in context, so it already knows how to run the tests, how to
reach the server safely, how to audit committed work, to fetch before branching, and where
the plan stands. None of the 10+ hours of history needs resending.

---

## Takeaways for the post

- **Memories are notes Claude keeps for itself, per project, as plain Markdown you can
  read, edit and delete.** No magic, no hidden state.
- **The best memories are expensive lessons:** recipes, gotchas, near misses, and "where we
  left off". The worst are things already in the repo.
- **Always attach the *why*.** "Fetch before branching" alone is a rule. With the near-miss
  story, it's judgment the next session can apply to cases the rule doesn't name.
- **Use memories to make fresh sessions cheap.** A handoff costs five small files, and you
  get a clean context, lower cost, and no relearning.
- **Watch for privacy.** Memories live in your home directory, but if you blog them, like
  this, generalize hosts, IPs, emails and numbers first.

## Open questions / ideas to explore in the post

- How often to prune: a "review memories" step at the start of a big new task?
- Team use: should some `feedback` memories graduate into `CLAUDE.md`?
- Pairing memories with rex-pair: the Codex reviewer doesn't see Claude's memories. Should key
  ones be added to the plan for review?
