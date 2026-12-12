---
title: "Conductor: How I Stopped Being a Meat Proxy"
description: "How finished pull requests from my agent lanes ship in release trains: AI review of plans, diffs and whole trains, guardrails that grow, automatic rollback, and what still needs me."
tags: ["Hopper", "rex-pair", "Release Trains", "Claude Code", "AI Agents", "Continuous Delivery"]
categories: ["ai-engineering", "hands-on-guide"]
ShowToc: true
TocOpen: false
date: 2026-12-12T01:00:00-05:00
author: "Mark Holton"
draft: true
# TODO(Mark): cover image and alt text.
---

<!-- DRAFT NOTES (delete before publishing)
- Post 4 of 5. Checked against holtonma/hopper main (c17fc96) and holtonma/rex-pair main (f3b8a4c), Dec 11 2026.
- The "A real night" section is a placeholder until Mark approves the text about his private app.
- Guardrails are described by kind only. No real path lists from any private repo.
-->

In [Exploring Rex (Part 1)](/posts/exploring-rex-part-1-addressable-panes/) I stopped being a human clipboard between two AI models. rex-pair took that job: Claude plans, a second model reviews, and a hook won't let Claude act until the reviewer says `SHIP`.

That fixed one clipboard and exposed the next one. Once lanes were turning out reviewed pull requests, I became the **meat proxy** between those pull requests and production. I read the reviews, merged, waited for CI, deployed, opened the site to check it, and did it again for the next PR. None of that needed my judgment most of the time. It needed my hands.

<!-- TODO(Mark): check this matches how the meat-proxy job felt to you. It's my reading of your notes; add a line of your own. -->

The conductor is how I handed that job back. This post covers what it does, the guardrails that let it run almost autonomously, a real night that didn't go perfectly, and what still needs me.

## The cast

It helps to name the parts, because each one has exactly one job:

| Part | Its job | Never does |
|---|---|---|
| **Me** | Triage ideas into the hopper, set the order, answer parked questions, own the rules | Copy text between agents, or babysit a deploy |
| **The hopper** | The queue of GitHub issues across my repos ([post 3](/posts/using-hopper-by-hand-and-with-agents/)) | Decide anything on its own |
| **Lanes** | rex-pair sessions that take the next ready item, plan it, get the plan and the diff reviewed, and open a PR | Merge, push to main or deploy |
| **The conductor** | One session per repo that assembles finished PRs into a train, has the train reviewed, and ships it | Edit code or resolve a conflict |
| **The desk** | One session that pushes events to my phone and records my answers | Change code, trains or settings |

The railway words are deliberate. A finished PR is a **car**. Cars wait at the **platform** until they're ready. A **train** is a few cars merged together on a release branch, tested as one, then merged and deployed. A car that has a problem is **bumped** back to its lane.

```mermaid
flowchart LR
    M[Me: triage ideas] --> H[(Hopper:<br/>GitHub issues)]
    H --> L1[Lane 1:<br/>rex-pair session]
    H --> L2[Lane 2:<br/>rex-pair session]
    L1 --> P[Platform:<br/>reviewed PRs = cars]
    L2 --> P
    P --> C[Conductor:<br/>assemble, review, depart]
    C --> PROD[Production]
    C -- bump --> H
    C -. events .-> D[Desk: my phone]
    D -. my answers .-> H
```

## Review at every step

The whole thing rests on review by a second model with its own context, the same idea as Part 1, applied at more points:

1. **The plan.** A lane's plan goes to the reviewer, and a hook blocks the lane from leaving plan mode until the reviewer says `SHIP` for that exact plan text. Unattended, there is no "four rounds and I'll approve it myself" escape: it needs a real `SHIP`.
2. **The diff.** After building, the lane has the reviewer audit the actual changes against the approved plan, at the PR's exact head commit.
3. **The train.** The conductor writes a plan for the train, a description of the cars together, and has rex-pair review it, then audit the release branch as a whole. This round catches what single-PR reviews can't: two cars that each look fine but overlap.
4. **The tests and CI**, run on the combination, not on each PR alone.
5. **Production itself.** After the deploy, the train checks that the live site reports the new commit and that its health and key pages answer.

A car only counts as **ready** when hopper can see all of this for itself. `hopper train check` reads rex-pair's own review records (plan `SHIP`, diff audit `SHIP` of the PR's exact head, a plan unchanged since its review, an audit that covered the whole branch), plus green required checks, a clean merge, and no exclusions. Nobody, including the lane, gets to say "trust me, it was reviewed".

## How a train departs

The conductor loops on one question, `hopper train next`, and does what it says: assemble, review, depart, wait, or stop.

`hopper train assemble` merges the ready cars onto the default branch in a release worktree, one merge commit each. A car that conflicts is bumped. Then it runs the tests; if they fail, the last car merged is bumped and the rest rebuilt. Then it pushes a release branch and opens its PR.

`hopper train depart` is the only thing that merges or deploys. It is a plain bash process that resumes where it stopped:

1. **Gate:** the departure checks pass, every car is still ready at the same commit, and today's budget isn't spent.
2. **Review:** the train's rex-pair records show a plan `SHIP` and a clean diff audit of the release branch.
3. **CI:** the release PR's required checks are green.
4. **Gate again**, then **merge**, only if the default branch hasn't moved.
5. **Deploy.**
6. **Verify:** the version URL shows the merge commit, and the health URL and pages answer.
7. **Finish:** each car's item is marked shipped, branches are cleaned up, and a `shipped` event goes to the desk.

If the deploy or the verify fails, depart doesn't wait for me. It stops departures for that repo, deploys the commit before the train, checks that production is back on it, merges a revert PR once its CI is green, and sends the cars back to their lanes with a `Train revert:` comment. Only I can restart departures, with `hopper train start`.

## Guardrails that grow

"Almost autonomously" only works if the agents can't quietly widen their own permissions. The guardrails come in layers, and I keep adding to them.

**The rules live on the default branch.** Each repo commits a `.hopper/conductor.json`, and hopper reads it from GitHub at the default branch, never from a working copy. So a car can't change the rules it is judged by.

**Some paths are always off limits to a train.** No car may touch `.hopper/`, `.claude/`, `.github/workflows/` or `CODEOWNERS`. A car can't loosen its own rules, hooks or CI. Those changes come to me.

**Each repo adds its own exclusions.** A car that touches an excluded area parks at the platform for me, instead of riding a train. In my repos the exclusions are kinds of change I want to see myself:

- database migrations;
- sign-in and account code;
- code that sends email or push notifications to users.

For migrations, hopper can be narrower than "all of them": it parks a new migration only when its added lines drop, rename or change a column, and always parks an edit to an existing one. A label (`needs-owner`) or a text marker in a PR or issue body parks a car too.

**A guard hook stops shortcuts.** `hopper train guard` is a Claude Code hook. While a repo is enabled, nothing in any session may merge into it, push to its default branch or run its deploy, except `hopper train depart` run on its own. Sessions also can't write hopper's train state or rex-pair's review records.

The guard has an honest limit: it reads command text. It stops mistakes and casual workarounds, not a session set on getting around it. **Branch protection on the default branch is the backstop**, and the agents are told to follow the rule, not to test the hook.

**Time and volume limits.** Each repo has deploy windows, blackout dates, a cap on trains per day, and a kill switch: `hopper train stop` works from any session, and only I can start it again.

<!-- TODO(Mark): one or two real examples of a guardrail you added after a surprise, described by kind only. -->

## A real example you can read: hopper ships itself

hopper's own repo runs on trains, and its settings are public. Its deploy publishes a small GitHub Pages site whose `/version` names the live commit, so every train can prove it landed:

```json
{
  "lanes":  {"count": 1, "reviewer": "agy", "fallback": ["codex"]},
  "trains": {"cars_per_train": 3, "every_hours": 1, "per_day": 10, "review": true},
  "deploy": {
    "on_merge": "pages.yml",
    "verify": {
      "version_url": "https://holtonma.github.io/hopper/version",
      "health_url": "https://holtonma.github.io/hopper/health"
    }
  },
  "exclusions": {
    "paths": ["plugin/hooks/*", "plugin/bin/hopper-guard", "lib/hopper/guard.sh"],
    "labels": ["needs-owner"]
  }
}
```

(Trimmed; the [full file](https://github.com/holtonma/hopper/blob/main/.hopper/conductor.json) also has windows, tests and CI checks.) Note the exclusions: the code for the guard itself can't ship on a train. I merge those changes by hand.

## A real night

<!-- PLACEHOLDER: waiting on Mark's approval of the text about his private app. Nothing about it goes here until he says so. -->

## The desk, and my phone

One `/hopper:desk` session watches every repo. It waits on hopper's events log and pushes each event to my phone: a parked item, a shipped train, a bump, a revert, a stop. When I answer a parked item from my phone, the desk records it on the issue as an `Owner answer:` and puts the item back in the queue, so the next lane that takes it reads my answer.

A conductor's status line shows the state of its repo at a glance:

```text
trains o/app: 3 ready · next 14:00 · last ✓ 11:02 · 2/10 today · lanes 1.8/h
```

Lanes, conductors and the desk share one plan's usage limits. `hopper wake` watches their Rex panes, and when one stops at a limit, it sends `continue` after the reset, so a night of trains doesn't end at the first limit.

The desk tells me about one event at a time. The next step is seeing the whole railway at once. I've sketched **Hopper Map**: a read-only transit map with one line per repo, trains moving station to station from the hopper to production, bumped cars rolling back, and parked cars on a siding. That's the next post.

<!-- TODO(Mark): a screenshot of the Hopper Map sketch (it uses made-up repos and sample data). -->

## What still needs me

This is almost autonomous, not autonomous. These stay mine:

- **Triage.** I keep feeding the hopper with ideas, with agents helping me sort them. What gets built, and in what order, is my call.
- **Parked questions.** A lane that isn't sure parks the item with its question and a recommended answer. It waits for me.
- **Excluded changes.** Risky migrations, sign-in code, emails to users, and anything that changes the rules, the hooks or CI.
- **Restarts.** After a revert or a stop, I look first, then run `hopper train start`.
- **Enabling a repo**, and the settings file itself.

## Tradeoffs and limits

- **The guard reads text.** It is a seatbelt, not a vault. Branch protection is the real backstop.
- **It runs on one machine.** Lane locks and train state are per machine, and that machine has to stay awake and online during a deploy.
- **Review costs usage.** Every plan, diff and train gets a second model's attention. That's the point, and it's also why `hopper wake` exists.
- **It's tied to my tools:** GitHub, Claude Code, rex-pair and Rex (macOS-only). The ideas, review at every step, rules on the default branch, automatic rollback, and a short list of things only a person does, carry over to any stack.

## Takeaways

- If you're the person moving work between agents and production, you're the bottleneck. Name that job, then hand it off one step at a time.
- Review at every step, and let the system check the review records itself instead of trusting a claim.
- Keep the rules where the agents can't edit them, and add a rule every time something surprises you.
- Make failure boring: stop, roll back, revert, send the work back, and tell a person.
