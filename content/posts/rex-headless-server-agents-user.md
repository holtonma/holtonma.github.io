---
title: "My Coding Agents Run Headless on a Dev Box, as Their Own User"
description: "How I run Claude Code on a headless Rex server on a Linux box: its own user, panes that outlive my laptop, and what a crash taught me about restarts."
tags: ["Rex", "Claude Code", "AI Agents", "Linux", "Developer Tools", "Terminal"]
categories: ["ai-engineering", "hands-on-guide"]
ShowToc: true
TocOpen: false
date: 2026-12-29T09:00:00-05:00
author: "Mark Holton"
draft: false
summary: "I close my laptop and my coding agents keep working. They run on a small Linux box, in terminal panes that belong to a background service. This is how it's set up, how I keep the agents apart from the rest of that machine, and what I found out when its Wi-Fi died."
cover:
    image: "/images/rex-server-orchestration.jpg"
    alt: "A night scene. On the left, a small cottage with a computer tower built into its wall glows from within, and robots work at desks and screens behind its windows. A fence with a padlocked gate surrounds it. On the right, a man with glasses sits at a laptop and moves cards on a glowing see-through display, with a whiteboard full of diagrams behind him. One glowing cable connects the two."
    caption: "Agentic orchestration with Rex server: I direct the work from my Mac. The agents do it on their own box, sandboxed as their own user, myagents."
---

![A night scene. On the left, a small cottage with a computer tower built into its wall glows from within, and robots work at desks and screens behind its windows. A fence with a padlocked gate surrounds it. On the right, a man with glasses sits at a laptop and moves cards on a glowing see-through display, with a whiteboard full of diagrams behind him. One glowing cable connects the two.](/images/rex-server-orchestration.jpg)
*Agentic orchestration with Rex server: I direct the work from my Mac. The agents do it on their own box, sandboxed as their own user, `myagents`.*

I close my laptop and my coding agents keep working. Since December 12, they haven't been running on it.

They run on a small Linux box (on [Pop!_OS](https://system76.com/pop/), an Ubuntu flavor[^omarchy]), in terminal panes that belong to a background service. Nobody has to be logged in there, and no window has to be open. My Mac is just how I look in.

![Rex's session list on my Mac, filtered to "hopp". Under "This Mac" there are two sessions. Under the Linux box there are four: pop-os-hopper, conductor-hopper, hopper-368 and hopper-369.](/images/rex-server-session-list.png)
*One list, two computers. The bottom four sessions are running on the Linux box.[^names]*

This is how it's set up today, how I keep the agents apart from the rest of that machine, and what I found out when its Wi-Fi died.

[^omarchy]: [Omarchy](https://omarchy.org), from [DHH](https://x.com/dhh), is all the rage right now, and for good reason. I might take a look at it in the future, but I already had this Pop!_OS box and put it to use.

## The short version

- The Linux box runs a **[Rex server](https://www.superlogical.com/rex/docs/linux/server-modes)** as a background service. It starts at boot.
- It runs as its own user, called `myagents`, who has no admin rights and can't open my files.
- Each agent gets a pane, and each pane keeps going when I disconnect.[^work]
- From my Mac, I connect over SSH and see the panes as they are right now.

[^names]: `hopper-368` and `hopper-369` are GitHub issue numbers. A conductor is the session that ships finished work, in groups, like cars on a train.
[^work]: In the 16 days before its last restart, everything in those panes used about 31 days of processor time and peaked at 56.5 GB of memory. The box has 16 threads and 60 GB.

## Two halves: the server and the viewer

Most terminals are one program. Close the window and what's inside goes with it.

[Rex](https://www.superlogical.com/rex/docs/installation) splits that in two. The **server** owns the panes and whatever runs in them. The **app** draws them on a screen. The two don't have to be on the same computer.

If you've used `tmux` over SSH, the idea will feel familiar: detach, go home, attach again. What Rex adds for me is that the remote panes sit in the same app as my local ones, and that my tools can address every pane by its ID. I wrote about that in [Part 1](/posts/exploring-rex-part-1-addressable-panes/).

## Setting it up

### 1. Give the agents their own user

On the Linux box, from my own account:

```bash
sudo adduser myagents
```

That's an ordinary user.[^user] I didn't add it to `sudo` or `docker`. The `docker` group matters as much as `sudo` does: anyone in it can get root on the machine.

Then I put my Mac's public SSH key in that user's `~/.ssh/authorized_keys`, so I can connect as `myagents`.

[^user]: Call this user whatever you want, but sandbox it accordingly. `myagents` isn't the name I use.

### 2. Pick a server mode

Rex has [three ways to run a server](https://www.superlogical.com/rex/docs/linux/server-modes) on Linux:

| Mode | Runs as | Good for |
|---|---|---|
| **Personal** (mine) | One ordinary account | One person, no root needed |
| Shared | A system account named `rex` | A few people who trust each other with one account |
| Login | Root, then each person's own account | Several people, each as themselves |

I run a **personal server** under the `myagents` account. I'm the only one connecting, and I don't want root anywhere near this. The other two modes would mean a system service, and nobody else needs in.

It only listens on a local socket, so there's no Rex port open on my network. The way in is SSH.[^remote]

[^remote]: Rex has [other ways to connect](https://www.superlogical.com/rex/docs/linux/remote-access), including Tailscale. I already had SSH keys set up, so I stayed with those.

### 3. Install it, and have it start at boot

Logged in as `myagents`, with [Rex installed](https://www.superlogical.com/rex/docs/linux/installation):

```bash
rex server install    # the server, and starting at boot
rex skill setup       # the hook that lets Claude Code come back
```

I don't write any `systemd` files myself. The first command does two things:

- It turns on `rex.socket`, a **user service** that belongs to `myagents` and not to the system. `systemd` listens from boot, starts the server on the first connection, and restarts it if it crashes.
- It turns on **lingering**. Normally Linux stops a user's programs soon after they log out. Lingering keeps them running, and starts that user's services at boot with nobody logged in.

To check all of it:

```console
$ systemctl --user is-enabled rex.socket
enabled
$ systemctl --user is-active rex.service
active
$ loginctl show-user myagents -p Linger
Linger=yes
```

If you want the server itself up at boot, before anything connects, enable the service too:

```bash
systemctl --user enable rex.service
```

I haven't needed that. A timer on my machine talks to Rex every five minutes, so something always connects first. After the last restart, the server was up 39 seconds after the machine was.

### 4. Connect from the Mac

```bash
rex hosts add devbox ssh://myagents@devbox   # save the box as a host
rex -S devbox session ls                     # list what's running there
```

`devbox` stands for your machine's name. The saved host also shows up in the Rex app, so opening a pane over there feels the same as opening one here.

### 5. One session per task

Each piece of work gets its own checkout of the code and its own session. I start them with [rex-pair](https://github.com/holtonma/rex-pair#rex-pair), a small tool I built for this:

```bash
rex-pair open ~/git/hopper --name hopper-map
```

That opens Claude Code on the left and a reviewer on the right. A second model has to approve the plan before any code gets written.

![A Rex window with two panes, connected to the Linux box. On the left, Claude Code has just written a 272-line file called up.go. On the right, the reviewer's notes end with "No new issues found" and "VERDICT: SHIP".](/images/rex-server-agent-and-reviewer.png)
*One task, seen from my Mac. Claude Code writes the code on the left. On the right, a different model has just approved its plan.*

## What the separate user stops, and what it doesn't

I let the agents run commands without asking me about each one. So I want to know what happens on the day one of them runs the wrong command.

Here's what the machine says when `myagents` tries to go where it shouldn't:

```console
$ sudo -n true
sudo: a password is required

$ ls /home/mark
ls: cannot open directory '/home/mark': Permission denied

$ docker ps
permission denied while trying to connect to the docker API
```

That's a real wall, but a low one. This is a separate user, not a separate machine.

| It stops an agent from | It doesn't stop an agent from |
|---|---|
| Reading or deleting my files | Deleting its own files |
| Changing the system or installing system packages | Using the internet |
| Controlling my containers | Reaching other things on my home network |
| Using the logins in my account | Using the logins I gave it |

The right-hand column is the one to plan for:

- **Keep production secrets off that user.** What isn't there can't leak.
- **Give it the smallest login that works.** This is where I have work left. The agents use a GitHub login that could do more than they need. What holds them back today is a set of rules and a hook: merging and deploying go through [Hopper](https://github.com/holtonma/hopper), which checks the reviews and the tests first. A hook is a guardrail. A narrower login would be a wall.
- **Push often.** Anything pushed survives a deleted folder.

Rex doesn't claim to be a sandbox either. The service file it installs says so in a comment: "Your account is the security boundary." If you run code you don't trust, use a virtual machine.

## The day the Wi-Fi died

On December 29, after 16 days without a restart, the box dropped off my network. I plugged in a monitor. The machine was fine. Its Wi-Fi chip had crashed.[^chip]

![A photo of the machine's own terminal. In a list of network devices, the two Wi-Fi rows say "disconnected" in red, both Ethernet ports say "unavailable", and the last line reads "ping: connect: Network is unreachable".](/images/rex-server-wifi-down.jpg)
*The Wi-Fi is down, and both cable ports are empty.*

**The panes were still running.** But nothing in them could reach the internet, so every agent had stalled on the same error. A pane that outlives your laptop still needs a network.

**It kept asking for my Wi-Fi password.** The password was right. A restart didn't help. Shutting down, pulling the power cable and waiting did.

**After the restart, the sessions were back, but empty.** Every session had its name and its folder. The agents in them were gone. I took that for a limit of Rex. It was a step I'd missed.

Rex [can bring Claude Code back](https://www.superlogical.com/rex/docs/features/session-restore#claude-code) in the same pane and the same conversation. It needs a small hook, which one command installs, as the user the agents run as:

```bash
rex skill setup
```

I'd done that on my Mac and never on the Linux box. So I did it the slow way, and reopened the saved conversation by hand:

```bash
claude --resume <session-id>
```

**Then GitHub refused to let me in.** This one surprised me. The GitHub login was stored in the `myagents` user's keyring, and a keyring stays locked until its owner signs in with a password. After a restart, nobody had. "Starts at boot" was true for the terminals. It wasn't true for the logins.[^ghstatus]

We lost about an hour and a half, and no finished work, because the finished work had already been pushed.

[^chip]: A MediaTek MT7922. Its firmware stopped answering, and the driver kept trying to reload it. [Others have hit the same messages](https://community.frame.work/t/responded-yet-more-mediatek-issues-on-amd-linux/50039). I've turned off its power saving, and I'll see if that helps.
[^ghstatus]: `gh auth status` said the login had failed, but still reported success to my script (gh 2.45). `gh api user` is the honest test.

## What I'd also share before you copy this

- **Use a network cable.** I run a server on Wi-Fi for a few reasons in this case, but it would be better if it was wired in via Ethernet.
- **Restart it on purpose, once, while you're standing next to it.** Then see what really comes back. I found out the slow way.
- **Make the machine bring its own work back.** Run `rex skill setup` on day one, so Rex can reopen the conversations. Reopening isn't the same as carrying on, though: someone still has to tell each agent what happened, and check that its logins work. [I'm building that part now](https://github.com/holtonma/hopper/issues/369).
- **Rex holds 64 sessions by default.** I've hit that limit. `--max-sessions` changes it, but closing finished ones is better.

## Do you need this?

If you run one agent at a time, no. Your laptop is fine.

It started to pay off for me when I had several going at once, and when tasks ran longer than I wanted to keep a lid open. Moving the work to another machine gave me my laptop back, and giving the agents their own user means a bad command has less to break.

![A line chart of my GitHub contributions in 2026, added up. It climbs slowly to about 1,100 by late November, then turns sharply upward. A marker on the steep part reads "Saturday, Dec 12: The agents move to their own machine". The line ends at 6,796 on December 28.](/images/rex-server-github-total.png)
*From about 106 contributions a day in early December to about 246 a day after the move.[^count]*

The line had already started to bend in the two weeks before, as I built rex-pair and Hopper on my Mac. The new machine isn't the whole reason it went up. It's what let it keep going, because the work no longer stopped when I closed the lid.

It's also a count, not a measure of value. It shows how much is moving through. What matters is what comes out the other side. Over the break, my agents were able to ship [an iOS app and an Android app](https://eyeonmajors.com/apps).

The agents work "over there". I conduct from my laptop when they need me.

[^count]: December 1 to 11, against December 13 to 28. GitHub counts commits, pull requests, reviews and issues. Agents wrote most of that code, under my account.
