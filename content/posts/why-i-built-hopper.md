---
title: "Why I Built Hopper"
description: "Ideas for agent work kept disappearing when a Claude Code session ended. GitHub issues were already a first-class home for them, so I built a small queue on top, and then a way to tell agents which issues were ready and which needed me."
tags: ["Hopper", "Claude Code", "GitHub Issues", "GitHub Projects", "AI Agents", "Developer Tools"]
categories: ["ai-engineering"]
ShowToc: true
TocOpen: false
date: 2026-12-12T00:45:00-05:00
author: "Mark Holton"
draft: true
# TODO(Mark): cover image and alt text.
---

<!-- DRAFT NOTES (delete before publishing)
- Post 2 of 5: rex-pair Part 2 -> this post -> Using Hopper -> Conductor -> Hopper Map.
- Built from Mark's own words (Dec 12): ideas lost in Claude session memory; GitHub issues as a
  first-class place; the skill simplified the mechanics; then handing issues to agents and knowing
  which were ready and which needed him. Tone: plain, no horror story.
- Questions 5, 7 and 8 answered by Mark on Dec 12; question 6 dropped. Only the cover image is left.
-->

If you work in Claude Code for any length of time, you know this one. You're hacking away on something, and an idea comes up: a bug you noticed on the way, a feature that would make this easier, a cleanup for later. You mention it to Claude, or Claude suggests it, and you both agree it's a good idea. Then the session ends, and the idea goes with it. You never see it again.

It happened to me often enough that I built something for it. This post is about the small tool I built so it stops happening, and how that tool grew into the way I hand work to agents.

## Where ideas go to disappear

A Claude Code session is a great place to think and a poor place to keep things. The context window is working memory, not a notebook. When I `/clear`, start a new session, or move to another repo, whatever we said in passing is gone unless someone wrote it down somewhere that lasts.

I used to keep them in a `docs/` folder inside the repo. You could also hop over to another tool, like Obsidian or Linear. I found I didn't like doing any of that. I'd rather keep the dialogue going with Claude, and let the mechanics take care of storing the ideas I'll come back to later.

I wanted three things from a fix:

1. **Somewhere that outlasts any session**, so an idea survives `/clear`, a new session or a new machine.
2. **Somewhere both I and Claude can read and write**, without copying text between them.
3. **Somewhere tied to the repo I'm working in**, next to the code the idea is about.

## GitHub issues were already the right place

I didn't need a new place. GitHub issues were already a first-class home for this kind of thing. They have a title, a body for the details, comments for the back-and-forth, labels, and links to the pull request that closes them. They live next to the code. Claude Code can already create and read them with `gh`.

So I started putting ideas there while I worked: whenever something came up in a session, it became an issue in the right repo. Nothing got lost.

That left one problem. A list of issues isn't a plan. I needed them in the order I wanted to do them, and I needed Claude to pick up the right one without me hunting for it.

## The repo I'm in, in my order

[Hopper](https://github.com/holtonma/hopper) works from the repo I'm in. Inside a checkout, `hopper list` and `hopper next` show that repo's issues, and say so. I can filter them by label or status, and the next one comes from the short list I chose first, then by priority.

Behind that is one GitHub Project that holds my hopper items, with a few fields: a priority (P0 to P3), a status, and a queue number for the short list I chose to do next. The board's own order breaks ties, so I can drag things around in the browser too. Because it's one Project, `--all` shows every repo's items at once when I want the bigger picture, but day to day I'm looking at the repo I'm working in.

Hopper itself is small: a CLI written in bash with `gh` and `jq`, and a Claude Code skill that drives the CLI in conversation. The first version went from an empty repo to a working queue in an afternoon on December 4, 2026.

The skill is what made it stick. I don't have to remember commands to use it. In any session I can say "what's next?", "show me the next five security items", or "park this, I'll answer later", and Claude does the bookkeeping. The skill has one rule that matters most: Claude changes the board only through `hopper` commands, so the queue means the same thing whether I'm typing or Claude is.

The more efficient your agents get at working through your issues, especially once you have good guardrails set up, the more the bottleneck moves. It's no longer the coding and the implementation. It's the ideas: the direction, and the planning and execution of product features.

## Then I wanted to hand issues to agents

Once ideas stopped getting lost, the next problem showed up. With [rex-pair](https://github.com/holtonma/rex-pair) reviewing Claude's plans and diffs (I wrote about how it started in [Exploring Rex (Part 1)](/posts/exploring-rex-part-1-addressable-panes/)), I could let a session work through issues on its own. But an agent that takes "the next issue" needs to know which issues it's allowed to take.

Some issues are ready: the goal is clear, the code is findable, and nothing is waiting on me. Others aren't: there's an open question only I can answer, or a step that's mine, like an account setting or a store submission.

Hopper answers that with the board's Status field and a few labels:

- **Todo** means anyone can take it, and **In progress** means someone already has.
- **Needs you** means an agent stopped on a question for me. The question is posted on the issue, written to stand on its own, so I can answer it whenever I get to it.
- **`ready-for-claude`** marks an issue as clear enough to build.
- **`needs-owner`** and a few other labels mean an agent should leave it alone.

Sometimes I prep issues in a Claude Code dialogue. Lately I've also been using Claude Duet to triage issues and get them ready for planning, or even to plan them, since Duet has access to the repository too.

That turned the board into a contract. When I'm at my desk, I can see at a glance what's waiting on me. When I'm not, an agent can take the next ready issue, and park anything it isn't sure about instead of guessing.

## What it changed

- **Ideas don't disappear.** If it came up and it's worth doing, it's an issue.
- **New sessions start from the top of the queue**, not from whatever I happen to remember.
- **I know what needs me.** The Needs you items are my list; everything else is either queued or being worked.
- **Agents can keep going** without taking work that isn't ready.

## Tradeoffs

- **It depends on GitHub.** That's the point, but it means a `gh` token with the `project` scope, and GitHub's own project workflows can overwrite a status if you leave them on.
- **Labels are a convention.** `ready-for-claude` only helps if something keeps it honest.
- **Not every idea deserves an issue.** Some ideas should still disappear. Hopper only makes it cheap to keep the ones that matter.

## What's next

In the next post, [Using Hopper, by hand and with agents](/posts/using-hopper-by-hand-and-with-agents/), I'll go through the everyday commands, the skill, and how an unattended agent takes the next ready issue. After that comes the conductor, which ships the finished work.
