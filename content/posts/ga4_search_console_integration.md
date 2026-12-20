---
title: "Connecting Google Analytics and Search Console: What You Actually Get"
date: 2025-07-06T14:55:00-04:00
draft: false
tags: ["Analytics", "SEO", "Google Search Console", "Hugo", "Technical Setup"]
categories: ["technical-setup", "analytics"]
description: "How to link Google Analytics 4 and Search Console, what the three reports show, what they can't tell you, and where to see when AI tools cite your site."
author: "Mark Holton"
cover:
    image: "/images/sherlock_analytics.jpg"
    alt: "Sherlock Holmes character analyzing data and analytics charts with magnifying glass, representing detective work in understanding website analytics"
    caption: "Investigating the mysteries of analytics data"
---

![Sherlock Holmes character analyzing data and analytics charts with magnifying glass, representing detective work in understanding website analytics](/images/sherlock_analytics.jpg)

*A Sherlock Holmes gopher analyzing blog traffic*

**The short answer:** linking Google Analytics 4 (GA4) and Google Search Console adds three reports to GA4: the searches that led people to your site, how each landing page does in Google Search, and how your pages do in Google's AI answers. It takes about five minutes and it's free. Verifying your site in Search Console isn't enough. You also have to link the two in GA4, then publish the reports, because they're hidden at first.

> **Updated December 2026: I got this wrong the first time.** The original version of this post said that adding the site verification tag connects the two tools. It doesn't. The tag only proves that you own the site. I found out when I checked my own blog and there was no link. This version has the step I missed, and I've checked the rest against Google's current help pages.

## What each tool knows

| | Search Console | Google Analytics 4 |
|---|---|---|
| **Covers** | What happens on Google, before the click | What happens on your site, after the click |
| **Tells you** | Searches, impressions, clicks, average position | Visits, time on the page, events, and every other traffic source |
| **Can't tell you** | What people did once they arrived | What they searched for |

Linking them puts the first column next to the second.

## How to link them

You need the Editor role in GA4, and you need to be a verified owner in Search Console. Use the same Google account for both.

**1. Verify your site in Search Console.** There are several ways, including a DNS record or a meta tag. This blog runs on Hugo with the PaperMod theme, where the tag is one line in `hugo.toml`:

```toml
[params.analytics.google]
SiteVerificationTag = "your-verification-string"
```

**2. Link the two in GA4.** This is the step I missed.

1. Open **Admin**. Under **Product links**, click **Search Console Links**.
2. Click **Link**, then **Choose accounts**, pick your site and confirm.
3. Click **Next**, select your web data stream, click **Next** again, and submit.

**3. Publish the reports.** In GA4's left menu, open **Library** at the bottom, find the **Search Console** collection, click **More** (the three dots), then **Publish**. Until you do, nothing new shows up in your menu, so it's easy to think the link didn't work.

Search Console data reaches GA4 about [48 hours after it's collected](https://support.google.com/analytics/answer/10737381).

## What you get

### Queries
The searches that showed your pages on Google, with clicks, impressions, click-through rate and average position. For a technical blog, this tells you whether people find you through a broad search like "data pipelines" or a specific one like "hugo google analytics setup".

### Google organic search traffic
Your landing pages, with Search Console and GA4 numbers side by side. This is the one you can't get from either tool alone: how often a page was shown and clicked on Google, and how many of those readers stayed.

### Generative AI
New in 2026: impressions, clicks and click-through rate for your pages in Google's AI Overviews and AI Mode. The data starts on May 18, 2026, and it isn't combined with GA4 numbers like sessions.

## What to look for

- **Many impressions, few clicks:** Google shows the page, but people don't pick it. Try a clearer title and description first.
- **Many clicks, little reading:** the title promised something that the page doesn't deliver quickly. Put the answer higher up.
- **Searches you didn't write for:** if people reach a post with a question it only half answers, that question is your next post.

## What it doesn't do

- **It won't improve your rankings.** It only shows you what's happening.
- **You can't see what one search led to.** The queries report doesn't break down by GA4 dimensions, so you can't see how long people who searched for one phrase stayed. Landing page, country and device are the only GA4 dimensions that work with Search Console numbers.
- **It doesn't add history.** Both tools show at most the last 16 months of search data.
- **The numbers won't match.** Search Console counts clicks on Google. GA4 counts sessions on your site, and it misses people who block its script.
- **Each link is one to one.** One web data stream links to one Search Console property.

## Where AI assistants fit in

When I first wrote this, I ended by wondering what AI tools would do to this kind of analysis. Part of the answer is that AI tools are now readers too, and a Search Console link shows you only Google's. There are two more places to look:

- **GA4's AI Assistant channel** counts visits from tools like ChatGPT, Gemini and Copilot. Over the last 90 days, this blog had 20 of those visits and 368 from search engines. Google's own AI Overviews and AI Mode [count as organic search](https://support.google.com/analytics/answer/9756891).
- **Bing Webmaster Tools' AI Performance report** counts how often Microsoft Copilot, Bing's AI summaries and some partners cite your pages. It also shows a sample of the phrases the AI used to find them.

That second report surprised me. My blog was cited 63 times in three months, and 33 of those were **this post**, mistake included. It gets almost no visits from search, so GA4 alone would have told me to forget about it. My posts on [Devin and Kimi K3](/posts/devin_kimi_k3_and_the_rl_flywheel/) and [the Rex terminal](/posts/exploring-rex-part-1-addressable-panes/) came next. Each one explains a specific thing.

A citation isn't a visit. Most people read the answer and move on. But if an AI is quoting your page, what the page says had better be right, and that's why I came back to fix this one.

## Is it worth it?

Yes, if you write to be found. You can get most of this by opening both tools, and the link saves you the trouble of matching pages by hand. If you only do one thing, set up Search Console, because it's the only one of the two that knows what people searched for.

**In order:** verify the site, link it in GA4 Admin, publish the collection in the Library, and come back in two days.

## Sources

- [Connect Search Console to Google Analytics](https://support.google.com/analytics/answer/10737381): roles, steps, limits and data delay
- [Verify your site ownership](https://support.google.com/webmasters/answer/9008080): every way to verify
- [Customize report navigation](https://support.google.com/analytics/answer/10460557): how to publish a collection
- [Search Console's Generative AI performance report](https://support.google.com/webmasters/answer/16984139)
- [Introducing AI Performance in Bing Webmaster Tools](https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview)

*Checked on December 20, 2026. Google moves its menus often, so if a step doesn't match, the first link above is the one to trust.*
