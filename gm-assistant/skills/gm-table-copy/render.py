"""Markdown -> HTML with folding "book text" blocks (gm-table-copy renderer core).

Links and citations found in a block are resolved by caller-supplied hooks;
the Folds they return are appended to that block as <details class="bk">.
"""
import html
import re
from typing import Callable, NamedTuple

from markdown_it import MarkdownIt

KINDS = {"file", "location", "module", "cycle", "missing", "played"}

# [§…], [MODULE …], and bare §<sec>.<n> (optionally a range) in prose.
CITE_RE = re.compile(
    r"\[§[^\]]+\]"
    r"|\[MODULE [^\]]+\]"
    r"|§[0-9a-f]{3}\.\d+(?:\s*[–-]\s*§?(?:[0-9a-f]{3}\.)?\d+)?"
)


class Fold(NamedTuple):
    kind: str
    label: str  # plain text; escaped into <summary>
    html: str  # trusted body markup


_OWNERS = {"list_item", "blockquote", "table", "paragraph", "heading"}
_CONTAINERS = {"list_item", "blockquote", "table"}


def _norm(text: str) -> str:
    text = re.sub(r'<span class="uid">.*?</span>', " ", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"[*_`>]", "", text)
    return " ".join(text.split()).casefold()


def _inline_text(tok) -> str:
    """Plain text of an inline token (link hrefs and markup excluded)."""
    parts = []
    for c in tok.children or []:
        if c.type in ("text", "code_inline"):
            parts.append(c.content)
        elif c.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts)


def _fold_html(f: Fold) -> str:
    return (
        f'<details class="bk" data-kind="{html.escape(f.kind)}">'
        f"<summary>{html.escape(f.label)}</summary>{f.html}</details>"
    )


def _next_blockquote_text(tokens, i: int) -> str:
    """Normalised text of the blockquote immediately following tokens[i]."""
    j = i + 1
    while j < len(tokens) and tokens[j].nesting < 0:
        j += 1  # step out of enclosing list/containers
    if j >= len(tokens) or tokens[j].type != "blockquote_open":
        return ""
    depth, parts = 0, []
    for t in tokens[j:]:
        depth += t.nesting
        if t.type == "inline":
            parts.append(_inline_text(t))
        if depth == 0:
            break
    return _norm(" ".join(parts))


def _inner_blockquote_text(tokens, open_idx: int, close_idx: int) -> str:
    """Normalised text of blockquotes inside a block (a read-aloud box nested in a list item)."""
    parts, depth = [], 0
    for t in tokens[open_idx + 1 : close_idx]:
        if t.type == "blockquote_open":
            depth += 1
        elif t.type == "blockquote_close":
            depth -= 1
        elif depth and t.type == "inline":
            parts.append(_inline_text(t))
    return _norm(" ".join(parts))


def render_blocks(
    md: str,
    on_link: Callable[[str, str], "Fold | None"],
    on_cite: Callable[[str], "list[Fold]"],
    group: "Callable[[list[Fold]], list[Fold]] | None" = None,
    rewrite_href: "Callable[[str], str] | None" = None,
) -> str:
    """Render `md`; after each block, its folds from on_link/on_cite (de-duplicated by label).

    `group`, if given, receives each block's folds (after read-aloud filtering) and returns
    the folds to place, e.g. one fold for all of a block's cited units.
    `rewrite_href`, if given, maps each link's href (as written) to the href the page shows;
    on_link still receives the href as written.
    """
    parser = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = parser.parse(md)

    # owner = [open_idx, kind, folds]; one stack entry per fold-receiving block
    stack: list[list] = []
    inserts: dict[int, list[Fold]] = {}  # token index -> folds placed before it
    link_stack: list[tuple[str, list[str]]] = []

    def add(folds):
        seen = {f.label for f in stack[-1][2]}
        for f in folds:
            if f.label not in seen:
                seen.add(f.label)
                stack[-1][2].append(f)

    for i, t in enumerate(tokens):
        ttype = t.type
        if ttype.endswith("_open") and ttype[:-5] in _OWNERS:
            kind = ttype[:-5]
            if kind in ("paragraph", "heading") and stack and stack[-1][1] in _CONTAINERS:
                continue  # block belongs to its enclosing container
            if kind in _CONTAINERS or not stack:
                stack.append([i, kind, []])
        elif ttype.endswith("_close") and ttype[:-6] in _OWNERS:
            kind = ttype[:-6]
            if stack and stack[-1][1] == kind and _is_owner_close(tokens, stack[-1][0], i):
                open_idx, _, folds = stack.pop()
                if folds:
                    quote = (_next_blockquote_text(tokens, i) + " " + _inner_blockquote_text(tokens, open_idx, i)).strip()
                    folds = [
                        f for f in folds
                        if not (f.kind == "module" and quote and _norm(f.html) and _norm(f.html) in quote)
                    ]
                if folds and group:
                    folds = group(folds)
                if folds:
                    where = _sub_list_start(tokens, open_idx, i) if kind == "list_item" else i + 1
                    inserts.setdefault(where, []).extend(folds)
        elif ttype == "inline" and stack:
            # links
            for c in t.children or []:
                if c.type == "link_open":
                    href = c.attrGet("href") or ""
                    link_stack.append((href, []))
                    if rewrite_href:
                        c.attrSet("href", rewrite_href(href))
                elif c.type == "link_close":
                    href, buf = link_stack.pop()
                    f = on_link(href, "".join(buf))
                    if f:
                        add([f])
                elif link_stack and c.type in ("text", "code_inline"):
                    link_stack[-1][1].append(c.content)
            # citations
            for m in CITE_RE.finditer(_inline_text(t)):
                add(on_cite(m.group(0)))

    out = []
    prev = 0
    for idx in sorted(inserts):
        out.append(parser.renderer.render(tokens[prev:idx], parser.options, {}))
        out.append("".join(_fold_html(f) for f in inserts[idx]))
        prev = idx
    out.append(parser.renderer.render(tokens[prev:], parser.options, {}))
    return "".join(out)


def _sub_list_start(tokens, open_idx: int, close_idx: int) -> int:
    """Index of a list item's first nested list (its folds go above it), else of its close."""
    depth = 0
    for j in range(open_idx + 1, close_idx):
        t = tokens[j]
        if depth == 0 and t.type in ("bullet_list_open", "ordered_list_open"):
            return j
        depth += t.nesting
    return close_idx


def _is_owner_close(tokens, open_idx: int, close_idx: int) -> bool:
    """True when close_idx closes the block opened at open_idx."""
    depth = 0
    for t in tokens[open_idx : close_idx + 1]:
        depth += t.nesting
    return depth == 0
