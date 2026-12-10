"""View mode: a reading version's index.md as one page, its links folding open in place.

Link rules (each link resolved relative to the file that contains it):
- a .md file inside the view folder, or inside tonight's session folder
  (<campaign>/notes/session_prep/<name of the view folder's parent>/) -> a fold of the whole
  file, rendered recursively. A scene card or branch the reading version already handles
  stays a plain link: the ones listed in `no_fold`, and every scene's cards and branches in
  <view>/plan.json when it exists, so `table_copy.py view` and `prep_view.py build` agree;
- a file under <campaign>/notes/locations/ -> a fold of the #anchor's section (whole file
  without an anchor);
- a file or anchor that does not exist -> a visible "missing: <href>" fold, also reported;
- a file already open on the way down -> an "already open above" fold that jumps to it;
- anything else (stat blocks, maps, handouts, the web) -> a plain link; a relative file
  link whose target does not exist stays a plain link and is reported as broken.
Module citations fold the cited units, as in chapter mode. A heading starting "Already
played" and its content render as one closed fold.
"""
import html
import json
import os
import re
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt

from page import BookFolds, Section, page, style_refs
from render import Fold, _inline_text, render_blocks
from units import ModuleUnits

SECTION_ID = "view"
_GENERATED_RE = re.compile(r"\A(?:[ \t]*<!--.*?-->[ \t]*\n)+", re.S)
_MD = MarkdownIt("commonmark", {"html": False}).enable("table")


class Report(NamedTuple):
    folds: int
    missing: list
    unresolved: list
    name_only: int
    size_bytes: int
    broken: list  # plain file links whose target does not exist: "<href> (in <file>)"
    reached: list  # view files the page renders (index.md first), relative to the view folder


def _slug(text: str) -> str:
    """GitHub-style heading anchor: lowercase, punctuation dropped (except - and _), spaces -> -."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def _headings(md: str) -> list:
    """Top-level headings: [(first line, level, plain text, slug)], slugs de-duplicated -1, -2 …"""
    toks = _MD.parse(md)
    out, seen = [], {}
    for i, t in enumerate(toks):
        if t.type == "heading_open" and t.level == 0:
            text = _inline_text(toks[i + 1])
            base = _slug(text)
            n = seen.get(base, 0)
            seen[base] = n + 1
            out.append((t.map[0], int(t.tag[1]), text, base if n == 0 else f"{base}-{n}"))
    return out


def _section_end(heads: list, k: int, nlines: int) -> int:
    """First line after heading k's section: the next heading of the same or higher level."""
    lvl = heads[k][1]
    return next((h[0] for h in heads[k + 1 :] if h[1] <= lvl), nlines)


def section_of(md: str, anchor: str):
    """The section whose heading's GitHub slug is `anchor`, through the next heading of the
    same or higher level; None if no heading has that slug."""
    lines = md.splitlines(keepends=True)
    heads = _headings(md)
    for k, h in enumerate(heads):
        if h[3] == anchor:
            return "".join(lines[h[0] : _section_end(heads, k, len(lines))])
    return None


def _title(md: str, fallback: str) -> str:
    h = next((h for h in _headings(md) if h[1] == 1), None)
    return h[2] if h else fallback


class _Builder:
    def __init__(self, view_dir: Path, campaign_dir: Path, out_dir: Path, no_fold=frozenset()):
        self.view = Path(os.path.abspath(view_dir))
        self.out = Path(os.path.abspath(out_dir))
        self.locations = Path(os.path.abspath(campaign_dir)) / "notes" / "locations"
        self.tonight = Path(os.path.abspath(campaign_dir)) / "notes" / "session_prep" / self.view.parent.name
        self.no_fold = {Path(os.path.abspath(p)) for p in no_fold}
        refs = Path(campaign_dir) / "config" / "refs.yaml"
        self.books = BookFolds(ModuleUnits.from_refs(campaign_dir) if refs.exists() else ModuleUnits({}))
        self.missing: list = []
        self.broken: list = []
        self.reached: list = ["index.md"]
        self.n = 0  # fold-instance counter for cycle jump targets

    def _rel(self, path: Path) -> str:
        return os.path.relpath(path, self.view)

    def render_file(self, md: str, here: Path, chain: tuple, h2_ids: bool = False) -> str:
        """Render one file's Markdown. `chain` = ((path, anchor), fold token) of the open ancestors."""
        md = _GENERATED_RE.sub("", md)
        lines = md.splitlines(keepends=True)
        heads = _headings(md)
        out, start, k = [], 0, 0

        def flush(end):
            if end > start:
                out.append(self._blocks("".join(lines[start:end]), here, chain))

        while k < len(heads):
            line, lvl, text, slug = heads[k]
            if text.startswith("Already played"):
                flush(line)
                end = _section_end(heads, k, len(lines))
                body = self._blocks("".join(lines[line + 1 : end]), here, chain)
                out.append(
                    f'<details class="bk" data-kind="played"><summary>{html.escape(text)}</summary>{body}</details>'
                )
                start = end
                while k < len(heads) and heads[k][0] < end:
                    k += 1
                continue
            if h2_ids and lvl == 2:
                flush(line)
                rendered = self._blocks(lines[line], here, chain)
                out.append(rendered.replace("<h2>", f'<h2 id="{SECTION_ID}-h-{slug}">', 1))
                start = line + 1
            k += 1
        flush(len(lines))
        return "".join(out)

    def _blocks(self, md: str, here: Path, chain: tuple) -> str:
        return render_blocks(
            md,
            lambda href, text: self._link(href, here, chain),
            self.books.on_cite,
            self.books.group,
            lambda href: self._page_href(href, here),
        )

    @staticmethod
    def _is_file_link(href: str) -> bool:
        """False for an empty, same-page (#…), web, mail or other scheme link."""
        return bool(href) and not href.startswith("#") and not re.match(r"[A-Za-z][\w+.-]*:", href)

    def _page_href(self, href: str, here: Path) -> str:
        """A file link as written in `here`, made relative to the page's folder."""
        if not self._is_file_link(href):
            return href
        path, sep, anchor = href.partition("#")
        target = os.path.normpath(here.parent / unquote(path))
        return quote(os.path.relpath(target, self.out)) + sep + anchor

    def _missing(self, href: str, here: Path, why: str) -> Fold:
        entry = f"{href} (linked from {self._rel(here)}: {why})"
        if entry not in self.missing:
            self.missing.append(entry)
        return Fold("missing", f"missing: {href}", f"<p>{html.escape(why)}</p>")

    def _link(self, href: str, here: Path, chain: tuple):
        if not self._is_file_link(href):
            return None
        path, _, anchor = href.partition("#")
        target = Path(os.path.normpath(here.parent / unquote(path)))
        in_view = target.is_relative_to(self.view) and target.suffix == ".md"
        whole = in_view or (target.is_relative_to(self.tonight) and target.suffix == ".md"
                            and target not in self.no_fold)
        in_locations = target.is_relative_to(self.locations) and target.suffix == ".md"
        if not (whole or in_locations):
            if not target.exists():
                entry = f"{href} (in {self._rel(here)})"
                if entry not in self.broken:
                    self.broken.append(entry)
            return None
        if not target.is_file():
            return self._missing(href, here, "no such file")
        key = (target, "" if whole else anchor)
        for k, tok in chain:
            if k == key:
                dest = f"#@fold:{tok}@" if tok is not None else f"#{SECTION_ID}"
                return Fold(
                    "cycle",
                    f"{self._rel(target)} — already open above",
                    f'<p><a href="{dest}">Jump to it</a></p>',
                )
        md = target.read_text(encoding="utf-8")
        if in_locations and anchor:
            sec = section_of(md, anchor)
            if sec is None:
                return self._missing(href, here, f"no heading with anchor #{anchor}")
            label = f"Location: {_title(md, target.name)} › {_headings(sec)[0][2]}"
            md = sec
        elif in_locations:
            label = f"Location: {_title(md, target.name)}"
        else:
            label = f"{_title(md, target.stem)} ({self._rel(target)})"
        if in_view and self._rel(target) not in self.reached:
            self.reached.append(self._rel(target))
        self.n += 1
        tok = self.n
        body = self.render_file(md, target, chain + ((key, tok),))
        return Fold("location" if in_locations else "file", label, f"<!--fold:{tok}-->{body}")


_DETAILS_RE = re.compile(r"<details(?=[\s>])")
_MARK_RE = re.compile(r"<!--fold:(\d+)-->")


def _resolve_jumps(body: str) -> str:
    """Point every "already open above" jump at its ancestor fold's page id.

    page() numbers every <details> in document order as "<section id>-<n>"; the ancestor's
    marker sits right after its own <summary>, so n = the <details> opened before the marker.
    """
    ids = {}
    for m in _MARK_RE.finditer(body):
        ids[m.group(1)] = f"{SECTION_ID}-{len(_DETAILS_RE.findall(body, 0, m.start()))}"
    body = re.sub(r"#@fold:(\d+)@", lambda m: "#" + ids.get(m.group(1), SECTION_ID), body)
    return _MARK_RE.sub("", body)


def _planned(view_dir: Path, campaign_dir: Path) -> set:
    """Every scene's cards and branches in <view>/plan.json (gm-prep-view's plan), as
    absolute paths; empty without a plan."""
    f = Path(view_dir) / "plan.json"
    if not f.is_file():
        return set()
    plan = json.loads(f.read_text(encoding="utf-8"))
    return {Path(os.path.abspath(Path(campaign_dir) / rel))
            for s in plan.get("scenes", []) for rel in s.get("cards", []) + s.get("branches", [])}


def build_view(view_dir: Path, campaign_dir: Path, out_dir: "Path | None" = None, no_fold=frozenset()):
    """Render view_dir/index.md into the standalone page. Returns (html, Report).

    out_dir is the folder the page will be written to (default view_dir); every file link on
    the page is made relative to it. no_fold: files in tonight's session folder that stay
    plain links (gm-prep-view passes its scene cards and branches).
    """
    b = _Builder(view_dir, campaign_dir, out_dir or view_dir, set(no_fold) | _planned(view_dir, campaign_dir))
    index = b.view / "index.md"
    md = _GENERATED_RE.sub("", index.read_text(encoding="utf-8"))
    heads = _headings(md)
    title = _title(md, b.view.parent.name)
    if heads and heads[0][1] == 1:  # the page heading shows the title; drop the file's own
        lines = md.splitlines(keepends=True)
        md = "".join(lines[: heads[0][0]] + lines[heads[0][0] + 1 :])
    body = b.render_file(md, index, (((index, ""), None),), h2_ids=True)
    body = style_refs(_resolve_jumps(body))
    children = [(f"{SECTION_ID}-h-{h[3]}", h[2]) for h in _headings(md) if h[1] == 2]
    lede = (
        "Reading version of tonight's prep. Links to scene, reference and branch files and to "
        "location sections fold open in place; <b>From the book</b> opens cited module text word "
        "for word. Generated by gm-table-copy (table_copy.py view): rebuild it, never edit it."
    )
    doc = page(title, [Section(SECTION_ID, "Running order", body, children)], lede)
    rep = Report(
        folds=len(_DETAILS_RE.findall(doc)),
        missing=b.missing,
        unresolved=b.books.unresolved,
        name_only=b.books.name_only,
        size_bytes=len(doc.encode("utf-8")),
        broken=b.broken,
        reached=b.reached,
    )
    return doc, rep
