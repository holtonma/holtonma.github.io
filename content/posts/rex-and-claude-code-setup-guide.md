---
title: "Rex and Claude Code: A Setup Guide for Agents That Work Beside You"
description: "How to set up Superlogical's Rex terminal for Claude Code: install Rex, run rex skill setup, and let Claude open panes, run tests beside itself, and send work to another pane with rex split, rex send and rex capture."
tags: ["Rex", "Claude Code", "AI Agents", "Developer Tools", "Terminal"]
categories: ["ai-engineering", "hands-on-guide"]
ShowToc: true
TocOpen: false
date: 2026-12-16T09:00:00-05:00
author: "Mark Holton"
draft: true
# TODO(Mark): cover image, alt text and caption, like Part 1
---

<!-- TODO(Mark): hero image and caption -->

In [Part 1](/posts/exploring-rex-part-1-addressable-panes/) I wired Claude Code and Codex
together across two Rex panes so I could stop being the human clipboard between them. That
post jumped straight to the finished loop. This one goes back to the start: what you need
to do so Claude Code can use Rex at all, and what it can do for you once it can.

The short version: install Rex, run one command, and start Claude inside a Rex terminal.
After that, Claude can open a pane beside itself, run something there without stealing your
focus, wait for it to finish, and read the result. You ask in plain English, and it uses the
`rex` CLI under the hood.

**Who this is for:** you use Claude Code on a Mac, you've heard of Rex, and you want the
setup and the handful of commands that matter, without reading the whole manual first.

## TL;DR

```sh
# 1. Install Rex for macOS (macOS 15 or later), then open a Rex terminal
# 2. Give your agents the Rex skill and session hook
rex skill setup
# 3. Start Claude Code inside Rex, in a folder you trust
claude
# 4. Ask: "Run the tests beside you and fix whatever fails."
```

The rest of the post explains each step, shows the commands Claude runs for you, and covers
where it breaks.

## What Rex adds that a plain terminal doesn't

[Rex](https://www.superlogical.com/rex) is a terminal and persistent multiplexer from
Superlogical, Mitchell Hashimoto's company. The part that matters for agents is that Rex
has a real control plane. The docs describe four kinds of things, each with an ID that never
changes ([The CLI](https://www.superlogical.com/rex/docs/automate/cli)):

- A **session** is a group of related work, such as one project. The server keeps it running
  whether or not a window is looking at it.
- A **window** is a tab within a session.
- A **block** is one application in a window. Today that means a terminal pane.
- A **client** is a program connected to the server, such as the Mac app.

Every terminal Rex opens gets two environment variables: `REX_BLOCK`, the ID of that pane's
own block, and `REX_SERVER`, the server it runs on. Claude Code's Bash tool inherits them.
So when Claude runs `rex split`, Rex already knows which pane Claude is in and splits that
one. No window indices, no guessing which tab is which.

A useful way to think about it: a normal terminal is a room with a door. Rex is the same room
with an intercom. Anything inside can call the next room by name, talk into it, and listen.

## Step 1: Install Rex

Rex for macOS needs macOS 15 or later. Download it from the
[installation page](https://www.superlogical.com/rex/docs/installation) and open it like any
other Mac app.

<!-- TODO(Mark): confirm whether Rex still needs an invite, or whether the public testing
     beta lets anyone download it today. Part 1 said the public testing beta had started. -->

Rex puts `rex` on the `PATH` of every terminal it opens. Open a Rex terminal and check it:

```sh
rex ls                 # list your sessions
rex session inspect    # details of the session you're in
rex block inspect      # details of the terminal you're typing in
echo "$REX_BLOCK"      # this pane's ID, like block:01a10d99-...
```

If `rex` isn't found, a shell startup file has probably replaced `PATH`. The Rex docs show a
two-line fix: put `$REX_BIN_DIR` back at the front of `PATH` at the end of your `~/.zshrc`
([PATH](https://www.superlogical.com/rex/docs/automate/cli#path)).

## Step 2: Run `rex skill setup`

Claude could figure out the `rex` CLI on its own, but Rex ships an agent skill that makes it
faster and cheaper. One command installs it:

```sh
rex skill setup
```

It finds the agents on your machine and installs two things into each
([Agents](https://www.superlogical.com/rex/docs/automate/agent-skill)):

- **The skill**, in `~/.claude/skills/rex` for Claude Code. It teaches Claude the `rex`
  commands and when to use them. It reads its guide from the installed `rex`, so upgrading
  Rex updates what Claude knows.
- **A session-start hook**, added to `~/.claude/settings.json`. At the start of each session
  it tells Claude that it's running in Rex and which session and terminal it's in, so it
  doesn't spend tokens finding out.

It's safe to run again, and it leaves the rest of your settings file alone. Two flags worth
knowing: `--dry-run` shows what would change, and `--project` sets up the current repository
instead of your account.

Two things trip people up:

1. **Start a new Claude session after setup.** The hook only runs when a session starts.
2. **Trust the folder.** Claude Code runs no hooks at all in a folder you haven't trusted. If
   Claude doesn't seem to know it's in Rex, this is the first thing to check.

`rex skill status` tells you what's installed for each agent (`current`, `outdated`,
`missing` and so on) without changing anything.

<!-- TODO(Mark): add the Rex, Claude Code and macOS versions you ran this walkthrough on,
     like Part 1's "Tested on" line. -->

## Step 3: Ask for things in plain English

Start `claude` in a Rex terminal, in your repo. Now you can ask for things that involve other
panes. These come from the Rex docs' own examples, and they're a good first test:

| You ask | Claude does |
|---|---|
| "Run the tests beside you and fix whatever fails." | Runs the tests in a split, waits for them, reads the failures, then fixes them. |
| "Start the dev server in another tab and tell me when it's ready." | Starts the server without taking your focus, and reads that tab until it says it's listening. |
| "Run `\dt` in the psql pane and tell me what's there." | Types into the psql pane, presses Return, and reads the result. |
| "Close everything you opened." | Closes the panes and tabs it made, and leaves yours alone. |

Where it acts depends on how you say it. "Here", "beside you" or nothing at all means
Claude's own session. "The focused pane" means the pane you're looking at. A name, like
"the psql pane", always wins.

Asking for the app itself to do something, such as switching your Mac to another session,
needs Remote Control turned on in Rex's settings.

## What Claude is doing under the hood

You don't need to know these commands to use Rex with Claude. But knowing them helps when
something goes wrong, and it's how you build your own automations. All of these come from
the [CLI reference](https://www.superlogical.com/rex/docs/reference/cli).

### Run something beside you and get its result

This is the "run the tests beside you" request, done by hand:

```sh
rex split --split=below --ratio 30 --focus=false --keep-open --interactive \
  --label tests --wait -- make test
echo "tests exited with $?"
rex capture -b tests --trim | tail -40
```

What each part does:

- `rex split` makes a new pane next to the current one. `--split=below --ratio 30` puts it
  underneath, at 30% of the height.
- `--focus=false` leaves your cursor where it was.
- `--keep-open` keeps the pane after `make test` exits, so there's still a screen to read.
- `--interactive` reads your `~/.zshrc`, so tools set up there (asdf, nvm and the like) are
  on the `PATH`. Without it, the command gets your login environment but not your
  interactive config.
- `--label tests` names the pane so you can point at it later with `-b tests`.
- `--wait` waits for the command and returns its exit status. That's the reliable "is it
  done?" signal, much better than reading the screen and guessing.
- `rex capture` prints the pane's screen and scrollback. `--trim` drops trailing blank lines.

### Type into a pane that's already running

```sh
rex split --label shell --focus=false            # a plain shell, beside you
rex send --submit -b shell 'make test'          # type a command and press Enter
rex send-key -b shell ctrl+c                     # stop it
```

`rex send --submit` pastes the text and presses Enter as one piece of input, so nothing can
land between the two. Older scripts, including mine, use `rex send` and then
`rex send-key enter`; `--submit` is the cleaner way now. Use `rex send` for exact text and
`rex send-key` for keys like `ctrl+c`, since `send-key` assumes a US keyboard layout.

### Labels at the prompt, IDs in scripts

Labels like `tests` are handy, but they can change and two panes can share one. When a
command matches more than one thing, Rex stops, lists the matches and exits with status 3.
In a script that has to keep working, pass `--json`, save the ID Rex gives back, and use
that. My [rex-pair](https://github.com/holtonma/rex-pair) script does exactly this: it saves
the session and block IDs from `rex new --json` and hands them to Claude as environment
variables.

## Send work to another Claude

Here's the move that got me hooked: one Claude handing work to another Claude in the next
pane.

```sh
rex split --label helper --focus=false --interactive -- claude
# Claude Code needs a moment to start; with a fresh session, trust the folder first
rex send --submit -b helper "$(cat task.md)"
```

That second command is almost word for word from the Rex docs, which use it to send a prompt
file to an agent pane. Now the helper works on `task.md` in its own context window, and
you, or the first Claude, can keep going.

The harder part is getting the answer back. My first instinct was `rex capture` on the
helper's pane. Part 1 is the story of why that's fragile: a full-screen agent interface
doesn't keep scrollback the way a shell does, and text on the screen that looks like "done"
can show up before the agent is done. Two habits fix most of it:

1. **Ask for a file, not a screen.** End the task with "write your answer to
   `notes/answer.md`" and have the first Claude wait for that file.
2. **Ask Rex if the pane is idle.** Claude Code reports its own state to Rex through the
   [Program Status Protocol](https://www.superlogical.com/rex/docs/build/program-status)
   (OSC 7501), which is also what drives the working and done badges on your tabs. rex-pair
   reads it like this:

```sh
rex block call -b helper program_status '{}' |
  jq -r '[.records[]? | select(has("id") | not)][0].state'
# idle, working, blocked, done or error
```

`rex block inspect --json` lists the methods a block offers, if you want to see what else is
there.

When you want this handoff to be enforced, not just asked for, that's what
[rex-pair](https://github.com/holtonma/rex-pair) does. It puts Claude Code on the left and a
read-only reviewer on the right, and a hook keeps Claude in plan mode until the reviewer
says `SHIP` for that exact plan. Part 1 covers how it started.

<!-- TODO(Mark): once Part 2 is published, add a link to it here. -->

## Where it falls short

Being honest about the limits:

- **The app is Mac-only.** Rex servers run on Linux, FreeBSD and Windows, and there's an iOS
  app, but the desktop app this guide uses needs macOS 15 or later.
- **Screens are a lossy handoff.** `rex capture` is great for a shell, a log or a test run.
  For a full-screen program, use a file.
- **Hooks need trust.** No trusted folder, no session hook, and Claude has to work out where
  it is the slow way.
- **The agent can only reach what Rex can.** Claude acts through the `rex` CLI. Anything you
  could do by typing `rex` commands, Claude can do; nothing more.
- **It's another moving part.** If you already have a tmux or WezTerm setup you love, you
  can script some of this there. Part 1 compares WezTerm's CLI in detail. What I like about
  Rex is how little glue I had to write.

## What else I want to try

Here are the things I want to try next with Rex and Claude, roughly from simplest
to most ambitious:

- **A pane as a sensor.** Claude starts `tail -f` on a log, or a test watcher, in a labeled
  pane and checks it while it works, instead of rerunning everything itself.
- **The dev server babysitter.** "Start the server in another tab and tell me when it's
  ready", then "check the server pane for errors" after each change.
- **Claude reviewing Claude.** The same idea as Part 1, with a second Claude Code session
  as the reviewer. Its fresh context is the whole point.
- **One session per task.** `rex skill setup --session-naming` has agents name their session
  after the task, so the session list becomes a list of what's in flight.
- **A conductor.** One pane that hands queued issues to worker panes and reads their status
  badges. My [Hopper](https://github.com/holtonma/hopper) project is heading this way.
- **Asking a human.** An agent that reaches a decision it shouldn't make alone, and pings me
  on my phone instead of waiting in a pane I'm not watching.

<!-- TODO(Mark): keep, cut or reorder these; add any you've already tried. -->

## Cheat sheet

| Command | What it does |
|---|---|
| `rex skill setup` | Installs the Rex skill and session hook into Claude Code (and other agents) |
| `rex skill status` | Shows what's installed, without changing anything |
| `rex ls` | Lists sessions |
| `rex split --label NAME -- CMD` | Opens a pane beside the current one |
| `rex split ... --wait -- CMD` | Same, then waits and returns CMD's exit status |
| `rex send --submit -b NAME 'TEXT'` | Types TEXT into a pane and presses Enter |
| `rex send-key -b NAME ctrl+c` | Sends key presses |
| `rex capture -b NAME --trim` | Prints a pane's screen and scrollback |
| `rex wait NAME` | Waits for a pane's program to exit |

<!-- TODO(Mark): a closing line in your own voice. -->

## Sources

- [Rex Documentation: Installation](https://www.superlogical.com/rex/docs/installation):
  macOS 15 or later.
- [Rex Documentation: Agents and `rex skill setup`](https://www.superlogical.com/rex/docs/automate/agent-skill):
  the skill and hook, folder trust, and the plain-English examples.
- [Rex Documentation: The CLI](https://www.superlogical.com/rex/docs/automate/cli):
  sessions, windows, blocks, `REX_BLOCK`, targets and `PATH`.
- [Rex Documentation: CLI Commands](https://www.superlogical.com/rex/docs/reference/cli):
  `rex split`, `rex send`, `rex send-key`, `rex capture`, `rex wait` and `rex block call`.
- [Rex Documentation: Program Status Protocol (OSC 7501)](https://www.superlogical.com/rex/docs/build/program-status)
- [rex-pair on GitHub](https://github.com/holtonma/rex-pair)
