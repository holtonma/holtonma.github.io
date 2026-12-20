---
title: "Rex and Claude Code: A Setup Guide for Agents That Work Beside You"
description: "How to set up Superlogical's Rex terminal for Claude Code: install Rex, run rex skill setup, let Claude run work in panes beside it with rex split, rex send and rex capture, keep agents running on Rex's server, and build your own actions into Rex."
tags: ["Rex", "Claude Code", "AI Agents", "Developer Tools", "Terminal"]
categories: ["ai-engineering", "hands-on-guide"]
ShowToc: true
TocOpen: false
date: 2026-12-16T09:00:00-05:00
author: "Mark Holton"
draft: true
cover:
    image: "/images/rex-and-claude-code-setup-guide-hero.jpg"
    alt: "Two terminal windows built as machines in a dark blue and purple factory, joined by a glass tube of glowing color. In the left one, a smiling robot reaches through a round opening. In the right one, a happy robot in goggles holds a row of four blocks with green checks. A person with a coffee mug walks away."
    caption: "The agents keep working in their panes while I go get coffee."
---

![Two terminal windows built as machines in a dark blue and purple factory, joined by a glass tube of glowing color. In the left one, a smiling robot reaches through a round opening. In the right one, a happy robot in goggles holds a row of four blocks with green checks. A person with a coffee mug walks away.](/images/rex-and-claude-code-setup-guide-hero.jpg)
*The agents keep working in their panes while I go get coffee.*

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

You don't need an invite or an account anymore. Superlogical [opened it to everyone](https://www.superlogical.com/updates/rex-available-to-everyone)
on December 3, 2026, after two months of invited testing.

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

## Why the server behind it matters for agents

This is the part of Rex I'd point to first. Rex comes in two pieces
([What's Rex](https://www.superlogical.com/rex/docs/what-is-rex)): a **server** that runs your
shells and keeps each terminal's screen and history, and **clients** that show them, such as
the Mac app, the iPhone and iPad app, and the `rex` CLI. Rex for Mac runs a server on your
Mac for you. The server keeps going when no app is connected.

For a long-running agent, that changes a few things:

- **Closing the window doesn't stop the work.** Quit the app, or close the lid, and the
  server keeps the session running. Open the app again and everything is there, with its
  full history.
- **Restarting the server brings back the layout.** After an update or a reboot, the server
  restores every session, tab and pane, with their labels
  ([Session Restore](https://www.superlogical.com/rex/docs/features/session-restore)).
- **Claude Code comes back in the same conversation.** Claude Code is one of the agents Rex
  resumes today: it restarts in the same pane, in the same conversation, with the flags the
  rule keeps (such as `--model opus`). It needs the hook from `rex skill setup` and a trust
  rule, which Rex ships for Claude Code. One catch: the resumed Claude starts with a new
  terminal's environment, so a variable you exported by hand before starting it is gone.
- **You can check from somewhere else.** A client can connect to several servers over a
  local socket, SSH or Tailscale, and servers also run on Linux, FreeBSD and Windows. So an
  agent can run on a build box while you check its badge from your phone.

To see what a pane would resume, run this from inside it:

```sh
rex block call -b "$REX_BLOCK" program_resume_records
```

`chosen` is the record a restart would resume, and `trusted` says whether a rule allows it.
One thing to know before you rely on it: Rex saves the resume command in plain text,
flags included, so don't put a secret in Claude's command line.

On the evening of December 19 I restarted my home router, and it showed me a small version of
this. A coding agent was running in a Rex session on a Linux box, and for about eight minutes
the box couldn't reach my Mac. The box kept its own internet connection, and the agent never
stopped. It opened its pull request during the outage. Turning the box's Wi-Fi off and on
fixed the link. That was a lost connection, not a restart, so it doesn't show that session
restore works. It does show where the work lives: with the server, not with the window I
happened to be looking through.

<!-- TODO(Mark): keep the router story above, and add a real restart story if you have one,
     like a review or a long task that kept going through a restart or an app update. Also worth checking: whether a rex-pair
     session's REX_PAIR variables survive a resume, given the note above about the
     environment. -->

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
rex send -b shell 'make test'                    # type a command
rex send-key -b shell enter                      # press Enter
rex send-key -b shell ctrl+c                     # stop it
```

The current Rex docs also describe `rex send --submit`, which pastes the text and presses
Enter as one piece of input, so nothing can land between the two. The Rex 1.0.1 I have
installed doesn't have that flag, so these examples use two commands, as my scripts do. Use `rex send` for exact text and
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
rex send -b helper "$(cat task.md)"
rex send-key -b helper enter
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
read-only reviewer (Codex, Claude or Google's Antigravity CLI) on the right, and a hook keeps Claude in plan mode until the reviewer
says `SHIP` for that exact plan. Part 1 covers how it started.

<!-- TODO(Mark): once Part 2 is published, add a link to it here. -->

## Building your own things into Rex

Rex's agent skill is Rex's own: `rex skill setup` installs it, and upgrading Rex updates it.
The Rex docs don't describe a way to bundle your own skills inside Rex. There are two ways
to add your own, though, and I've used the second one a lot.

**1. Custom actions, inside Rex.** Rex is configured in Lua, in one `init.lua`. A custom
action is a named Lua function you define there with `rex.action`. Once it's loaded, it
works like a built-in action: you can bind it to a key, find it in the command palette, or
run it with `rex do` ([Custom Actions](https://www.superlogical.com/rex/docs/customize/actions)).
That last part matters for agents: anything you can run with `rex do`, Claude can run too.

Here's an action, adapted from the docs' own layout example, that opens a new tab with
Claude Code on the left and a shell on the right:

```lua
rex.action{
  name  = "claude_pair",
  title = "Open Claude with a Shell Beside It",
  run   = function(ctx, args)
    local shell = "com.superlogical.terminal.shell"
    local w, err = rex.session.new_window{
      layout = rex.layout.horizontal(0.6,
        rex.layout.block{ flavor = shell, options = { command = { "claude" } } },
        rex.layout.block{ flavor = shell }),
    }
    if err ~= nil then error(err, 0) end
    return { window_id = w.window_id }
  end,
}
```

Run `rex config reload`, then `rex do claude_pair`, or search the palette for its title.
`rex config check PATH` loads a config file and reports the actions it defines, without
touching the running server. `rex actions` lists the actions the server has loaded, and
`rex do PATH --action claude_pair` runs one from a file without reloading.

<!-- TODO(Mark): this action was checked with `rex config check` (it loads, one action) and run
     from a scratch file with `rex do FILE --action claude_pair` in a throwaway session. The
     result was a new tab with two shell panes split 60/40. In the test, the left pane ran a
     harmless `sh -c` echo instead of `claude`, so the real `claude` pane and the palette entry
     are untested. To try it: put the action in your init.lua, run `rex config reload`, then
     `rex do claude_pair` in a scratch session, and confirm Claude starts on the left. If you
     have your own init.lua actions, this is the place to show them. -->

**2. Your own skills, rules and hooks on top.** The other way is to teach Claude Code your
workflow with its own tools, and have those call `rex`. That's what rex-pair is. Its
installer adds two things that Claude Code already reads, and one file for the reviewer:

- a `PreToolUse` hook on `ExitPlanMode` in `~/.claude/settings.json`, the part that's
  enforced;
- a rule in `~/.claude/CLAUDE.md` that tells Claude how to send its plan to the review pane
  with `rex send` and wait for the verdict;
- the review rubric the reviewer reads.

None of that lives inside Rex. It works because Rex gives every pane an address, so a rule
in `CLAUDE.md` can say "send this to block X" and mean it. Part 1 walks through how I built
it, step by step. [Hopper](https://github.com/holtonma/hopper), my GitHub issue queue, adds a
Claude Code skill on top of the same idea. It has since grown a release-train conductor
that works with rex-pair too.

Two Rex flags help here. `rex skill setup --project` installs Rex's skill into the current
repository instead of your account, so it travels with the repo. And `rex skill show` prints
the guide the skill gives agents, so an agent without the skill can read it.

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
  badges. My [Hopper](https://github.com/holtonma/hopper) project now has a conductor that
  assembles ready pull requests into release trains, and I want to see how far that goes.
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
| `rex send -b NAME 'TEXT'`, then `rex send-key -b NAME enter` | Types TEXT into a pane and presses Enter |
| `rex send-key -b NAME ctrl+c` | Sends key presses |
| `rex capture -b NAME --trim` | Prints a pane's screen and scrollback |
| `rex wait NAME` | Waits for a pane's program to exit |
| `rex block call -b "$REX_BLOCK" program_resume_records` | Shows what a pane would resume after a restart |
| `rex do ACTION` | Runs a built-in or custom action |
| `rex actions` | Lists the custom actions the server has loaded |

Start with one pane and one request. The first time you come back from coffee and the tests are
already fixed, you'll see why I stopped babysitting terminals.

## Sources

- [Rex Documentation: What's Rex](https://www.superlogical.com/rex/docs/what-is-rex):
  the server and the clients, and how sessions keep running.
- [Rex Documentation: Session Restore](https://www.superlogical.com/rex/docs/features/session-restore):
  what comes back after a restart, and how Claude Code resumes.
- [Rex Documentation: Custom Actions](https://www.superlogical.com/rex/docs/customize/actions):
  `rex.action`, `rex do` and `rex actions`.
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
