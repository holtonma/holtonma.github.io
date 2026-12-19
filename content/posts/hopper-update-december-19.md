---
title: "Hopper Update: Three Changes, and What Got Stuck Overnight"
description: "What shipped in Hopper thru December 19, 2026, what it does and doesn't speed up yet, what went wrong in an overnight run, and where the project stands."
tags: ["Hopper", "rex-pair", "Claude Code", "AI Agents", "Release Trains", "Developer Tools"]
categories: ["ai-engineering"]
ShowToc: true
TocOpen: false
date: 2026-12-19T09:10:00-05:00
author: "Mark Holton"
draft: false
cover:
    image: "/images/hopper-update-december-19-hero.jpg"
    alt: "A dark factory at night. In the middle, a large metal hopper, cut open, is full of glowing grain and paper cards. A small robot in a hard hat and headlamp uses a tool to free a card stuck in the chute, and grain pours into a rail car with a green check. Two more cars with green checks wait behind a steam engine, which is leaving through an archway toward fields at sunrise. In the background, a foreman in glasses and an orange safety vest checks a clipboard beside two terminal windows joined by a glass tube: one shows a robot drafting a blueprint, the other a robot in goggles giving a thumbs up."
    caption: "It all shipped by morning, after a few cards needed a nudge."
---

![A dark factory at night. In the middle, a large metal hopper, cut open, is full of glowing grain and paper cards. A small robot in a hard hat and headlamp uses a tool to free a card stuck in the chute, and grain pours into a rail car with a green check. Two more cars with green checks wait behind a steam engine, which is leaving through an archway toward fields at sunrise. In the background, a foreman in glasses and an orange safety vest checks a clipboard beside two terminal windows joined by a glass tube: one shows a robot drafting a blueprint, the other a robot in goggles giving a thumbs up.](/images/hopper-update-december-19-hero.jpg)
*It all shipped by morning, after a few cards needed a nudge.*

[Hopper](https://github.com/holtonma/hopper) is a queue of GitHub issues that feeds my coding agents. It also runs release trains: pull requests that carry finished work to production together. Three changes shipped on December 19. This post covers what they do, what they don't do yet, and what went wrong on the way.

## What shipped

| Change | What it does |
|---|---|
| [One-car trains can reuse checks](https://github.com/holtonma/hopper/pull/332) | Skips testing the same code twice |
| [Skipped checks can count as passing](https://github.com/holtonma/hopper/pull/333) | Lets repos skip slow jobs that a change doesn't affect |
| [Review follow-ups](https://github.com/holtonma/hopper/pull/331) | Five small leftovers from earlier reviews |

### One-car trains can reuse checks

A train with one pull request on it often contains exactly the code that pull request already tested. Hopper tested it again anyway. Here's what that costs, from a real [one-car train](https://github.com/holtonma/hopper/pull/337) this morning:

```text
13:04:18Z  busy     train 20261219-2: testing holtonma/hopper#333
13:10:53Z  busy     train 20261219-2: assembling
13:13:12Z  stop     train 20261219-2 at ci
13:33:09Z  stop     train 20261219-2 at merge
13:34:04Z  shipped  train 20261219-2 shipped d15414c: holtonma/hopper#333
```
*The train's files were identical to the pull request's, which had already passed every check. Hopper still spent about 6 minutes on its own tests and 20 minutes waiting for GitHub's: 26 minutes of a 30-minute train. Trimmed from `hopper events`; times are UTC.*

That's the reason for this change. Hopper now compares the two. If the train has one car, the files are identical, and the car was built on the current main branch, Hopper can reuse the results. It records what it skipped and why. The reviews, the deploy and the checks after the deploy all still run.

When it reuses them, `hopper events` says so. This is the format, with made-up names and times, wrapped to fit (it's one line in the log):

```text
14:02:11Z  reused  you/app  you/app#41
  train 20261220-1 skipped its tests;
  reused the car's checks:
  same tree as you/app#40 at 1a2b3c4
```

The train's report gets a matching "Not tested again" line.

### Skipped checks can count as passing

Some jobs only matter for some changes. A phone app build doesn't need to run when no app files changed. But Hopper required every listed check to run and pass, so a job that skipped itself kept the work off the train.

A repo can now list those checks under `ci.optional_when_skipped`. A listed check that skips itself counts as passing. One that failed, was cancelled or never started still blocks.

### Review follow-ups

The most useful of the five: Hopper searches database migrations for forbidden words, and it now does that for file names with spaces, quotes or accented characters too.

## What it doesn't speed up yet

Reusing checks saves nothing in Hopper's own repo today, for two reasons:

- **GitHub requires checks on main there.** It counts them per commit, and a train ends in a new commit, so GitHub wants them run again. Getting around that would mean bypassing a protection I want to keep.
- **Skipping the train's own tests is opt-in.** A repo first has to list its setup steps separately from its tests. Hopper's repo hasn't done that yet.

That's why the train in the log above still tested everything twice, even though it ran after the change shipped.

So these two changes make faster trains possible. I don't have a measured saving to report yet.

## What happened overnight

The work ran unattended from 11 pm, with one agent working in Hopper's repo and one in an app's. Claude wrote the code, and a second Claude session reviewed each plan and each diff. The three Hopper changes went from started to ready in 14 to 17 minutes each.

Getting them shipped was less smooth:

- **Two changes touched the same files.** The third was left off the first train, had its conflict fixed and was reviewed again, and shipped on a second train in the morning.
- **A finished pull request was invisible.** It said "Part of" an issue instead of "Closes", so Hopper didn't see it as ready, and didn't say so either.
- **A check failed for a reason unrelated to the code.** A package update was stuck on one test machine. Nobody noticed for about 45 minutes.
- **A good fix was held.** The app's change updated a library with a security advisory. The reviewer found nothing wrong with it, but held it because undoing it would bring back the version that fails the security scan. Everything else for the app waited until I merged it by hand in the morning.

By 9 am, everything planned for the night had shipped in both repos.

I now keep a public [hiccup log](https://github.com/holtonma/hopper/issues/335): what happened, what it cost, and what to change. Anything that happens twice, or that could lose work, gets its own issue.

## Where Hopper stands

- **Daily use:** it feeds my agents and runs release trains for two repos, including its own.
- **Size:** 173 merged pull requests so far, 57 of them release trains.
- **Language:** it started as a shell script and is [moving to Go](https://github.com/holtonma/hopper/issues/56) one command at a time. Both are still in there. New code goes in Go.
- **Setup:** you clone the repo and run an install script. [Installing with Homebrew](https://github.com/holtonma/hopper/issues/324) is planned.
- **Who it suits:** it's built around how I work, with GitHub Projects and Claude Code. The trains also need a deploy you can check and a rollback you trust.

## What's next

1. Warn when a finished pull request won't be picked up by a train.
2. Send an alert when a check fails on work that's waiting for a train.
3. [Faster trains with several cars](https://github.com/holtonma/hopper/issues/334): a narrower train review, and full local tests only after a failure.

The first two come straight from the overnight run.
