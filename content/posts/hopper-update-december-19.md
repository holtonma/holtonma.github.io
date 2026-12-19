---
title: "Hopper Update: Three Changes, and What Got Stuck Overnight"
description: "What shipped in Hopper thru December 19, 2026, what it does and doesn't speed up yet, what went wrong in an overnight run, and where the project stands."
tags: ["Hopper", "rex-pair", "Claude Code", "AI Agents", "Release Trains", "Developer Tools"]
categories: ["ai-engineering"]
ShowToc: true
TocOpen: false
date: 2026-12-19T09:10:00-05:00
author: "Mark Holton"
share_text: "Hopper is a queue of GitHub issues that feeds coding agents. It also runs release trains: pull requests that run CI and carry finished work to production together.\n\nOne app's deploy went from 16 minutes to 4."
draft: false
cover:
    image: "/images/hopper-update-december-19-hero.jpg"
    alt: "A dark factory at night. In the middle, a large metal hopper, cut open, is full of glowing grain and paper cards. A small robot in a hard hat and headlamp uses a tool to free a card stuck in the chute, and grain pours into a rail car with a green check. Two more cars with green checks wait behind a steam engine, which is leaving through an archway toward fields at sunrise. In the background, a foreman in glasses and an orange safety vest checks a clipboard beside two terminal windows joined by a glass tube: one shows a robot drafting a blueprint, the other a robot in goggles giving a thumbs up."
    caption: "It all shipped by morning, after a few cards needed a nudge."
---

![A dark factory at night. In the middle, a large metal hopper, cut open, is full of glowing grain and paper cards. A small robot in a hard hat and headlamp uses a tool to free a card stuck in the chute, and grain pours into a rail car with a green check. Two more cars with green checks wait behind a steam engine, which is leaving through an archway toward fields at sunrise. In the background, a foreman in glasses and an orange safety vest checks a clipboard beside two terminal windows joined by a glass tube: one shows a robot drafting a blueprint, the other a robot in goggles giving a thumbs up.](/images/hopper-update-december-19-hero.jpg)
*It all shipped by morning, after a few cards needed a nudge.*

[Hopper](https://github.com/holtonma/hopper) is a queue of GitHub issues that feeds my coding agents. It also runs release trains: pull requests that carry finished work to production together. Three changes shipped on December 19. This post covers what they do, what they don't do yet, and what went wrong on the way.

> **New to Hopper?** Start with [the diagram of the whole loop](/posts/what-i-shipped-last-month/#the-loop-that-made-it-possible), from an idea to production. In short: a *car* is one finished pull request, and a *train* carries one or more of them.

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
*The train's files were identical to the pull request's, which had already passed every check. Hopper still spent about 6 minutes on its own tests and 20 minutes waiting for GitHub's: 26 minutes of a 30-minute train. Trimmed from `hopper events` (times are UTC).*

That's the reason for this change. Hopper now checks whether the train is really just that one pull request. It can reuse the earlier test results when all three of these are true:

- The train carries only one pull request.
- The train's files exactly match that pull request's files.
- The pull request was already up to date with main when it was tested.

It records what it skipped and why. The reviews, the deploy and the checks after the deploy all still run.

When it reuses them, `hopper events` says so. This is the format, with made-up names and times, wrapped to fit (it's one line in the log):

```text
14:02:11Z  reused  you/app  you/app#41
  train 20261220-1 skipped its tests;
  reused the car's checks:
  same tree as you/app#40 at 1a2b3c4
```

The train's report gets a matching "Not tested again" line.

### Skipped checks can count as passing

Some jobs only matter for some changes. A phone app build doesn't need to run when no app files changed, and often those test runs are the longest. Hopper dutifully required every listed check to run and pass, so a job that skipped itself kept the work off the train.

A repo can now list those checks under `ci.optional_when_skipped`. A listed check that skips itself counts as passing. One that failed, was cancelled or never started still blocks.

![A railroad track at night. A yellow rail car full of grain, marked with a green check, has passed through two small lit archways that each show a green check. It rolls straight past a side track leading to a dark phone factory, where a chain hangs across the entrance and a robot in a hard hat sleeps in a chair. A second robot at the track switch waves the car on toward an archway glowing with sunrise.](/images/hopper-update-skipped-checks.jpg)
*No app files changed, so the phone build sleeps and the car rolls on.*

### Review follow-ups

The most useful of the five closes a gap in a safety check.

Database migrations are often routine, but they change the schema, so they need some care. Dropping a column loses data that rolling back a deploy won't restore, and renaming one can break the running app. So each repo gives Hopper a list of risky words, such as `drop` and `remove_column`. If a new migration contains one, no train will carry it. It waits for me to review and merge it myself.

Also, a review found a gap in how that check handled file names. If a migration's name had a space, a quote or an accented character, as in `2_café.rb`, Hopper never searched it and didn't say so. A risky one could have ridden a train to production. None of my migrations has a name like that, so it never happened here. Hopper now searches those files too.

## Where it saves time, and where it doesn't yet

The idea pays off wherever I can use it: don't run the same checks twice on identical code.

**It already works in my app's deploys.** The app's own deploy script now does the same comparison. It used to run every check again after a merge. Now, if the release pull request was tested on exactly the same files, those results count. Across the 45 train deploys before the change, the median was 16 minutes. The first one after it took 4.

![Cartoon bar chart titled Time to deploy one train. Before: 16 minutes, the median of 45 deploys. After: 4 minutes, the first deploy. The bars are filled with grain and stand on a railroad track, and a robot in a hard hat waves beside the shorter one.](/images/hopper-update-deploy-before-after.jpg)
*Same app, same checks. The difference is not running them twice.*

That compounds. My app shipped 58 trains in nine days. Saving about 12 minutes on each would have come to more than 11 hours of waiting on checks that had already passed. The wait was also growing with the test suite, from about 10 minutes to 18 in a week. Now finished work reaches production sooner, and my runners are free for the next pull request instead of testing the same code again.

![Cartoon bar chart titled The wait kept growing, showing typical minutes per deploy by day. December 12: 10. December 13: 14. December 14: 16. December 15: 16.5. December 16: 17. December 17: 18. After the change, December 19: 4, from one deploy.](/images/hopper-update-deploy-by-day.jpg)
*Median minutes per train deploy, by day. No trains deployed on December 18.*

**Hopper's own trains don't save anything yet,** in either repo, for two reasons:

- **GitHub requires checks on main.** It counts them per commit, and a train ends in a new commit, so GitHub wants them run again, even when the code is identical. Getting around that would mean bypassing a protection I want to keep.
- **Skipping the train's own tests is opt-in.** A repo first has to list its setup steps separately from its tests. Neither of mine does that yet.

That's why the train in the log above still tested everything twice, even though it ran after the change shipped.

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
