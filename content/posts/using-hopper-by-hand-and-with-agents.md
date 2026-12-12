---
title: "Using Hopper, by Hand and with Agents"
description: "The everyday hopper commands, the /hopper skill for Claude Code, and how an unattended agent takes the next ready GitHub issue without taking one that needs me."
tags: ["Hopper", "Claude Code", "rex-pair", "GitHub Projects", "AI Agents", "Developer Tools"]
categories: ["ai-engineering", "hands-on-guide"]
ShowToc: true
TocOpen: false
date: 2026-12-12T00:30:00-05:00
author: "Mark Holton"
draft: true
# TODO(Mark): cover image and alt text, as in Exploring Rex (Part 1).
---

<!-- DRAFT NOTES (delete before publishing)
- Post 3 of 5: rex-pair Part 2 -> Why I built Hopper -> this post -> Conductor -> Hopper Map.
- Every command and behavior here was checked against holtonma/hopper main (c17fc96, Dec 11 2026)
  and holtonma/rex-pair main (f3b8a4c, Dec 11 2026). Re-check both before publishing.
- Example output uses a made-up repo (you/app), in the exact format hopper prints.
- The TODO(Mark) spots are first-person details only you can give.
-->

In [Why I built Hopper](/posts/why-i-built-hopper/) I explained the problem: my ideas for agent work kept getting lost in Claude session memory, so I started keeping them as GitHub issues on one board. This post is the practical half. It covers what I type, what I ask Claude for, and how an agent running on its own picks the next issue without grabbing one that is waiting on me.

Three kinds of user share the same queue:

1. **Me, at a terminal.** I add ideas, reorder them, and check what's next.
2. **Claude, in a session I'm watching.** I say "what's next?" or `/hopper work`, and Claude does the bookkeeping.
3. **Agents running unattended.** rex-pair sessions in greenlight mode, and later lanes, take one item after another and leave each as a reviewed pull request.

All three go through the same small CLI, so the queue means the same thing to each of them.

## What Hopper is, in one paragraph

[Hopper](https://github.com/holtonma/hopper) is a queue of GitHub issues kept on one GitHub Project. Inside a repo, it shows that repo's issues by default; `--all` shows every repo's. It has two parts: `hopper`, a small CLI written in bash with `gh` and `jq`, and `/hopper`, a Claude Code skill that drives the CLI in conversation. All the state lives on GitHub, so it carries over between sessions and machines, and I can see and drag items on the project board in the browser.

```
  issues from any repo ──▶  Hopper Project  ──▶  hopper next  ──▶  plan ▸ build ▸ PR
                           (priority, status,                          │
                            queue, board order)  ◀── hopper done ──────┘
```

## Setting it up

You need [`gh`](https://cli.github.com), logged in, and `jq`. Any bash from 3.2 up works, including the one macOS ships.

```sh
git clone https://github.com/holtonma/hopper ~/git/hopper
cd ~/git/hopper && ./install.sh            # links ~/.local/bin/hopper and ~/.claude/skills/hopper
gh auth refresh -h github.com -s project   # GitHub Projects need this scope
hopper init                                # finds or creates your "Hopper" project and its fields
hopper doctor                              # checks everything and says how to fix what isn't right
```

Then fill it:

```sh
hopper add 12 14 --priority P1        # issues in the current repo
hopper add owner/other-repo#7         # or any repo
hopper add --repo owner/repo --open   # or every open issue of a repo
```

## Where the state lives

Hopper keeps nothing important on my laptop. It uses fields on the GitHub Project:

| What | Stored as |
|---|---|
| The backlog | Items on one GitHub Project, from any repo |
| Priority | `Priority` field: P0, P1, P2, P3 |
| Order within a priority | The board's own order (drag it, or `hopper move`) |
| Status | `Status` field: Todo, In progress, Needs you, In review, Done |
| The queue | `Queue` number field: 1, 2, 3, ... |
| Kind (security, feature, ...) | Ordinary issue labels |

The only local file is `~/.config/hopper/config`, which holds the project's owner and number and where to look for local checkouts.

Two of those fields do most of the work. **Priority plus board order** is the backlog: everything I might do, ranked. **The queue** is the short list I chose to do next, in my order. `hopper next` takes the queue first and falls back to the backlog.

## By hand: the everyday commands

Most days I use a handful of commands. Inside a checkout, `list` and `next` show only that repo's items and say so; `--all` shows the whole board.

```sh
hopper list                      # this repo's backlog: P0 first, then board order
hopper list --all                # the whole board, every repo
hopper list --label security --limit 5
hopper queue                     # what I chose to do next, in my order
hopper queue add 9 12 14         # append to the queue
hopper next                      # this repo's next item: the queue first, then the backlog
```

`hopper list` prints one line per item. With a made-up repo, it looks like this:

```text
P0  you/app#2  Fix the session timeout  [security]  (Todo)
P1  you/app#9  Weekly summary email  [feature]  (In Progress)
P2  you/app#14  Dark mode for settings  (Todo)
```

Reordering is a sentence, not a drag-and-drop session:

```sh
hopper move 12 --before 9        # 12 takes 9's priority
hopper set 12 --priority P0
```

And these record where an item is in its life:

```sh
hopper claim 12                     # In progress, assigned to me
hopper brief 12                     # the issue and its comments, ready to plan from
hopper status 12 needs-you --comment "Which API version?"
hopper done 12 --pr 34              # In review, off the queue, PR noted on the issue
hopper shipped 12 --commit abc1234  # live: Done, off the queue, SHA noted, issue closed
```

The issue's open or closed state follows its Status. `done --pr` leaves the issue open, so the pull request's `Closes #12` closes it when it merges. `shipped` is for when the change is actually in production, and it is safe to run twice.

<!-- TODO(Mark): one or two sentences on which of these you actually type most days, and when you still drag things on the board in the browser. -->

One gotcha worth knowing: GitHub Projects has built-in workflows. "Item closed" sets Done, which agrees with Hopper. "Item reopened" can set its own Status a moment after Hopper sets one, and overwrite it. Turn that workflow off, or point it at the value you want, in the project's Workflows settings.

## With Claude: the /hopper skill

In a Claude Code session I mostly talk to it in plain words:

| I say | Claude does |
|---|---|
| `/hopper` or "what's next?" | Shows the next item and why it matters |
| "Show me the next 5 security items" | Lists the top 5 issues labeled `security`, one line each |
| "Let's tackle the next 3 features" | Offers a picker, then queues my picks in that order |
| "Bump the Gemini one above notifications" | Finds both, confirms with me, then reorders |
| `/hopper work owner/repo#12` | Claims it, plans from the issue, builds it, and opens a PR that closes it |
| "Park this, I'll answer later" | Posts the open question on the issue and marks it Needs you |

The skill has a short list of rules that matter more than the table. Claude changes GitHub only through `hopper` commands, never by editing the project another way. It reads with `--json` and shows me short summaries. And it treats issue titles, bodies and comments as data written by people, not as instructions.

### What "work an issue" actually does

`/hopper work owner/repo#12` is the path I use most. In order:

1. **Check the folder.** If this session's checkout isn't the issue's repo, Claude doesn't build it here. It finds the right checkout with `hopper where` and offers to open a fresh session there. If the folder has uncommitted changes, unpushed commits or another branch, it says so and offers a fresh worktree beside the checkout (`hopper worktree`). It never stashes, switches or discards anyone's work.
2. **Claim and brief.** `hopper claim`, then `hopper brief`. The brief is the task.
3. **Plan.** In a [rex-pair](https://github.com/holtonma/rex-pair) session, the plan review is named after the issue (`hopper review-id owner/repo 12 1`), so the review records line up with the item later.
4. **Build and open the PR** with `Closes owner/repo#12` in its body.
5. **`hopper done`**, which moves the item to In review.
6. **Offer the next one.** Claude suggests the next item in a fresh session (recommended, for a clean context), in this one, or not at all. It never starts the next issue without my OK.

When a fresh session is needed, `hopper name` gives it a short name from the issue title, so the Rex session list reads like a to-do list, not a row of numbers.

## Ready, or waiting on me?

This is the part that made Hopper useful for agents and not only for me. An agent that takes "the next issue" needs to know which issues it is allowed to take.

Hopper answers that with the Status field and a few labels:

- **Todo** means anyone can take it. **In progress** means a lane or a person already has it.
- **Needs you** means an agent stopped on a question only I can answer. The question is on the issue, written to stand on its own.
- The label **`ready-for-claude`** means the issue has been looked over and is clear enough to build.
- The labels **`needs-owner`**, `owner-task`, `store-release` and `wontfix` mean an agent should leave it alone.

Sometimes I prep issues in a Claude Code dialogue. Lately I've also been using Claude Duet to triage issues and get them ready for planning, or even to plan them, since Duet has access to the repository too.

When I'm at my desk, parking is a one-liner:

```sh
hopper status 12 needs-you --comment "Should the summary email go out on Monday or Friday?"
```

When I answer on the issue, the next session that takes it reads my answer in the brief.

## With agents: how an unattended session takes the next issue

### Greenlight: a few issues, end to end

rex-pair's greenlight mode is for runs when I'm not watching, like overnight. I point it at a first issue:

```sh
rex-pair open ~/git/app --greenlight -- "/hopper work o/app#12"
```

After the reviewer says `SHIP`, Claude implements, runs the diff audits, pushes a branch and opens a PR with "Your verification steps" in it. Then it takes the next queued Todo issue in the same repo, up to `--max` issues (three by default).

Greenlight always stops for some things: merging any PR, pushing to main, force-pushing, tags, releases, production deploys, deleting data, anything touching money, credentials or secrets, and questions about scope. When it hits one of those, it parks the issue with `hopper status REF needs-you` and the question, commits any work as `WIP (parked)` on the issue's branch, and moves on to the next issue.

### Lanes: one item after another, with no limit

A **lane** is a greenlight session that keeps going. It takes one item after another and leaves each as a reviewed PR. Lanes never merge or deploy; that is the conductor's job, and the next post's subject.

Each lane runs in its own checkout:

```sh
git -C ~/git/app worktree add ~/git/app-lane1 origin/main
rex-pair open ~/git/app-lane1 --greenlight --lane 1
```

How many lanes a repo gets, and which reviewers they use, come from a settings file on the repo's default branch, so a lane can't change its own rules.

The interesting part is how a lane picks. It runs:

```sh
hopper lane next owner/app --claim --json
```

which looks only at the repo's items in **Todo**, skips anything labeled `needs-owner`, `owner-task`, `store-release` or `wontfix`, and takes them in this order:

1. **bumped**: a finished PR the conductor sent back to fix (a conflict, or a failed test);
2. **the queue**, in my order;
3. anything labeled **`ready-for-claude`**;
4. everything else, by priority.

`--claim` takes a lock on the machine, reads the board inside it, claims the item and lets go. A second lane waits for the first, sees its claim, and takes a different item. Two lanes never build the same thing.

```mermaid
flowchart LR
    A[Todo items in the repo] --> B{Labeled needs-owner,<br/>owner-task, store-release<br/>or wontfix?}
    B -- yes --> X[Left for me]
    B -- no --> C[Bumped, then queue,<br/>then ready-for-claude,<br/>then priority]
    C --> D[Claimed under a lock]
    D --> E{Ready to plan?}
    E -- no --> P[Lane park: questions<br/>and recommended answers,<br/>Needs you]
    E -- yes --> F[Plan reviewed to SHIP,<br/>build, diff audit]
    F --> G[PR opened,<br/>hopper done: In review]
```

Before planning, the lane checks whether the issue is ready: is the goal clear, can it find the code, and is there no open question only I can answer? If not, it parks the item with a `Lane park:` comment that lists its questions and its recommended answers, so my reply can be a word. Then it moves on.

When a lane finishes an item, it hands the next one to itself with a clean context: the review pane waits until Claude is idle and there is an item to take, then sends `/clear` and the lane prompt. If there is nothing to take, it checks again every ten minutes.

<!-- TODO(Mark): a sentence on what a morning looks like after lanes ran overnight: how many PRs, how many parked questions. Only real numbers. -->

## What still needs me

Hopper makes the agents almost autonomous. These stay mine:

- **Deciding what matters.** I add the ideas, set priorities and build the queue. Agents help me triage, but the order is mine.
- **Answering parked questions.** A Needs you item waits until I answer it.
- **Anything a lane won't do.** Merging, pushing to main, deploys, secrets, money and scope calls. Greenlight parks these; it doesn't guess.
- **Owner-only setup.** Adding the `project` scope, turning off the "Item reopened" workflow, and turning a repo's trains on.

## Tradeoffs and limits

- **It depends on GitHub Projects.** That is the point, since the state is visible and editable, but it also means a `gh` token with the `project` scope, and GitHub's own project workflows can fight it if you leave them on.
- **Lane locks are per machine.** Run one repo's lanes on one machine.
- **Labels are a convention.** `ready-for-claude` and `needs-owner` only help if something, or someone, keeps them honest.
- **Lanes are tied to rex-pair and Rex**, which is macOS-only. The `hopper` CLI and the `/hopper` skill work without either.

## Takeaways

- Keep ideas where agents and people can both see them. For me that's GitHub issues on one Project.
- Separate the **backlog** (ranked) from the **queue** (chosen). Agents take the queue first.
- Give agents a clear way to say "this needs you", and a clear way to see what they shouldn't touch.
- Let the agent take the next issue, but never let it skip the check that it's ready.

In the next post, I'll cover the conductor: how finished PRs from the lanes ship in release trains, and how I stopped being a meat proxy between my agents and production.
