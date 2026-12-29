"""Turn a Hugo post's Markdown into Markdown that python-substack converts faithfully.

What Substack can't take as-is gets rewritten here:
  - ```mermaid blocks  -> a rendered PNG (the blog draws them in the browser)
  - tables             -> a header-labelled bullet list, plus a PNG for big tables
  - /images/... paths  -> absolute paths into static/, which python-substack uploads
  - bare `$` in prose  -> `\\$`, so python-substack's math plugin leaves prices alone
  - <video> blocks     -> the poster image plus a link to the video on the blog

Anything else it would drop or mangle (shortcodes, raw HTML, images that share a
paragraph with text, image paths outside /images/) is a blocking error.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token
from mdit_py_plugins.footnote import footnote_plugin

SIMPLE_TABLE_MAX_COLS = 3
SIMPLE_TABLE_MAX_ROWS = 8
SIMPLE_TABLE_MAX_CELL = 60


class UnsupportedContent(Exception):
    """The post contains syntax the Substack draft would silently lose."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


@dataclass
class Table:
    headers: list[str]
    rows: list[list[str]]
    start: int  # 0-based first line in the body
    end: int  # 0-based line after the table

    @property
    def is_simple(self) -> bool:
        cells = self.headers + [c for r in self.rows for c in r]
        return (
            len(self.headers) <= SIMPLE_TABLE_MAX_COLS
            and len(self.rows) <= SIMPLE_TABLE_MAX_ROWS
            and all(len(c) <= SIMPLE_TABLE_MAX_CELL for c in cells)
        )


@dataclass
class Mermaid:
    source: str
    start: int
    end: int

    def alt(self, n: int) -> str:
        # Mermaid's own accessibility lines, which the blog's diagram already uses.
        for key in ("accDescr", "accTitle"):
            m = re.search(rf"^\s*{key}\s*:\s*(.+)$", self.source, re.M)
            if m:
                return m.group(1).strip()
        for line in self.source.splitlines():
            line = line.strip()
            if line.startswith("%%") and not line.startswith("%%{"):
                return f"Diagram: {line.lstrip('%').strip()}"
        return f"Diagram {n}"


@dataclass
class Figure:
    """A paragraph holding one image, optionally followed by an *italic caption* line."""

    src: str
    alt: str
    caption: str | None
    start: int
    end: int
    small: bool = False  # marked #small or #pair on the blog: show it narrow on the targets too
    # A #pair paragraph's earlier images, as (src, alt). They sit side by side on the
    # blog; the targets show them one after another, the caption under the last.
    before: list[tuple[str, str]] = field(default_factory=list)
    # Labels of the side notes inside the caption. Neither target's caption can hold a
    # footnote, so rewrite moves them to the end of the paragraph on note_line.
    notes: list[str] = field(default_factory=list)
    note_line: int | None = None


@dataclass
class Video:
    """A raw <video> block: neither target hosts video, so it becomes its poster plus a link."""

    poster: str  # /images/... (the picture readers see)
    src: str  # /videos/... (where the link goes)
    alt: str
    start: int
    end: int


@dataclass
class Analysis:
    tables: list[Table] = field(default_factory=list)
    mermaids: list[Mermaid] = field(default_factory=list)
    figures: list[Figure] = field(default_factory=list)
    videos: list[Video] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    footnote_refs: int = 0
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def make_parser() -> MarkdownIt:
    # CommonMark leaves tables off; Hugo (Goldmark) has them on.
    return MarkdownIt("commonmark").use(footnote_plugin).enable("table")


def _inline_text(tok: Token) -> str:
    return tok.content.strip()


def _extract_table(tokens: list[Token], i: int) -> tuple[Table, int]:
    open_tok = tokens[i]
    headers: list[str] = []
    rows: list[list[str]] = []
    current: list[str] | None = None
    in_head = False
    j = i + 1
    while tokens[j].type != "table_close":
        t = tokens[j]
        if t.type == "thead_open":
            in_head = True
        elif t.type == "thead_close":
            in_head = False
        elif t.type == "tr_open":
            current = []
        elif t.type == "tr_close":
            if in_head:
                headers = current or []
            else:
                rows.append(current or [])
            current = None
        elif t.type == "inline" and current is not None:
            current.append(_inline_text(t))
        j += 1
    start, end = open_tok.map
    return Table(headers, rows, start, end), j


_SHORTCODE = re.compile(r"\{\{[<%]")


def analyze(body: str, line_offset: int = 0) -> Analysis:
    """Find everything that needs converting or blocks conversion.

    line_offset turns body line numbers into file line numbers for messages.
    """
    a = Analysis()
    tokens = make_parser().parse(body)

    def where(tok: Token) -> str:
        return f"line {tok.map[0] + 1 + line_offset}" if tok.map else "unknown line"

    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.type == "table_open":
            table, i = _extract_table(tokens, i)
            a.tables.append(table)
        elif t.type == "fence" and t.info.strip().split(" ")[0] == "mermaid":
            a.mermaids.append(Mermaid(t.content, t.map[0], t.map[1]))
        elif t.type == "html_block" and t.content.lstrip().lower().startswith("<video"):
            _check_video(t, a, where(t))
        elif t.type == "html_block":
            a.problems.append(f"{where(t)}: raw HTML block ({t.content.strip()[:60]!r})")
        elif t.type == "inline":
            _check_inline(t, tokens, i, a, where(t))
        i += 1
    for fig in a.figures:
        if fig.notes:
            fig.note_line = _note_line(tokens, fig)
            if fig.note_line is None:
                a.problems.append(
                    f"line {fig.start + 1 + line_offset}: the caption has a footnote, and there is no "
                    f"paragraph right after or before the image to move it to ({fig.src})"
                )
    return a


def _note_line(tokens: list[Token], fig: Figure) -> int | None:
    """The last line of the plain paragraph next to a figure: the one after it, else before it.

    After comes first: by then the reader has seen the picture the note is about.
    """
    top = [n for n, t in enumerate(tokens) if t.level == 0 and t.map and t.nesting >= 0]
    at = next((k for k, n in enumerate(top) if tokens[n].map[0] == fig.start), None)
    if at is None:
        return None  # the image sits inside a list or a quote
    for k in (at + 1, at - 1):
        if 0 <= k < len(top) and tokens[top[k]].type == "paragraph_open":
            inline = tokens[top[k] + 1]
            if not any(c.type == "image" for c in inline.children or []):
                return tokens[top[k]].map[1] - 1
    return None


def _attr(html: str, name: str) -> str | None:
    m = re.search(rf'\b{name}\s*=\s*"([^"]*)"', html)
    return m.group(1) if m else None


def _check_video(tok: Token, a: Analysis, where: str) -> None:
    """Accept <video poster="/images/..."> with one <source src="/videos/...">; block anything else."""
    html = tok.content
    opening = html.split(">", 1)[0]
    poster = _attr(opening, "poster")
    sources = re.findall(r'<source\b[^>]*\bsrc\s*=\s*"([^"]*)"', html)
    alt = _attr(opening, "aria-label") or ""
    if not poster or not poster.startswith("/images/"):
        a.problems.append(f'{where}: <video> needs poster="/images/..." to stand in for it')
        return
    if len(sources) != 1 or not sources[0].startswith("/videos/"):
        a.problems.append(f'{where}: <video> needs exactly one <source src="/videos/...">')
        return
    if not alt.strip():
        a.warnings.append(f"{where}: <video> has no aria-label, so its poster has no alt text")
    a.images.append(poster)
    a.videos.append(Video(poster, sources[0], alt, tok.map[0], tok.map[1]))


def _caption_of(children: list[Token]) -> tuple[str | None, bool]:
    """For [image, softbreak, em_open, ..., em_close], return (caption, ok).

    Footnote references in the caption are left out of its text; see _caption_notes.

    ok is False when the paragraph holds anything other than a lone image or the
    blog's image-plus-italic-caption pattern. A #pair paragraph has more than one
    image, one per line, before its caption: [image, softbreak, image, ...].
    """
    kids = [c for c in children if not (c.type == "text" and not c.content.strip())]
    n = 0
    while n < len(kids) and kids[n].type == "image":
        n += 1
        if n < len(kids) and kids[n].type == "softbreak" and n + 1 < len(kids) and kids[n + 1].type == "image":
            kids = kids[:n] + kids[n + 1 :]
    if n > 1 and not all(k.attrs.get("src", "").endswith("#pair") for k in kids[:n]):
        return None, False
    rest = kids[n:]
    if n and not rest:
        return None, True
    if (
        n
        and len(rest) >= 4
        and rest[0].type == "softbreak"
        and rest[1].type == "em_open"
        and rest[-1].type == "em_close"
    ):
        inner = rest[2:-1]
        if all(k.type in ("text", "code_inline") or _note_label(k) for k in inner):
            return "".join(k.content for k in inner if not _note_label(k)).strip(), True
    return None, False


def _note_label(tok: Token) -> str | None:
    """The label of a [^label] reference. An inline ^[note] has none, so it can't be moved."""
    return tok.meta.get("label") if tok.type == "footnote_ref" else None


def _check_inline(tok: Token, tokens: list[Token], idx: int, a: Analysis, where: str):
    children = tok.children or []
    in_paragraph = idx > 0 and tokens[idx - 1].type == "paragraph_open"
    images = [c for c in children if c.type == "image"]
    for c in children:
        if c.type == "text" and _SHORTCODE.search(c.content):
            a.problems.append(f"{where}: Hugo shortcode ({c.content.strip()[:60]!r})")
        elif c.type == "html_inline":
            a.problems.append(f"{where}: inline HTML ({c.content!r})")
        elif c.type == "footnote_ref":
            a.footnote_refs += 1
    caption, ok = _caption_of(children)  # before the loop below takes the #fragments off
    small = False
    for img in images:
        # Display hints like #small and #pair (see layout.css) aren't part of the file name.
        src, _, fragment = img.attrs.get("src", "").partition("#")
        small = fragment in ("small", "pair")
        img.attrs["src"] = src
        a.images.append(src)
        if not src.startswith("/images/"):
            a.problems.append(f"{where}: image path outside /images/ ({src})")
        if not img.content.strip():
            a.warnings.append(f"{where}: image has no alt text ({src})")
    if not images:
        return
    if in_paragraph and ok:
        img = images[-1]
        before = [(i.attrs["src"], i.content) for i in images[:-1]]
        notes = [label for c in children if (label := _note_label(c))]
        a.figures.append(
            Figure(img.attrs["src"], img.content, caption, tok.map[0], tok.map[1], small, before, notes)
        )
    else:
        a.problems.append(
            f"{where}: image shares its paragraph with other content; "
            f"Substack would show only its alt text ({images[0].attrs.get('src', '')})"
        )


# ---------------------------------------------------------------- rewriting


def table_to_list(table: Table) -> str:
    headers = [h or f"Column {n}" for n, h in enumerate(table.headers, start=1)]
    lines = []
    for row in table.rows:
        parts = []
        for n, header in enumerate(headers):
            value = row[n] if n < len(row) else ""
            parts.append(f"**{header}:** {value or '—'}")
        lines.append("- " + " · ".join(parts))
    return "\n".join(lines)


_CODE_SPAN = re.compile(r"(`+)(?:.+?)\1", re.S)


def escape_dollars(text: str) -> str:
    """Escape `$` outside code spans so it can't open a math span."""
    out = []
    pos = 0
    for m in _CODE_SPAN.finditer(text):
        out.append(re.sub(r"(?<!\\)\$", r"\\$", text[pos : m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(re.sub(r"(?<!\\)\$", r"\\$", text[pos:]))
    return "".join(out)


def _fence_ranges(body: str) -> list[tuple[int, int]]:
    return [
        tuple(t.map)
        for t in make_parser().parse(body)
        if t.type in ("fence", "code_block") and t.map
    ]


def _md_image(alt: str, path: Path | str, caption: str | None = None) -> str:
    alt = alt.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
    target = str(path)
    if any(c in target for c in " ()<>"):
        target = f"<{target}>"  # CommonMark form; only when the path needs it
    if caption:
        caption = caption.replace("\\", "\\\\").replace('"', '\\"')
        return f'![{alt}]({target} "{caption}")'
    return f"![{alt}]({target})"


# Display width, in CSS pixels, for images marked #small. layout.css caps them at 420
# on the blog; 360 keeps a phone screenshot to about one screen's height.
SMALL_WIDTH = 360


def small_image_refs(analysis: Analysis, style: Style, image_overrides: dict[str, Path]) -> set[str]:
    """What style.locate gives for each #small figure, as written into the rewritten Markdown."""
    return {
        style.locate(image_overrides.get(src) or src)
        for f in analysis.figures
        if f.small
        for src in [s for s, _ in f.before] + [f.src]
    }


def local_image_path(repo: Path, src: str) -> Path:
    return (repo / "static" / src.lstrip("/")).resolve()


@dataclass
class Style:
    """How one target wants the shared conversion written out.

    locate turns an image (a /images/ src from the post, or a rendered file
    under out/) into the reference the target can use: a local path for
    targets that upload, a public URL for targets that can't.
    """

    locate: Callable[[str | Path], str]
    tables: str = "list"  # "list": list (+ PNG when big); "markdown": keep the table
    captions: str = "title"  # "title": ![alt](src "caption"); "figcaption": HTML line
    escape_dollars: bool = True


def substack_style(repo: Path) -> Style:
    def locate(ref):
        if isinstance(ref, Path):
            return str(ref.resolve())
        return str(local_image_path(repo, ref))

    return Style(locate=locate, tables="list", captions="title", escape_dollars=True)


def _html_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def figure_markdown(style: Style, alt: str, ref, caption: str | None, small: bool = False) -> str:
    target = style.locate(ref)
    if style.captions == "figcaption":
        # Dev.to keeps an <img> width; a Markdown image always fills the column.
        if small:
            image = f'<img src="{_html_escape(target)}" alt="{_html_escape(alt)}" width="{SMALL_WIDTH}">'
        else:
            image = _md_image(alt, target)
        if caption:
            safe = caption.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            return image + f"\n<figcaption>{safe}</figcaption>"
        return image
    return _md_image(alt, target, caption)


def rewrite(
    body: str,
    analysis: Analysis,
    repo: Path,
    mermaid_pngs: list[Path],
    table_pngs: dict[int, Path],
    image_overrides: dict[str, Path],
    permalink: str,
    style: Style | None = None,
) -> str:
    """Produce the target-ready Markdown.

    mermaid_pngs is parallel to analysis.mermaids. table_pngs maps a table's
    index in analysis.tables to its PNG (big tables only). image_overrides maps
    an original /images/ src to a substitute file (e.g. an SVG rasterized to PNG).
    """
    style = style or substack_style(repo)
    lines = body.split("\n")
    for fig in analysis.figures:
        if fig.note_line is not None:
            lines[fig.note_line] = lines[fig.note_line].rstrip() + "".join(f"[^{n}]" for n in fig.notes)
    code_ranges = _fence_ranges(body)

    replacements: list[tuple[int, int, str]] = []
    for n, (m, png) in enumerate(zip(analysis.mermaids, mermaid_pngs, strict=True), start=1):
        replacements.append((m.start, m.end, _md_image(m.alt(n), style.locate(png))))
    if style.tables == "list":
        for n, table in enumerate(analysis.tables):
            block = table_to_list(table)
            if n in table_pngs:
                alt = "Table: " + ", ".join(h for h in table.headers if h)
                block = _md_image(alt, style.locate(table_pngs[n])) + "\n\n" + block
            replacements.append((table.start, table.end, block))
    for fig in analysis.figures:
        blocks = [
            figure_markdown(style, alt, image_overrides.get(src) or src, None, fig.small) for src, alt in fig.before
        ]
        ref = image_overrides.get(fig.src) or fig.src
        blocks.append(figure_markdown(style, fig.alt, ref, fig.caption, fig.small))
        replacements.append((fig.start, fig.end, "\n\n".join(blocks)))
    site = "{0.scheme}://{0.netloc}".format(urlsplit(permalink))
    for v in analysis.videos:
        block = _md_image(v.alt, style.locate(v.poster)) + f"\n\n[▶ Watch the video on the blog]({site}{v.src})"
        replacements.append((v.start, v.end, block))

    replaced: set[int] = set()
    for start, end, _ in replacements:
        replaced.update(range(start, end))
    if style.escape_dollars:
        for ln in range(len(lines)):
            if ln in replaced or any(s <= ln < e for s, e in code_ranges):
                continue
            lines[ln] = escape_dollars(lines[ln])

    for start, end, text in sorted(replacements, key=lambda r: r[0], reverse=True):
        lines[start:end] = text.split("\n")

    out = "\n".join(lines).rstrip() + "\n"
    out += f"\n---\n\n*Originally published at [{permalink}]({permalink}).*\n"
    return out


def check_images_exist(analysis: Analysis, repo: Path) -> list[str]:
    missing = []
    for src in analysis.images:
        if src.startswith("/images/"):
            p = local_image_path(repo, src)
            if not p.is_file():
                missing.append(f"image file not found: {p}")
    return missing
