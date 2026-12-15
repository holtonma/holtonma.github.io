---
title: "What I Shipped Last Month, Once My Agents Could Review Each Other"
description: "Thirty days after turning on rex-pair and building Hopper: 455 merged pull requests across four repos, 85 release trains, and what each project is and why I'm building it."
tags: ["rex-pair", "Hopper", "Claude Code", "AI Agents", "Release Trains", "Developer Tools"]
categories: ["ai-engineering"]
ShowToc: true
TocOpen: false
date: 2026-12-15T15:00:00-05:00
author: "Mark Holton"
draft: true
cover:
    image: "/images/shipped-last-month-hero.jpg"
    alt: "A factory production line. On the left, grain falls into a farm hopper, and grain and paper cards pour down its chute into a rail car. In the middle, two terminal windows joined by a glass tube carrying a locked folder: in one, a robot in a hard hat drafts a blueprint; in the other, a robot in goggles holds a green check stamp and gives a thumbs up. On the right, a man in an orange safety vest with a clipboard stands beside a train of grain cars marked with green checks, as its engine steams out through an archway toward farm fields at sunrise."
    caption: "Ideas go in the hopper, one agent drafts, another reviews, and the train carries the finished work to production."
---

<!-- DRAFT NOTES (delete before publishing)
- Numbers come from GitHub search on Dec 15, 2026, for Nov 15 to Dec 15, 2026 (dates in UTC):
  merged PRs, commits on the default branch, issues opened and closed. Re-run them on the day you publish.
- EyeOnMajors (holtonma/golfmajors) and Notify are private repos. They're described here by what they
  do, with no code, file paths or guardrail lists. Mark: check every line in those two sections.
- The Hopper series drafts (Why I built Hopper, Using Hopper, Conductor, Hopper Map) are on the branch
  claude/project-thread-yg6mb6 and aren't published yet. Links to them below are marked TODO.
- Every "Screenshot placeholder" block is for an image only Mark can take. Suggested file names are under /images/.
-->

![A factory production line. On the left, grain falls into a farm hopper, and grain and paper cards pour down its chute into a rail car. In the middle, two terminal windows joined by a glass tube carrying a locked folder: in one, a robot in a hard hat drafts a blueprint; in the other, a robot in goggles holds a green check stamp and gives a thumbs up. On the right, a man in an orange safety vest with a clipboard stands beside a train of grain cars marked with green checks, as its engine steams out through an archway toward farm fields at sunrise.](/images/shipped-last-month-hero.jpg)
*Ideas go in the hopper, one agent drafts, another reviews, and the train carries the finished work to production.*

## Preface

This time is more productive than ever. Once good guardrails are in place, being able to run loops with my agents, with adversarial reviews of plans and of diffs, unlocks the ability for me to ship continuously, and in many ways unattended, from the issues I create in my spare time.

That's the whole post in one sentence. The rest is the work behind it: what each repo is, why I'm building them, and what shipped in the last month. I also [posted about it on X](https://x.com/MarkHolton/status/2132825944289145075).

<!-- TODO(Mark): if you'd like the post embedded rather than linked, Hugo has an x shortcode:
{{</* x user="MarkHolton" id="2132825944289145075" */>}}
It fetches from X at build time, so a plain link is the safer default. -->

## The month in numbers

| Repo | What it is | Merged PRs | Commits | Issues opened | Issues closed |
|---|---|---:|---:|---:|---:|
| [EyeOnMajors](https://eyeonmajors.com) | Free fantasy golf app for the four majors (web, iPhone, Android) | 269 | 1,162 | 261 | 179 |
| [Hopper](https://github.com/holtonma/hopper) | A queue of GitHub issues that feeds my agents, plus release trains | 134 | 523 | 106 | 84 |
| [rex-pair](https://github.com/holtonma/rex-pair) | A second agent reviews Claude Code's plan and diff | 26 | 76 | 27 | 18 |
| Notify | A self-hosted email and push engine in Rust | 26 | 114 | 73 | 31 |
| **Total** | | **455** | **1,875** | **467** | **312** |

Two caveats:

- **85 of those pull requests are release trains** (43 in Hopper, 42 in EyeOnMajors). A train is a PR that carries several finished PRs to production together, so the count of actual changes is closer to 370.
- **The agents wrote most of the code, inside guardrails I built.** EyeOnMajors already had guardrails, and I kept adding to them throughout: my own local GitHub Actions runners, and CI that runs tests, linting and security scans and builds the images, all the normal stuff. Beyond that, my job was the issues, the answers to the agents' questions, and the merge button when something needed a person. So "commits" measures throughput, not effort.

<p>
<img src="/images/shipped-last-month-ci.png" alt="A GitHub Actions run of EyeOnMajors' CI workflow. After a scope job, lint, scan_ruby, secrets_and_sast, scan_js, lint_js, deploy_script and image have passed, most in under 30 seconds. The test job is still running at 4 minutes 26 seconds. The changelog and brakeman_latest jobs were skipped." width="646" style="display:block;margin:0 auto">
<em>CI for EyeOnMajors, on my own runners. Nothing ships until it's green.</em>
</p>

The shape of the month matters more than the total. rex-pair went live on December 3 and Hopper on December 4. In the two and a half weeks before that, these repos merged 4 pull requests between them. After release trains landed on December 11, they averaged about 80 merged PRs a day from December 12 to 15.

> **Screenshot placeholder: GitHub contribution graph.** The year view on my GitHub profile, cropped to show November and December 2026.
> File: `/images/shipped-last-month-github-contributions.png`
> Alt text: "GitHub contribution graph for November and December 2026." <!-- TODO(Mark): describe what the graph shows once you have it. -->

My personal projects used to be limited to nights and weekends, when I had time to work on them. Since I created rex-pair and Hopper, my dev box, which I connect to over SSH from my laptop, runs nearly continuously and autonomously, even while I sleep. I feed it GitHub issues. It plans, reviews, updates, reviews again, and ships to production.

You can see the shift around Thanksgiving, when I started this. The agents aren't waiting on me for every step anymore: they plan, review and check each other's work, and come to me when there's a decision only I can make. I answer those in my spare time, and they pick it up from there.

<p>
<img src="/images/shipped-last-month-claude-usage.png" alt="Claude Code's Stats screen, with a heatmap of daily use from January to December. Use is scattered for most of the year, then turns into a solid block of the brightest color from late November into December. Below it: 18.3 billion total tokens, 586 sessions, 88 active days out of 358, a current streak of 24 days, and December 12 as the most active day." width="582" style="display:block;margin:0 auto">
<em>My personal account's Claude Code usage this year, from the Stats tab (type <code>/stats</code> in Claude Code). Most of the 18.3 billion tokens are cache reads.</em>
</p>

## The loop that made it possible

Every repo below runs the same loop. Here's the short version:

```mermaid
flowchart TD
    accTitle: The loop from an issue to production
    accDescr: Flowchart. An idea becomes a GitHub issue. Hopper queues it. A Claude Code lane takes the next ready issue and writes a plan; a reviewer agent in rex-pair reviews the plan until it says SHIP. Claude implements it, and the reviewer audits the diff. The pull request joins a release train, which merges, deploys and checks it, and rolls back if a check fails. Anything an agent can't decide goes to the Needs you list for me.
    I[Idea, as a GitHub issue] --> H[Hopper queue]
    H --> L[Lane: Claude Code plans]
    L --> R{"rex-pair<br/>reviewer:<br/>SHIP?"}
    R -- HOLD --> L
    R -- SHIP --> B[Build, then diff review]
    B --> T[Release train: merge, deploy, check]
    T -- check fails --> RB[Roll back, send the car back]
    L -. question only I can answer .-> N[Needs you]
```

1. **Ideas become issues.** When something comes up in a session, it becomes a GitHub issue in the right repo, so it outlives the session.
2. **Hopper orders them.** One GitHub Project holds the queue. An agent takes the next issue marked ready, and parks anything that needs me.
3. **rex-pair reviews the plan, then the diff.** A second model, with its own clean context, reviews Claude's plan until it says `SHIP`, and audits the changes after.
4. **The conductor ships.** Finished PRs ride a release train to production, and a failed check rolls the train back.

I wrote about how the review loop started in [Exploring Rex (Part 1)](/posts/exploring-rex-part-1-addressable-panes/). The Hopper side gets its own series. <!-- TODO(Mark): link "its own series" to /posts/why-i-built-hopper/ once that post is published. -->

![A Rex window split in two: on the left, Claude Code reports on test runs and starts the audit of its changes; on the right, a reviewer pane lists what it checked and what it didn't verify, and ends with VERDICT: SHIP.](/images/shipped-last-month-rex-pair-session.png)
*A rex-pair diff audit in Rex: Claude Code works on the left, and the reviewer on the right ends with `VERDICT: SHIP`.*

## rex-pair: a reviewer before Claude acts

**What it is.** [rex-pair](https://github.com/holtonma/rex-pair) is an open-source tool I put together to explore adversarial reviews in [Rex](https://www.superlogical.com/rex). I wanted a separate LLM, which could be Codex, Google's `agy` or another Claude Code session, to review two things with none of the first session's context: the plan, and then the diffs.

It opens a Rex session with two panes: Claude Code on the left and a read-only reviewer on the right. A hook won't let Claude leave plan mode until the reviewer says `SHIP` for that exact plan text, or after four rounds, or when I skip.

**Why I'm building it.** I started (as we all do) as the "human clipboard" between two models, copying plans out for a second opinion. The second opinion was worth it. The copying wasn't, so I automated it. A review by another LLM, with a clean context and specific goals, has caught a lot that I didn't, or never would have.

**What shipped this month:**

- **v0.1.0 (December 4).** The launcher, the gate, `wait` and `next`, `doctor`, and an install script.
- **More reviewers.** Codex, Claude, and Google's Antigravity CLI (`agy`), with a model and effort setting for each, and a fallback chain when one hits a usage limit.
- **A status line and a verdict banner**, so I can see at a glance which review is running and what it decided.
- **Greenlight mode** for unattended sessions, and a Markdown summary of a review's rounds to paste into a PR.
- **v0.2.0 (December 7).** Then release-train lanes on December 11: a session can take a lane, hand off, and wait out a usage limit.

## Hopper: the queue, and then the trains

**What it is.** I created Hopper because I wanted a formal place to feed my sessions. (It's open source, and you can [check it out here](https://github.com/holtonma/hopper).) It keeps my ideas as GitHub issues on one GitHub Project, in priority order, with a CLI and a Claude Code skill to drive it. "What's next?" in any session starts from the top of the queue. I fold in things I want over time. Recently that includes a map to see what's being worked on across sessions, release trains that take finished work to production, a desk that pings my phone when something needs me, and a way to wake sessions back up after a usage limit.

**Why I'm building it.** Ideas kept disappearing when a Claude Code session ended. Once they were issues, the next problem was telling agents which issues they could take, and which ones were waiting on me.

**What shipped this month:**

- **Hopper v0.1 (December 4).** The CLI and the `/hopper` skill, built in an afternoon.
- **Release trains (December 11).** Lanes take issues and open PRs. The conductor assembles finished PRs into a train, merges, deploys, checks the live site and rolls back on failure. The owner's desk shows what needs me.
- **Trains that hold up at night.** Locks so two lanes can't claim the same item, surviving a Mac that sleeps during a deploy, resuming after usage limits (`hopper wake`), and a train never counting a check that couldn't run as "no problems".
- **Hopper Map.** A live, read-only transit map of every repo's queue, lanes and trains, served on my home network, with a layout for phones.
- **A move to Go.** The shell CLI is moving to Go one command group at a time, with the train guard rewritten on a real shell parser.

Hopper ships itself on its own trains: 43 of them this month, and two were rolled back. I count the rollbacks as the safety net working, not as failures.

![Hopper Map in a desktop browser, titled Conductor's desk: every line, one map. A box labeled Desk, you are here, sits in the center. Eight repos run out from it as colored transit lines, each starting at a hopper showing a count, crossing from my Mac through GitHub, and ending in production. The golfmajors line labels its stations Platform, Review, CI, Merge, Deploy and Verify. Counters at the top read 0 rolling, 1 car ready, 15 need you, 9 merged today.](/images/shipped-last-month-hopper-map-desk.png)
*Every repo gets a line to production. Each one is a transit line: issues drop in at the hopper, ride through review, CI and merge, and get off in production. I'm the desk in the middle, and the red numbers are what's waiting on me. Solid lines have release trains switched on; dashed ones have them off.*

The same map on my phone, zoomed in to one line:

<p>
<img src="/images/shipped-last-month-hopper-map.jpg" alt="Hopper Map on a phone: the hopper repo drawn as one orange transit line, running from a hopper marked 3 down through six stations, across areas labeled mark-macbookair-m3, GitHub and Production. Two dashed cars sit on a siding, with the label 2 need you. The end of the line is marked stopped, and the last train shipped on December 13." width="400" style="display:block;margin:0 auto">
<em>Hopper's own line, with three issues in the hopper, two waiting on me, and its trains stopped.</em>
</p>

## EyeOnMajors: the app the loop was built for

<!-- TODO(Mark): review this whole section. The repo is private; everything below is described from merged PR titles,
with no code or file names. Cut anything you'd rather not say in public. -->

**What it is.** [EyeOnMajors](https://eyeonmajors.com) is fantasy golf for golf's four men's majors. You pick six golfers, all six have to make the cut, and you play against your group. It runs on Rails, and now in iPhone and Android apps.

**Why I'm building it.** I started building this app on Rails way back in 2007, then stopped for a while. In the last few years I brought it back. It's where I enjoy the majors with friends and family, and it's also my testing ground: a place to explore techniques, learn and grow. Since creating rex-pair and Hopper, I've been unleashing all my ideas on it, even an iPhone and an Android app. And it has real users, real deploys and a real deadline: the Masters is in April.

**What shipped this month:**

- **The apps.** iPhone and Android apps on Hotwire Native, with native sign-in (Google, and Sign in with Apple on iPhone), push notifications, invite links that open the app, a launch screen, and one-command release builds. The store listings are drafted. See the [apps page](https://eyeonmajors.com/apps).
- **Pages for each major.** A [hub for the four majors](https://eyeonmajors.com/majors), a page per major with sourced facts, history pages with cut lines and winning scores, the EyeOnMajors Top 20, and [golfers in form](https://eyeonmajors.com/golfers/in-form).
- **Readable by AI assistants.** An `llms.txt`, a page for AI assistants, and a free, read-only majors MCP server at `/mcp`.
- **A public changelog** that drafts itself from what's live in production and posts to Bluesky. See the [changelog](https://eyeonmajors.com/changelog).
- **Onboarding and analytics.** A simpler group setup, an onboarding funnel report, and a Monday email with the week's numbers.
- **Release trains.** 42 trains this month, and four of them were reverted.

<p>
<img src="/images/shipped-last-month-eyeonmajors-app.jpg" alt="The EyeOnMajors app on an Android phone, showing the final 2026 Hero World Challenge leaderboard. Scottie Scheffler leads at 22 under par, followed by Cameron Young at 20 under, each golfer with an illustrated portrait. Tabs along the bottom read Groups, My Teams &amp; Stats, and Pro Leaderboard." width="360" style="display:block;margin:0 auto;border:1px solid var(--border)">
<em>The <a href="https://eyeonmajors.com/majors">EyeOnMajors</a> Android app, with the Pro Leaderboard from the 2026 Hero World Challenge.</em>
</p>

## Notify: email and push I can run myself

<!-- TODO(Mark): review this section. The repo is private; it's described by kind only. Remove it if Notify isn't public yet. -->

**What it is.** Notify is a self-hosted notification engine in Rust, for my [side hobby and learning efforts](https://norafoundry.dev) when I'm not at my [day job](/about/). One binary sends email through Amazon SES and push through Firebase Cloud Messaging, and adds a durable queue, one API, and an answer to "why didn't this notification arrive?"

**Why I'm building it.** My apps need to reach people reliably, and I want to own that path rather than rent it. I've had some of these ideas for years, and now, more than ever, I feel like I have the power to unlock them and bring them to life. So I want to explore them when I can.

**How it's planned.** Notify is where I'm trying spec-driven development with [OpenSpec](https://github.com/Fission-AI/OpenSpec). A big piece of work starts as a change in the repo: a proposal, a design, specs and a task list, all there for the agents to plan and build from. I tried it on EyeOnMajors too, but haven't adopted it there. I did borrow two habits from it: read the code before drafting (which is increasingly becoming "have an agent read the code before drafting"), and write WHEN/THEN scenarios for behavior users can see. I may still move it over, depending on how it goes in Notify.

**What shipped this month:** the repo started on December 5. By December 7 the local email engine (milestone 1) worked end to end: it accepts, queues, retries and recovers. Milestone 2, real sending through SES, is under way, with rate limits, quota holds and delivery events. Mutation tests run every night, and survivors get filed as issues.

## Behind the scenes

<!-- TODO(Mark): a sentence or two in your words about the machines. Keep host names and addresses out. -->

The lanes and trains run on my own machines, and CI runs on self-hosted runners in my home lab and on a MacBook Air.

> **Screenshot placeholder: the terminal.** A Rex window with several lanes running at once.
> File: `/images/shipped-last-month-terminal.png`
> Alt text: "A terminal with several panes, each a Claude Code lane working on a different issue."

![A Rex window with three monitoring panes on a home lab server. Top left, lane-top lists each Hopper lane with its issue, threads and memory; hopper-lane1 is using 10.4 threads. Top right, glances shows CPU at 97.1% and a list of CPU overload warnings. Along the bottom, htop shows all 16 threads busy, above a process list full of Hopper test runs.](/images/shipped-last-month-htop.png)
*The home lab box at work: `lane-top` (top left) shows what each Hopper lane is using, with glances beside it and htop below.*

## What changed for me

- **The bottleneck moved to ideas.** When agents can work through issues safely (adversarial plan reviews, adversarial code reviews, guardrails, test coverage), the slow part is no longer the coding. It's deciding what to build, and writing it down well.
- **Review is what makes speed safe.** A second model with a clean context catches what the first one talked itself into. A plan that has to pass review before any code is written is cheaper to fix.
- **Rollback is what makes merging safe.** I can let trains merge because a failed check rolls the train back. There were six reverts this month across the two repos that run trains.
- **The log became a feedback loop.** Hopper logs its actions as it goes. I can point agents at that log to see what went wrong or got stuck, and use it to improve Hopper itself.
- **Spare time adds up.** The issues come from my spare time, and the loop turns them into shipped work while I do other things. <!-- TODO(Mark): add when and where you write issues, in your words. -->

<p style="display:flex;flex-wrap:wrap;gap:12px;justify-content:center;align-items:flex-start">
<img src="/images/shipped-last-month-hopper-log-1.jpg" alt="Claude on a phone, summarizing two days of Hopper's log under the heading What slows the lanes, with counts it calls approximate. Stopped trains: about 15 hours in total. The fix: fewer false failures and one simple restart step. Trains called off before leaving: 43 of 89, mostly after the train's review found something." style="flex:1 1 280px;min-width:0;max-width:380px;margin:0">
<img src="/images/shipped-last-month-hopper-log-2.jpg" alt="The same summary, continued. The fix for called-off trains: catch problems in each item's own review. Lanes colliding: 43 items sent back for conflicts; don't give two lanes work on the same files. Questions: about 34 items parked; answer them while the item is being prepared. Failed tests: about 17 items sent back." style="flex:1 1 280px;min-width:0;max-width:380px;margin:0">
<em style="flex-basis:100%">I asked Claude what Hopper's log showed for the last two days. It came back with what slows the lanes, roughly how much, and how to fix it. Those fixes become issues, which get planned and worked, and that completes the feedback loop for continuous improvement.</em>
</p>

## Tradeoffs

- **It takes a little setup.** rex-pair needs Rex. I use Rex's Mac app as my terminal. For this work, it's my single Claude Code coordinator, but the agents don't have to run on the Mac: most of mine run on a Linux machine that I connect to from my laptop. Hopper needs a `gh` token with the `project` scope. The trains need a deploy you can check and a rollback you trust.
- **Usage limits are real.** A month like this uses a lot of model time. Much of what shipped in rex-pair and Hopper is about waiting out limits gracefully and falling back to another reviewer.
- **Volume isn't value.** 455 PRs says the loop works. It doesn't say every one was worth doing. My job is still choosing the issues, working through how each one should behave, writing the spec, and giving the agents enough clarity to plan and build.

## Links

- [rex-pair on GitHub](https://github.com/holtonma/rex-pair)
- [Hopper on GitHub](https://github.com/holtonma/hopper)
- [EyeOnMajors](https://eyeonmajors.com)
- [Exploring Rex (Part 1): Claude Code Plans, Codex Reviews, and I Stop Being the Clipboard](/posts/exploring-rex-part-1-addressable-panes/)
- [My post on X about this month](https://x.com/MarkHolton/status/2132825944289145075)
