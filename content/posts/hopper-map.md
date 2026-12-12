---
title: "Hopper Map: Watching the Whole Railway"
description: "A live, read-only transit map of every repo's hopper, lanes and release trains, for a laptop or phone on my home network."
tags: ["Hopper", "Release Trains", "Go", "AI Agents", "Developer Tools"]
categories: ["ai-engineering"]
ShowToc: true
TocOpen: false
date: 2026-12-12T01:30:00-05:00
author: "Mark Holton"
draft: true
---

<!-- OUTLINE ONLY. Hopper Map isn't built yet (holtonma/hopper#35, slices #37-#46).
Write this post once it runs, from the real thing: real screenshots, real commands, real numbers.
Everything below is taken from the public issue as of Dec 12 2026, and may change as it's built. -->

## Outline

1. **Hook: the desk tells me one thing at a time.** With lanes and conductors running in several repos, a phone push per event isn't enough. I want to see the whole railway at once, and trust what the agents are doing because I can watch it.

2. **What it is.** A read-only map, drawn like a transit map, that I can open on a laptop or phone on my home network.
   - `hopper map` serves it on this machine and opens it.
   - `hopper map --lan` also serves it to the network, behind a private token.
   - `hopper map --json` prints one snapshot of everything the map draws.
   - TODO: check these against the built command before writing.

3. **How to read it** (screenshot of the real map here, with alt text).
   - The desk in the middle, one coloured line per repo.
   - Three zones each line crosses: on my machine (hopper, platform, review), GitHub (CI, merge), production (deploy, verify, the live site).
   - Stations: Hopper, Platform, Review, CI, Merge, Deploy, Verify, and the terminus showing the live commit.
   - Trains seen from above: a locomotive plus one car per PR. A bumped car rolls back along a dashed arc to its hopper. Parked cars wait on a siding.
   - Repos without trains are dashed lines, so their hopper still shows.
   - Under the map: the selected line's card, a departures board, and the events feed.
   - A freshness light ("last event 12s ago"), so a stalled map can't pass for a quiet one.
   - Anything waiting on me stands out.

4. **Why it's read-only.** No buttons that act on trains, queues or settings, so it's safe to leave open on any device. I still act through hopper commands and the desk.

5. **Where the data comes from.** Everything is already hopper state: the board, the last train check, each train's state, the events log, and each repo's version URL. The agents never write to the map; they act through hopper, so every action that matters becomes state or an event.

6. **What I had to add.** The gaps the map exposed, and how they were closed (from the issue: lanes wrote no event when they claimed, train stops had no times, queue changes had no events). Fill in from what was actually built.

7. **How it's built.** A small Go program with only the standard library, the page embedded in the binary, bound to localhost by default. It never runs `gh` and never writes. Keep this short; link the README.

8. **What I learned from watching it.** Real observations once it's run for a while: where trains wait longest, which settings I tuned. Only real numbers.

9. **Close the series.** Hopper keeps ideas from getting lost, lanes build, the conductor ships, and the map shows me all of it. What still needs me, in one paragraph.
