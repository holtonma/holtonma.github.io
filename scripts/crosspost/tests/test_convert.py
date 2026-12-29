from pathlib import Path

import pytest

from crosspost.convert import (
    SMALL_WIDTH,
    Style,
    analyze,
    escape_dollars,
    rewrite,
    small_image_refs,
    table_to_list,
)

REPO = Path(__file__).resolve().parents[3]
POSTS = REPO / "content" / "posts"

# Table blocks counted by hand (outside fenced code), last on 2026-12-29.
EXPECTED_TABLES = {
    "claude-sub-agents.md": 3,
    "Devin_Kimi_K3_and_the_RL_Flywheel.md": 1,
    "ga4_search_console_integration.md": 1,
    "hopper-update-december-19.md": 1,
    "professional-home-infrastructure.md": 1,
    "rex-headless-server-agents-user.md": 2,
    "self-hosting-rails-cloudflare-tunnels.md": 2,
    "suggest-watch-rag-llm.md": 1,
    "what-i-shipped-last-month.md": 1,
}


def body_of(name: str) -> str:
    raw = (POSTS / name).read_text()
    return raw.split("\n---\n", 1)[1]


@pytest.mark.parametrize("name", sorted(p.name for p in POSTS.glob("*.md")))
def test_table_counts_match_hand_count(name):
    assert len(analyze(body_of(name)).tables) == EXPECTED_TABLES.get(name, 0)


def test_tables_inside_fenced_code_are_ignored():
    body = "Intro\n\n```\n| a | b |\n| - | - |\n| 1 | 2 |\n```\n"
    assert analyze(body).tables == []


def test_list_keeps_every_header():
    body = "| A | B | C | D |\n|---|---|---|---|\n| 1 | 2 | 3 | 4 |\n| 5 | | 7 | 8 |\n"
    (table,) = analyze(body).tables
    out = table_to_list(table)
    assert out.splitlines() == [
        "- **A:** 1 · **B:** 2 · **C:** 3 · **D:** 4",
        "- **A:** 5 · **B:** — · **C:** 7 · **D:** 8",
    ]


def test_blank_header_gets_column_number():
    body = "|  | B |\n|---|---|\n| x | y |\n"
    (table,) = analyze(body).tables
    assert table_to_list(table) == "- **Column 1:** x · **B:** y"


def test_shortcode_blocks():
    a = analyze('See [this]({{< ref "other.md" >}}).\n', line_offset=10)
    assert any("line 11: Hugo shortcode" in p for p in a.problems)


def test_raw_html_blocks():
    a = analyze('<img src="/images/x.png">\n')
    assert any("raw HTML block" in p for p in a.problems)


def test_image_with_text_in_paragraph_blocks():
    a = analyze("Look ![x](/images/x.png) here.\n")
    assert any("shares its paragraph" in p for p in a.problems)


def test_image_with_italic_caption_becomes_figure():
    a = analyze("![Alt text](/images/x.png)\n*The caption*\n")
    assert a.problems == []
    (fig,) = a.figures
    assert (fig.alt, fig.caption) == ("Alt text", "The caption")


NOTE = "\n[^n]: The note.\n"


@pytest.mark.parametrize("captions", ["title", "figcaption"])
def test_footnote_in_a_caption_moves_to_the_paragraph_after_the_image(captions):
    body = "Before.\n\n![Alt](/images/x.png)\n*The caption.[^n]*\n\nAfter, on\ntwo lines.\n\nLast.\n" + NOTE
    a = analyze(body)
    assert a.problems == []
    assert a.footnote_refs == 1
    assert a.figures[0].caption == "The caption."
    style = Style(locate=lambda ref: f"https://example.com{ref}", captions=captions)
    md = rewrite(body, a, REPO, [], {}, {}, "https://example.com/p/", style)
    assert "After, on\ntwo lines.[^n]\n\nLast.\n" in md
    assert "The caption.[^n]" not in md
    assert md.count("[^n]") == 2  # the moved reference, and the note itself


@pytest.mark.parametrize("after", ["## Heading\n", "- a list\n", "![Next](/images/y.png)\n", ""])
def test_footnote_in_a_caption_moves_before_the_image_when_no_paragraph_follows(after):
    body = "Before.\n\n![Alt](/images/x.png)\n*The caption.[^n]*\n\n" + after + NOTE
    a = analyze(body)
    assert a.problems == []
    md = rewrite(body, a, REPO, [], {}, {}, "https://example.com/p/")
    assert "Before.[^n]\n" in md


def test_footnote_in_a_caption_with_no_paragraph_beside_it_blocks():
    a = analyze("## One\n\n![Alt](/images/x.png)\n*The caption.[^n]*\n\n## Two\n" + NOTE, line_offset=10)
    assert any("line 13: the caption has a footnote" in p for p in a.problems)


def test_inline_note_in_a_caption_still_blocks():
    a = analyze("![Alt](/images/x.png)\n*The caption.^[A note.]*\n\nAfter.\n")
    assert any("shares its paragraph" in p for p in a.problems)


def test_small_fragment_is_dropped_from_image_src():
    a = analyze("![Alt](/images/x.png#small)\n*Cap*\n")
    assert a.problems == []
    assert a.images == ["/images/x.png"]
    assert a.figures[0].src == "/images/x.png"


def test_small_figure_is_marked_and_others_are_not():
    a = analyze("![Narrow](/images/x.png#small)\n*Cap*\n\n![Wide](/images/y.png)\n")
    assert [(f.src, f.small) for f in a.figures] == [("/images/x.png", True), ("/images/y.png", False)]


def test_small_figure_gets_an_html_width_for_devto():
    body = '![A "phone" & more](/images/x.png#small)\n*Cap*\n\n![Wide](/images/y.png)\n'
    style = Style(locate=lambda ref: f"https://example.com{ref}", tables="markdown", captions="figcaption")
    md = rewrite(body, analyze(body), REPO, [], {}, {}, "https://example.com/p/", style)
    assert (
        f'<img src="https://example.com/images/x.png" alt="A &quot;phone&quot; &amp; more" width="{SMALL_WIDTH}">\n'
        "<figcaption>Cap</figcaption>"
    ) in md
    assert "![Wide](https://example.com/images/y.png)" in md


def test_small_figure_stays_markdown_for_substack_and_is_listed():
    body = "![Narrow](/images/x.png#small)\n*Cap*\n\n![Wide](/images/y.png)\n"
    style = Style(locate=lambda ref: f"/local{ref}")
    a = analyze(body)
    md = rewrite(body, a, REPO, [], {}, {}, "https://example.com/p/", style)
    assert '![Narrow](/local/images/x.png "Cap")' in md
    assert small_image_refs(a, style, {}) == {"/local/images/x.png"}


def test_pair_paragraph_becomes_one_figure_shown_one_after_another():
    body = "![First](/images/a.png#pair)\n![Second](/images/b.png#pair)\n*Both*\n"
    a = analyze(body)
    assert a.problems == []
    (fig,) = a.figures
    assert (fig.before, fig.src, fig.alt, fig.caption, fig.small) == (
        [("/images/a.png", "First")], "/images/b.png", "Second", "Both", True
    )
    style = Style(locate=lambda ref: f"https://example.com{ref}", tables="markdown", captions="figcaption")
    md = rewrite(body, a, REPO, [], {}, {}, "https://example.com/p/", style)
    assert (
        f'<img src="https://example.com/images/a.png" alt="First" width="{SMALL_WIDTH}">\n\n'
        f'<img src="https://example.com/images/b.png" alt="Second" width="{SMALL_WIDTH}">\n'
        "<figcaption>Both</figcaption>"
    ) in md
    sub = Style(locate=lambda ref: f"/local{ref}")
    assert small_image_refs(a, sub, {}) == {"/local/images/a.png", "/local/images/b.png"}


def test_two_images_in_a_paragraph_need_pair():
    a = analyze("![First](/images/a.png)\n![Second](/images/b.png#pair)\n")
    assert any("shares its paragraph" in p for p in a.problems)


def test_dollars_escaped_outside_code_only():
    assert escape_dollars("cost $0.32 and `echo $HOME`") == "cost \\$0.32 and `echo $HOME`"


def test_rewrite_turns_caption_into_image_title_and_adds_source_link(tmp_path):
    body = '![A "quoted" alt](/images/x.png)\n*Cap with "quotes"*\n\nPrice $5.\n'
    a = analyze(body)
    md = rewrite(body, a, REPO, [], {}, {}, "https://example.com/p/")
    assert '"Cap with \\"quotes\\""' in md
    assert "Price \\$5." in md
    assert md.rstrip().endswith("*Originally published at [https://example.com/p/](https://example.com/p/).*")


VIDEO = (
    '<video controls muted poster="/images/clip-poster.jpg" aria-label="Two panes talking">\n'
    '  <source src="/videos/clip.mp4" type="video/mp4">\n'
    "  Your browser does not support video.\n"
    "</video>\n"
    "\n"
    "*The caption*\n"
)


def test_video_becomes_poster_plus_link():
    a = analyze(VIDEO)
    assert a.problems == []
    (v,) = a.videos
    assert (v.poster, v.src, v.alt) == ("/images/clip-poster.jpg", "/videos/clip.mp4", "Two panes talking")
    assert "/images/clip-poster.jpg" in a.images  # checked for existence and, on Dev.to, for being live
    md = rewrite(VIDEO, a, REPO, [], {}, {}, "https://example.com/posts/p/")
    assert "<video" not in md and "<source" not in md
    assert "![Two panes talking](" in md and "clip-poster.jpg)" in md
    assert "[▶ Watch the video on the blog](https://example.com/videos/clip.mp4)" in md
    assert "*The caption*" in md


@pytest.mark.parametrize(
    "html, problem",
    [
        ('<video controls>\n  <source src="/videos/c.mp4">\n</video>\n', "needs poster="),
        ('<video poster="/elsewhere/p.jpg">\n  <source src="/videos/c.mp4">\n</video>\n', "needs poster="),
        ('<video poster="/images/p.jpg">\n  <source src="https://x.com/c.mp4">\n</video>\n', "exactly one <source"),
        ('<video poster="/images/p.jpg">\n  <source src="/videos/a.mp4">\n  <source src="/videos/b.webm">\n</video>\n', "exactly one <source"),
        ('<video poster="/images/p.jpg" src="/videos/c.mp4"></video>\n', "inline HTML"),  # one line: not a block
    ],
)
def test_video_without_poster_or_local_source_blocks(html, problem):
    a = analyze(html)
    assert a.videos == []
    assert any(problem in p for p in a.problems)


def test_mermaid_alt_prefers_acc_descr_then_acc_title():
    both = "```mermaid\nsequenceDiagram\n    accTitle: Short\n    accDescr: The long description\n    A->>B: hi\n```\n"
    title = "```mermaid\nsequenceDiagram\n    accTitle: Short\n    A->>B: hi\n```\n"
    assert analyze(both).mermaids[0].alt(1) == "The long description"
    assert analyze(title).mermaids[0].alt(1) == "Short"
