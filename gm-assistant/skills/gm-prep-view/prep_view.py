#!/usr/bin/env python3
"""Turn a session's master prep into a reading version (never hand-edited).

    prep_view.py plan <master.md> --campaign-dir C
    prep_view.py classify <master.md> <link-target> card|branch|plain --campaign-dir C
    prep_view.py draft-inputs <master.md> --campaign-dir C
    prep_view.py approve <master.md> <scene-slug> --campaign-dir C
    prep_view.py build <master.md> --campaign-dir C
    prep_view.py check <master.md> --campaign-dir C

`plan` reads the master into a scene plan, writes it to
<campaign>/notes/reading_copies/<master-stem>/view/plan.json and prints a short table for
the GM. Nothing is decided silently: every prep link in a scene that is neither a card nor
a branch is listed as "confirm".

Plan rules:
- First screen: the opening's "Don't pull forward", "Open alongside" and "Lines" entries, in
  master order (a `> **Label**` blockquote line, or a plain paragraph starting `**Label:**`),
  then "The Win Condition", "The Default Trajectory", "The Clever Play" (heading included; the
  name may be followed by one parenthetical: "The Win Condition (state plainly to yourself)").
- Opening reference: the rest of the opening (intro lines, the other labelled entries,
  "What I understood"), in order. `---` rules are dropped everywhere.
- Scenes: `## Scene <n> — <title>` and `## Beat <n> — <title>` sections, and `## Then: <title>`
  (label "then", slug scene-then-<words>). Cards: .md links under notes/session_prep/ in
  the section's first paragraph, excluding session masters (<8 digits>_chapter_*.md).
  Branches: such links elsewhere in the section, or inside a card, whose file lives in the
  master's own session folder (<master-stem>/). Any other prep link in the section (not a
  session master) is "unclassified", shown for GM confirmation. `classify` records the GM's
  ruling in <view>/merges/classify.json ({campaign-relative target: role}); plan applies it:
  card -> appended to the scene's cards (after the first paragraph's, in master order),
  branch -> a branch, plain -> a plain link, no longer listed.
- Scene and Beat headings need a digit-led label (`Scene 1`, `Scene 4L`, `Beat 2`); `Scene order …`
  is reference.
- Kind: no cards -> inline; cards, nothing after the first paragraph but lists, and every
  list item opens with a bold WHY / WHEN / Where / Ends / What it's for label -> copy;
  otherwise merge.
- Fingerprint (merge only): sha256 over each card's text in order, then the change text
  (the section without its heading), then (only if the scene has any) its classify rulings
  as JSON, joined with "\\n\\x00\\n".
- Every other `##` section -> reference, in master order (a repeated first-screen section too).
- Coverage: every non-blank master line except the H1 title and top-level `---` rules lands
  in exactly one plan block, or `plan` fails listing the lost lines.
- A branch file that does not exist is shown as "missing:" in the table, not an error.

Build (everything lands in <view> = notes/reading_copies/<master-stem>/view/):
- `draft-inputs` writes <view>/merges/<slug>.inputs.md for each merged scene without a
  current approval: the drafting rules, tonight's change text, each card's text, with every
  link already rewritten for the scene's place in <view>. Claude drafts <slug>.draft.md.
  Inputs that change remove the draft beside them (it was drafted from older inputs).
- `approve` (after the GM reviews the draft) refuses a draft from other inputs (fingerprint,
  or a draft older than its inputs file), one without the `# ` heading and `Rewritten from`
  line, one without the played-beat headings when the scene runs from a beat, and one that
  holds fewer of any ruling tag or link target than the change text and cards (the draft's
  `# ` heading line and its `Rewritten from` paragraph are not counted). Then it moves
  the draft to <view>/merges/<slug>.md and records, in <view>/merges/approved.json, the
  scene's current fingerprint and the sha256 of the approved text.
- `build` refuses (exit 2) while a merged scene lacks an approval matching today's
  fingerprint, or its approved text changed since approval. Otherwise it writes index.md
  (title, first screen, scene list, reference list), one file per scene (inline: the
  section; copy: the section and its cards, beats before "from beat N" under
  "### Already played (<card's session>)"; merge: the approved draft as is), each branch file under its own name, ref-opening.md and ref-<slug>.md, every
  one starting with the generated-file line and every relative link rewritten to reach the
  same target from its new place (branch links reach the in-view copy). Generated .md files
  from an earlier build that this one does not write are removed. Then gm-table-copy's
  build_view renders <view>/index.table.html; a link into tonight's session folder folds the
  whole file there, except a scene card or branch (those stay plain links).
- `check` exits 0 when every merged scene is approved under today's fingerprint with its
  approved text unchanged, and index.md and index.table.html are newer than the master, every
  card, branch, approved merge, merges/classify.json, and every folded notes/locations file and
  file in tonight's session folder; else 1, saying why.
- Links into another session's master are marked " *(earlier prep)*".
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal
from urllib.parse import quote, unquote

try:
    from markdown_it import MarkdownIt
except ModuleNotFoundError as exc:
    if exc.name != "markdown_it":
        raise
    sys.exit("prep_view.py needs markdown-it-py: ~/.venv/bin/python -m pip install markdown-it-py")

_MD = MarkdownIt("commonmark", {"html": False}).enable("table")

FIRST_SCREEN_QUOTES = ("don't pull forward", "open alongside", "lines")
FIRST_SCREEN_SECTIONS = ("The Win Condition", "The Default Trajectory", "The Clever Play")
OPENING_SLUG = "ref-opening"  # the rest of the opening, one reference file
COPY_LABELS = {"why", "when", "where", "ends", "what it's for"}

_SCENE_RE = re.compile(r"^(?:Scene|Beat)\s+(\d\w*)\b\s*(?:—|-|:)?\s*(.*)$|^(Then):\s*(.*)$")
_PAREN_TAIL_RE = re.compile(r"\s*\([^()]*\)$")
_FROM_BEAT_RE = re.compile(r"from beat (\d+) on")
_QUOTE_LABEL_RE = re.compile(r"^>\s*\*\*([^*]+?)\*\*")
_PLAIN_LABEL_RE = re.compile(r"^\*\*([^*]+?)(?::\*\*|\*\*:)")  # a plain `**Label:**` paragraph
_ITEM_LABEL_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\*\*([^*]+?)\*\*\s*(:?)")
_MASTER_RE = re.compile(r"^notes/session_prep/\d{8}_chapter_[^/]*\.md$")


@dataclass
class ScenePlan:
    n: str
    title: str
    slug: str
    section_md: str
    cards: list[str]
    branches: list[str]
    change_text: str
    from_beat: int | None
    kind: Literal["inline", "copy", "merge"]
    fingerprint: str | None
    unclassified: list[str] = field(default_factory=list)
    ruled: dict = field(default_factory=dict)  # the GM's classify rulings applied here


@dataclass
class RefPlan:
    title: str
    slug: str
    md: str


@dataclass
class Plan:
    title: str
    first_screen: list[str]
    scenes: list[ScenePlan]
    reference: list[RefPlan]
    opening_reference: list[str]


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _title_words(text: str, cut_dash: bool = False) -> str:
    """The title's words: markup and anything from the first '(' dropped; with cut_dash,
    also anything from a later ' — ' (a scene's "**— new**" tag)."""
    text = text.replace("**", "").replace("`", "").replace("*", "")
    text = text.split("(")[0]
    return text.split(" — ")[0] if cut_dash else text


def _norm_label(label: str) -> str:
    return label.replace("’", "'").strip().rstrip(".:").strip().lower()


def _first_screen_name(title: str) -> "str | None":
    """The first-screen section a `##` title names: the name, optionally followed by one
    parenthetical ("The Win Condition (state plainly to yourself)"); else None."""
    base = _PAREN_TAIL_RE.sub("", title, count=1)
    return base if base in FIRST_SCREEN_SECTIONS else None


def _block_text(lines: list[str], start: int, end: int, drop: set[int]) -> str:
    kept = [lines[i] for i in range(start, end) if i not in drop]
    return "\n".join(kept).strip("\n")


def _links(tokens) -> list[str]:
    out = []
    for tok in tokens:
        if tok.type == "link_open":
            out.append(tok.attrGet("href") or "")
        if tok.children:
            out.extend(_links(tok.children))
    return out


class _Resolver:
    def __init__(self, campaign_dir: Path, master: Path):
        self.campaign = campaign_dir.resolve()
        self.session_prep = self.campaign / "notes" / "session_prep"
        self.session_dir = master.resolve().parent / master.stem

    def prep_link(self, href: str, base: Path) -> str | None:
        """Campaign-relative path of an .md link under notes/session_prep/, else None."""
        if not href or re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("#"):
            return None
        path = unquote(href.split("#")[0])
        if not path.endswith(".md"):
            return None
        target = (base / path).resolve()
        if not target.is_relative_to(self.session_prep):
            return None
        return target.relative_to(self.campaign).as_posix()

    def is_master(self, rel: str) -> bool:
        return bool(_MASTER_RE.match(rel))

    def in_session(self, rel: str) -> bool:
        return (self.campaign / rel).is_relative_to(self.session_dir)


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _unique(slug: str, seen: set[str]) -> str:
    out, i = slug, 2
    while out in seen:
        out, i = f"{slug}-{i}", i + 1
    seen.add(out)
    return out


def _scene(n: str, title: str, section_md: str, body: str, slug: str, res: _Resolver, base: Path,
           rulings: dict) -> ScenePlan:
    tokens = _MD.parse(body)
    first_par = []
    rest = tokens
    if tokens and tokens[0].type == "paragraph_open":
        first_par, rest = tokens[:3], tokens[3:]
    first_text = body.splitlines()[tokens[0].map[0]:tokens[0].map[1]] if first_par else []

    cards = []
    for href in _links(first_par):
        rel = res.prep_link(href, base)
        if rel and not res.is_master(rel):
            cards.append(rel)
    cards = _dedupe(cards)

    branches, loose = [], []
    for href in _links(rest):
        rel = res.prep_link(href, base)
        if not rel or res.is_master(rel) or rel in cards:
            continue
        (branches if res.in_session(rel) else loose).append(rel)
    ruled = {rel: rulings[rel] for rel in _dedupe(loose) if rel in rulings}
    cards += [rel for rel, role in ruled.items() if role == "card" and rel not in cards]
    branches += [rel for rel, role in ruled.items() if role == "branch"]

    card_texts = []
    for rel in cards:
        path = res.campaign / rel
        if not path.is_file():
            raise FileNotFoundError(f"scene {n}: card {rel} does not exist")
        text = path.read_text(encoding="utf-8")
        card_texts.append(text)
        for href in _links(_MD.parse(text)):
            sub = res.prep_link(href, path.parent)
            if sub and not res.is_master(sub) and sub not in cards and res.in_session(sub):
                branches.append(sub)
    branches = [b for b in _dedupe(branches) if b not in cards]
    unclassified = [u for u in _dedupe(loose) if u not in branches and u not in cards and u not in ruled]

    lines = body.splitlines()
    only_lists = all(
        t.type in ("bullet_list_open", "ordered_list_open")
        for t in rest if t.level == 0 and t.nesting != -1
    )
    labels_only = only_lists and all(
        (m := _ITEM_LABEL_RE.match(lines[t.map[0]])) and _norm_label(m.group(1)) in COPY_LABELS
        for t in tokens if t.type == "list_item_open"
    )
    kind = "inline" if not cards else ("copy" if labels_only else "merge")
    beat = _FROM_BEAT_RE.search("\n".join(first_text))
    fingerprint = None
    if kind == "merge":
        parts = card_texts + [body]
        if ruled:  # only a scene with rulings: approvals of other scenes stay valid
            parts.append("classify: " + json.dumps(ruled, sort_keys=True))
        fingerprint = hashlib.sha256("\n\x00\n".join(parts).encode("utf-8")).hexdigest()
    return ScenePlan(
        n=n, title=title, slug=slug, section_md=section_md, cards=cards,
        branches=branches, change_text=body, from_beat=int(beat.group(1)) if beat else None,
        kind=kind, fingerprint=fingerprint, unclassified=unclassified, ruled=ruled,
    )


CLASSIFY_ROLES = ("card", "branch", "plain")


def _classify_file(master: Path, campaign_dir: Path) -> Path:
    return view_dir(master, campaign_dir) / "merges" / "classify.json"


def rulings(master: Path, campaign_dir: Path) -> dict:
    """The GM's classify rulings: {campaign-relative link target: card|branch|plain}."""
    f = _classify_file(master, campaign_dir)
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def plan(master: Path, campaign_dir: Path, ruled: "dict | None" = None) -> Plan:
    """The scene plan. `ruled` overrides the recorded classify rulings ({} = none applied)."""
    master = Path(master).resolve()
    res = _Resolver(Path(campaign_dir), master)
    if ruled is None:
        ruled = rulings(master, campaign_dir)
    text = master.read_text(encoding="utf-8")
    lines = text.splitlines()
    tokens = _MD.parse(text)
    top = [t for t in tokens if t.level == 0 and t.map and t.nesting != -1]
    hr_lines = {i for t in top if t.type == "hr" for i in range(*t.map)}
    h2 = [t for t in top if t.type == "heading_open" and t.tag == "h2"]
    titles = {t.map[0]: tokens[tokens.index(t) + 1].content for t in h2}
    opening_end = h2[0].map[0] if h2 else len(lines)

    h1_lines = {i for t in top if t.type == "heading_open" and t.tag == "h1" and t.map[0] < opening_end
                for i in range(*t.map)}
    first_quotes, opening_reference = _opening(lines[:opening_end], h1_lines | hr_lines)

    h1 = [t for t in top if t.type == "heading_open" and t.tag == "h1" and t.map[0] < opening_end]
    doc_title = tokens[tokens.index(h1[0]) + 1].content if h1 else master.stem

    named: dict[str, str] = {}
    scenes, reference = [], []
    seen: set[str] = {OPENING_SLUG}
    bounds = [t.map[0] for t in h2] + [len(lines)]
    for start, end in zip(bounds, bounds[1:]):
        title = titles[start]
        body = _block_text(lines, start + 1, end, hr_lines)
        md = _block_text(lines, start, end, hr_lines)
        sm = _SCENE_RE.match(title)
        name = _first_screen_name(title)
        if name and name not in named:
            named[name] = md
        elif sm:
            n, words = (sm.group(1), sm.group(2)) if sm.group(1) else ("then", sm.group(4))
            slug = _unique(f"scene-{_slugify(n)}-{_slugify(_title_words(words, cut_dash=True))}".rstrip("-"), seen)
            scenes.append(_scene(n, title, md, body, slug, res, master.parent, ruled))
        else:
            slug = _unique(f"ref-{_slugify(_title_words(title))}", seen)
            reference.append(RefPlan(title=title, slug=slug, md=md))

    first_screen = first_quotes + [named[t] for t in FIRST_SCREEN_SECTIONS if t in named]
    result = Plan(title=doc_title, first_screen=first_screen, scenes=scenes, reference=reference,
                  opening_reference=opening_reference)
    check_coverage([l for i, l in enumerate(lines) if i not in h1_lines | hr_lines], result)
    return result


class CoverageError(ValueError):
    """Some master line is missing from the plan, or placed more than once."""


def _counted(lines) -> Counter:
    return Counter(l for l in lines if l.strip())


def check_coverage(master_lines: list[str], p: Plan) -> None:
    """Every non-blank master line (H1 title and top-level `---` already removed) must
    appear in exactly one plan block."""
    blocks = (p.first_screen + p.opening_reference + [s.section_md for s in p.scenes]
              + [r.md for r in p.reference])
    want = _counted(master_lines)
    got = _counted(l for b in blocks for l in b.splitlines())
    lost, extra = want - got, got - want
    if lost or extra:
        msg = ["plan does not place every master line exactly once"]
        msg += [f"  lost: {l}" for l in lost.elements()]
        msg += [f"  placed twice: {l}" for l in extra.elements()]
        raise CoverageError("\n".join(msg))


def _opening(lines: list[str], skip: set[int]) -> tuple[list[str], list[str]]:
    """Split the opening (lines before the first `##`) into blocks by blank lines, a
    blockquote into one entry per `> **Label**` line. Lines in `skip` (the H1 title and
    `---` rules) are dropped; everything else, link reference definitions included, is kept
    verbatim. Returns (first-screen quote entries, opening reference blocks)."""
    chunks: list[tuple[bool, list[str]]] = []  # (is_quote, lines)
    current = None
    for i, line in enumerate(lines):
        if i in skip or not line.strip():
            current = None
            continue
        quote = line.lstrip().startswith(">")
        if quote and (_QUOTE_LABEL_RE.match(line) or current is None or not current[0]):
            current = (True, [])
            chunks.append(current)
        elif current is None:
            current = (False, [])
            chunks.append(current)
        current[1].append(line)
    first, rest = [], []
    for is_quote, chunk in chunks:
        m = (_QUOTE_LABEL_RE if is_quote else _PLAIN_LABEL_RE).match(chunk[0])
        (first if m and _norm_label(m.group(1)) in FIRST_SCREEN_QUOTES else rest).append("\n".join(chunk))
    return first, rest


def view_dir(master: Path, campaign_dir: Path) -> Path:
    return Path(campaign_dir) / "notes" / "reading_copies" / Path(master).stem / "view"


def _table(p: Plan, campaign_dir: Path) -> str:
    def short(paths, check=False):
        return ", ".join(("missing: " if check and not (Path(campaign_dir) / x).is_file() else "")
                         + Path(x).stem for x in paths) or "-"

    rows = [("scene", "kind", "from", "cards", "branches", "confirm (unclassified)")]
    for s in p.scenes:
        rows.append((s.slug, s.kind, str(s.from_beat or "-"), short(s.cards), short(s.branches, check=True),
                     short(s.unclassified)))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    out = ["  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
    shown = {_first_screen_name(b.splitlines()[0][3:]) for b in p.first_screen if b.startswith("## ")}
    missing = [t for t in FIRST_SCREEN_SECTIONS if t not in shown]
    out.append("")
    out.append(f"first screen: {len(p.first_screen)} blocks"
               + (f"; MISSING: {', '.join(missing)}" if missing else ""))
    out.append(f"opening reference: {len(p.opening_reference)} blocks; reference sections: {len(p.reference)}")
    out.append(f"scenes: {len(p.scenes)}; coverage: every master line placed exactly once")
    if any(s.unclassified for s in p.scenes):
        out.append("confirm: each unclassified link above is a prep file outside tonight's session "
                   "folder; the GM rules card, branch or plain link, recorded with "
                   "`classify <master> <target> card|branch|plain` (targets in plan.json), then re-run plan.")
    return "\n".join(out)


# ---- build: the reading version's files ------------------------------------------------

_TABLE_COPY = Path(__file__).resolve().parent.parent / "gm-table-copy"
_GENERATED_PREFIX = "<!-- gm-prep-view: generated from "
_SCHEME_RE = re.compile(r"^[A-Za-z][\w+.-]*:")
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_CODE_SPAN_RE = re.compile(r"(`+).*?(?<!`)\1(?!`)")
_INLINE_HREF_RE = re.compile(
    r"(\]\(\s*)(<[^>\n]*>|[^\s()<>]+)"
    r"((?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^)\n]*\)))?\s*\))?")  # title and closing paren
_EARLIER = " *(earlier prep)*"
_MASTER_NAME_RE = re.compile(r"\d{8}_chapter_[^/]*\.md")
_REF_DEF_RE = re.compile(r"^( {0,3}\[[^\]]+\]:[ \t]*)(<[^>\n]*>|\S+)")
_BEATS_HEADING = "beats, in order"


def header(master: Path) -> str:
    return f"{_GENERATED_PREFIX}{Path(master).resolve()}; do not edit -->"


def _earlier_master(target: Path, master: "Path | None") -> bool:
    """True for another session's master prep (notes/session_prep/<8 digits>_chapter_*.md)."""
    return (master is not None and target != Path(os.path.abspath(master))
            and bool(_MASTER_NAME_RE.fullmatch(target.name))
            and target.parent.name == "session_prep" and target.parent.parent.name == "notes")


def relink(md: str, src: Path, dst: Path, moved: dict, master: "Path | None" = None) -> str:
    """Rewrite every relative link in `md` (written in file `src`) so it resolves from file
    `dst` to the same target; a target in `moved` (absolute path -> its in-view copy) points
    at the copy. Web, mail, other-scheme and #-only links, and code, are left alone. Given
    tonight's `master`, an inline link to an earlier session's master is followed by
    " *(earlier prep)*" (once)."""
    src_dir, dst_dir = Path(os.path.abspath(src)).parent, Path(os.path.abspath(dst)).parent

    def target_of(href: str) -> "Path | None":
        raw = href[1:-1] if href.startswith("<") else href
        path = raw.partition("#")[0]
        if not path or _SCHEME_RE.match(raw):
            return None
        return Path(os.path.normpath(src_dir / unquote(path)))

    def fix(href: str) -> str:
        bracketed = href.startswith("<")
        raw = href[1:-1] if bracketed else href
        _, sep, anchor = raw.partition("#")
        target = target_of(href)
        if target is None:
            return href
        rel = os.path.relpath(moved.get(target, target), dst_dir)
        return f"<{rel}{sep}{anchor}>" if bracketed else quote(rel, safe="/!$&'*+,;=:@-._~") + sep + anchor

    def inline(chunk: str) -> str:
        def one(m):
            out = m.group(1) + fix(m.group(2)) + (m.group(3) or "")
            target = target_of(m.group(2))
            if (m.group(3) and target is not None and _earlier_master(target, master)
                    and not chunk.startswith(_EARLIER, m.end())):
                out += _EARLIER
            return out
        return _INLINE_HREF_RE.sub(one, chunk)

    out, fence = [], None
    for line in md.splitlines(keepends=True):
        m = _FENCE_RE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            out.append(line)
            continue
        if m:
            fence = m.group(1)
            out.append(line)
            continue
        line = _REF_DEF_RE.sub(lambda d: d.group(1) + fix(d.group(2)), line)
        parts, last = [], 0
        for span in _CODE_SPAN_RE.finditer(line):
            parts.append(inline(line[last:span.start()]))
            parts.append(span.group(0))
            last = span.end()
        parts.append(inline(line[last:]))
        out.append("".join(parts))
    return "".join(out)


def fold_played(md: str, from_beat: int, session: str) -> "str | None":
    """Move the items numbered below `from_beat` of the numbered list under the card's
    "Beats, in order" heading under `### Already played (<session>)`, closed off by a
    `### From beat <n>` heading just before the remaining beats. None if there is no such list."""
    tokens = _MD.parse(md)
    lines = md.splitlines(keepends=True)
    for i, t in enumerate(tokens):
        if not (t.type == "heading_open" and t.level == 0
                and tokens[i + 1].content.strip().lower().startswith(_BEATS_HEADING)):
            continue
        lvl = int(t.tag[1])
        for lst in tokens[i + 3:]:
            if lst.type == "heading_open" and lst.level == 0 and int(lst.tag[1]) <= lvl:
                return None
            if lst.type == "ordered_list_open" and lst.level == 0:
                break
        else:
            return None
        items = [x for x in tokens if x.type == "list_item_open" and x.level == 1
                 and lst.map[0] <= x.map[0] < lst.map[1]]
        starts = [x.map[0] for x in items] + [lst.map[1]]
        first = int(lst.attrGet("start") or 1)  # ordinals, not the written markers ("1. 1. 1.")
        played, rest = [], []
        for k, (a, b) in enumerate(zip(starts, starts[1:])):
            (played if first + k < from_beat else rest).extend(lines[a:b])
        if not played:
            return md
        if rest and not rest[-1].endswith("\n"):
            rest[-1] += "\n"
        block = ([f"### Already played ({session})\n", "\n"] + played
                 + ["\n", f"### From beat {from_beat}\n", "\n"] + rest)
        return "".join(lines[:lst.map[0]] + block + lines[lst.map[1]:])
    return None


_FP_LINE = "<!-- drafted from inputs fingerprint {} -->"
_FP_RE = re.compile(r"^<!-- drafted from inputs fingerprint ([0-9a-f]{64}) -->$", re.M)


def _is_generated(path: Path) -> bool:
    with open(path, "rb") as fh:
        return fh.readline().startswith(_GENERATED_PREFIX.encode())


class Unapproved(Exception):
    """Merged scenes without an approval matching the current plan (args[0]), or whose
    approved text changed since the GM approved it (args[1])."""


def _merges_dir(vdir: Path) -> Path:
    return vdir / "merges"


def _approvals(vdir: Path) -> dict:
    f = _merges_dir(vdir) / "approved.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def _approved_inputs(entry) -> "str | None":
    """An approval's inputs fingerprint; an old entry is the bare fingerprint string."""
    return entry.get("inputs") if isinstance(entry, dict) else entry


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unapproved(p: Plan, vdir: Path) -> list[str]:
    """Slugs of merge scenes with no approved file, or approved under other inputs."""
    ok = _approvals(vdir)
    return [s.slug for s in p.scenes if s.kind == "merge"
            and (_approved_inputs(ok.get(s.slug)) != s.fingerprint
                 or not (_merges_dir(vdir) / f"{s.slug}.md").is_file())]


def text_changed(p: Plan, vdir: Path) -> list[str]:
    """Slugs of approved merge scenes whose approved file is not the text the GM approved
    (an old approval without a text hash counts: the text is unknown)."""
    ok, stale = _approvals(vdir), set(unapproved(p, vdir))
    return [s.slug for s in p.scenes if s.kind == "merge" and s.slug not in stale
            and (not isinstance(ok[s.slug], dict)
                 or ok[s.slug].get("text") != _sha(_merges_dir(vdir) / f"{s.slug}.md"))]


TEXT_CHANGED = "approved text changed since approval: {} — back to the GM"


def _branch_names(p: Plan, campaign: Path) -> dict:
    """Every scene's branch file (absolute path) -> its file name in the view folder."""
    taken = {"index.md", f"{OPENING_SLUG}.md"} | {f"{s.slug}.md" for s in p.scenes} | {f"{r.slug}.md" for r in p.reference}
    out = {}
    for rel in _dedupe([b for s in p.scenes for b in s.branches]):
        name, stem, i = Path(rel).name, Path(rel).stem, 2
        while name in taken:
            name, i = f"{stem}-{i}.md", i + 1
        taken.add(name)
        out[campaign / rel] = name
    return out


def _session_of(card_rel: str) -> str:
    return Path(card_rel).parent.name


def _scene_heading(s: ScenePlan) -> str:
    return f"# {s.title}"


def _rules(s: ScenePlan, master: Path, dst: Path, campaign: Path) -> list[str]:
    cards = ", ".join(f"[{Path(c).stem}]({quote(os.path.relpath(campaign / c, dst.parent), safe='/._-~')})"
                      for c in s.cards)
    rules = [
        f"- Write the result to `{s.slug}.draft.md` beside this file. Its first line is "
        f"`{_scene_heading(s)}`; the next is `Rewritten from {cards} for {master.stem}; changes: …` "
        "(tonight's changes, briefly).",
        "- Keep the master section's labelled lines (Where, Lines, Run, WHY, WHEN, What it's for, Resume "
        "state, Ends) verbatim at the top of the draft, under the heading.",
        "- Work each of tonight's changes into the beat it names.",
        "- Keep every ruling tag (`[RULED …]`, `[GM …]`, `[TABLE …]`, `[OVERLAY]`, `[OPEN]`, `[MODULE …]`, "
        "`[§…]`) exactly as written, where it is.",
        "- Change no other wording. Never drop a beat, a tag or a link: `approve` refuses a draft that "
        "holds fewer of any tag or link target than the changes and cards below.",
        "- A change you cannot place goes in a `**Changes not placed:**` list at the top, under the "
        "\"Rewritten from\" line.",
        "- Links below are already relative to the scene's place in the reading version: copy them as they are.",
    ]
    if len(s.cards) > 1:
        rules.append("- One file: the cards in order, each with its changes worked in.")
    if s.from_beat:
        session = _session_of(s.cards[0])
        rules.append(
            f"- From beat {s.from_beat} on: the beats numbered below {s.from_beat} were already played "
            f"({session}). Keep them, unchanged, under a heading `### Already played ({session})` placed "
            f"just before beat {s.from_beat}, and put a heading `### From beat {s.from_beat}` right before "
            f"beat {s.from_beat}, so the fold closes there.")
    return rules


def draft_inputs(master: Path, campaign_dir: Path) -> "tuple[list[Path], list[Path]]":
    """Write <view>/merges/<slug>.inputs.md for every merge scene without a current approval
    (or whose approved text changed). A draft beside inputs that change is superseded and
    removed. Returns (inputs files, removed drafts); an unchanged inputs file is left as is,
    and so is its draft."""
    master, campaign = Path(master).resolve(), Path(campaign_dir).resolve()
    p = plan(master, campaign)
    vdir = view_dir(master, campaign)
    moved = {k: vdir / v for k, v in _branch_names(p, campaign).items()}
    todo = set(unapproved(p, vdir)) | set(text_changed(p, vdir))
    written, removed = [], []
    for s in p.scenes:
        if s.slug not in todo:
            continue
        dst = vdir / f"{s.slug}.md"
        out = [header(master), _FP_LINE.format(s.fingerprint), "", f"# Draft inputs: {s.title}", "",
               "## Drafting rules", "", *_rules(s, master, dst, campaign), "",
               "## Tonight's changes (the master's section)", "",
               relink(s.change_text, master, dst, moved, master=master).rstrip("\n"), ""]
        for rel in s.cards:
            text = (campaign / rel).read_text(encoding="utf-8")
            out += [f"## Card: {rel}", "", relink(text, campaign / rel, dst, moved, master=master).rstrip("\n"), ""]
        f = _merges_dir(vdir) / f"{s.slug}.inputs.md"
        text = "\n".join(out)
        written.append(f)
        if f.is_file() and f.read_text(encoding="utf-8") == text:
            continue
        draft = _merges_dir(vdir) / f"{s.slug}.draft.md"
        if draft.exists():
            draft.unlink()
            removed.append(draft)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return written, removed


_TAG_RE = re.compile(r"\[(?:RULED|GM|TABLE|OVERLAY|OPEN|MODULE)\b[^\]\n]*\]|\[§[^\]\n]*\]")


def _link_targets(md: str, here: Path, moved: dict) -> Counter:
    """Every link in `md` (written in file `here`) by target: (absolute path, anchor) for a
    relative file link (a moved file counts as its in-view copy), else the href as written."""
    out = Counter()
    for href in _links(_MD.parse(md)):
        path, _, anchor = href.partition("#")
        if not path or _SCHEME_RE.match(href):
            out[href] += 1
            continue
        target = Path(os.path.normpath(Path(os.path.abspath(here)).parent / unquote(path)))
        out[(moved.get(target, target), unquote(anchor))] += 1
    return out


def _without_draft_header(draft_md: str) -> str:
    """The draft without its first-line `# ` heading and the paragraph its first
    `Rewritten from …` line opens (through the next blank line: a wrapped line counts too)."""
    lines = draft_md.splitlines(keepends=True)
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    k = next((i for i, l in enumerate(lines) if l.startswith("Rewritten from ")), None)
    if k is None:
        return "".join(lines)
    end = next((i for i in range(k + 1, len(lines)) if not lines[i].strip()), len(lines))
    return "".join(lines[:k] + lines[end:])


def missing_from_draft(s: ScenePlan, draft_md: str, master: Path, campaign: Path, vdir: Path,
                       moved: dict) -> list[str]:
    """Every ruling tag and link target in the change text and the cards that the draft holds
    fewer times than they do, one line each. The draft's `# ` heading line and its
    `Rewritten from …` line are not counted: links there do not stand in for the master's."""
    draft_md = _without_draft_header(draft_md)
    sources = [(s.change_text, master)] + [((campaign / c).read_text(encoding="utf-8"), campaign / c)
                                          for c in s.cards]
    tags = Counter(t for text, _ in sources for t in _TAG_RE.findall(text))
    links = sum((_link_targets(text, here, moved) for text, here in sources), Counter())
    out = [f"missing tag: {t}" for t in (tags - Counter(_TAG_RE.findall(draft_md))).elements()]
    for key in (links - _link_targets(draft_md, vdir / f"{s.slug}.md", moved)).elements():
        if isinstance(key, str):
            out.append(f"missing link: {key}")
        else:
            out.append(f"missing link: {os.path.relpath(key[0], vdir)}" + (f"#{key[1]}" if key[1] else ""))
    return out


def approve(master: Path, slug: str, campaign_dir: Path) -> Path:
    """Move <slug>.draft.md to <slug>.md and record the scene's current fingerprint."""
    master, campaign = Path(master).resolve(), Path(campaign_dir).resolve()
    p = plan(master, campaign)
    s = next((s for s in p.scenes if s.slug == slug), None)
    if s is None or s.kind != "merge":
        raise ValueError(f"{slug} is not a merged scene in this plan")
    mdir = _merges_dir(view_dir(master, campaign))
    draft = mdir / f"{slug}.draft.md"
    if not draft.is_file():
        raise FileNotFoundError(f"no draft to approve: {draft}")
    inputs = mdir / f"{slug}.inputs.md"
    drafted_from = _FP_RE.search(inputs.read_text(encoding="utf-8")) if inputs.is_file() else None
    if not drafted_from or drafted_from.group(1) != s.fingerprint:
        raise ValueError(f"{slug}: inputs changed since draft-inputs; re-run draft-inputs and redraft")
    if draft.stat().st_mtime < inputs.stat().st_mtime:
        raise ValueError(f"{draft} is older than its inputs ({inputs.name}): it was drafted from older "
                         "inputs; redraft it from the current inputs file")
    draft_md = draft.read_text(encoding="utf-8")
    lines = draft_md.splitlines()
    if not (lines and lines[0].startswith("# ") and any(l.startswith("Rewritten from ") for l in lines)):
        raise ValueError(f"{draft} must start with a `# ` scene heading and carry a `Rewritten from …` line")
    if s.from_beat:
        need = [h for h in ("### Already played (", "### From beat ") if not any(l.startswith(h) for l in lines)]
        if need:
            raise ValueError(f"{draft}: the scene runs from beat {s.from_beat}, so the draft needs the "
                             f"headings {' and '.join(f'`{h}…`' for h in need)}")
    vdir = mdir.parent
    moved = {k: vdir / v for k, v in _branch_names(p, campaign).items()}
    lost = missing_from_draft(s, draft_md, master, campaign, vdir, moved)
    if lost:
        raise ValueError(f"{draft} drops what the changes and cards hold; put back:\n  " + "\n  ".join(lost))
    approvals = _approvals(vdir)
    final = mdir / f"{slug}.md"
    os.replace(draft, final)
    approvals[slug] = {"inputs": s.fingerprint, "text": _sha(final)}
    (mdir / "approved.json").write_text(json.dumps(approvals, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return final


def classify(master: Path, target: str, role: str, campaign_dir: Path) -> Path:
    """Record the GM's ruling on an unclassified link in <view>/merges/classify.json."""
    master, campaign = Path(master).resolve(), Path(campaign_dir).resolve()
    if role not in CLASSIFY_ROLES:
        raise ValueError(f"role must be one of {', '.join(CLASSIFY_ROLES)}, not {role!r}")
    t = Path(target)
    rel = (t.resolve().relative_to(campaign) if t.is_absolute() else t).as_posix()
    loose = _dedupe([u for s in plan(master, campaign, ruled={}).scenes for u in s.unclassified])
    if rel not in loose:
        raise ValueError(f"{rel} is not an unclassified link in {master.name}'s scenes; "
                         f"unclassified: {', '.join(loose) or 'none'}")
    f = _classify_file(master, campaign)
    data = rulings(master, campaign)
    data[rel] = role
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return f


def _promote(section_md: str) -> str:
    """A `## ` section heading becomes the file's `# ` title."""
    return section_md[1:] if section_md.startswith("## ") else section_md


def _scene_file(s: ScenePlan, master: Path, campaign: Path, vdir: Path, moved: dict) -> str:
    dst = vdir / f"{s.slug}.md"
    if s.kind == "merge":
        return (_merges_dir(vdir) / f"{s.slug}.md").read_text(encoding="utf-8")
    parts = [relink(_promote(s.section_md), master, dst, moved, master=master).rstrip("\n")]
    folded = not s.from_beat
    for rel in s.cards:
        text = relink((campaign / rel).read_text(encoding="utf-8"), campaign / rel, dst, moved, master=master)
        if not folded:
            done = fold_played(text, s.from_beat, _session_of(rel))
            if done is not None:
                text, folded = done, True
        parts.append(text.rstrip("\n"))
    if not folded:
        print(f"warning: {s.slug}: from beat {s.from_beat} on, but no card has a numbered "
              "\"Beats, in order\" list; no beats folded", file=sys.stderr)
    return "\n\n".join(parts) + "\n"


def _link_text(title: str) -> str:
    """A title as link text: its square brackets escaped, so the link stays one link."""
    return title.replace("[", "\\[").replace("]", "\\]")


def _index(p: Plan, master: Path, vdir: Path, moved: dict) -> str:
    dst = vdir / "index.md"
    out = [f"# {p.title}"] + [relink(b, master, dst, moved, master=master).rstrip("\n") for b in p.first_screen]
    marks = {"merge": " — merged", "copy": " — carried", "inline": ""}
    out += ["## Scenes", "\n".join(f"- [{_link_text(s.title)}]({s.slug}.md){marks[s.kind]}" for s in p.scenes)]
    refs = ([f"- [Opening]({OPENING_SLUG}.md)"] if p.opening_reference else [])
    refs += [f"- [{_link_text(r.title)}]({r.slug}.md)" for r in p.reference]
    out += ["## Reference (read once)", "\n".join(refs)]
    return "\n\n".join(out) + "\n"


def write_view(p: Plan, master: Path, campaign: Path) -> list[Path]:
    """Write index.md, the scene, branch and reference files; remove generated .md files a
    previous build wrote that this one does not. Every file starts with the generated line."""
    vdir = view_dir(master, campaign)
    vdir.mkdir(parents=True, exist_ok=True)
    names = _branch_names(p, campaign)
    moved = {k: vdir / v for k, v in names.items()}
    files: dict[str, str] = {"index.md": _index(p, master, vdir, moved)}
    for s in p.scenes:
        files[f"{s.slug}.md"] = _scene_file(s, master, campaign, vdir, moved)
    for src, name in names.items():
        if src.is_file():
            files[name] = relink(src.read_text(encoding="utf-8"), src, vdir / name, moved, master=master)
        else:
            print(f"warning: branch file missing: {src.relative_to(campaign)}", file=sys.stderr)
    if p.opening_reference:
        dst = vdir / f"{OPENING_SLUG}.md"
        files[dst.name] = "\n\n".join(["# Opening"] + [relink(b, master, dst, moved, master=master).rstrip("\n")
                                                        for b in p.opening_reference]) + "\n"
    for r in p.reference:
        dst = vdir / f"{r.slug}.md"
        files[dst.name] = relink(_promote(r.md), master, dst, moved, master=master).rstrip("\n") + "\n"
    clash = [n for n in files if (vdir / n).exists() and not _is_generated(vdir / n)]
    if clash:
        raise FileExistsError(f"refusing to overwrite files in {vdir} not written by gm-prep-view: "
                              + ", ".join(clash))
    for old in vdir.glob("*.md"):
        if old.name not in files and _is_generated(old):
            old.unlink()
    line = header(master)
    for name, text in files.items():
        (vdir / name).write_text(f"{line}\n{text}", encoding="utf-8")
    return [vdir / n for n in files]


def build(master: Path, campaign_dir: Path):
    """Write the reading version and its page. Returns (page path, Report, unreached: the
    written view files the page never renders). Raises Unapproved when a merged scene lacks
    an approval matching the current plan, or its approved text changed since approval."""
    master, campaign = Path(master).resolve(), Path(campaign_dir).resolve()
    p = plan(master, campaign)
    vdir = view_dir(master, campaign)
    stale, changed = unapproved(p, vdir), text_changed(p, vdir)
    if stale or changed:
        raise Unapproved(stale, changed)
    written = write_view(p, master, campaign)
    sys.path.insert(0, str(_TABLE_COPY))
    from view import build_view

    doc, rep = build_view(vdir, campaign, no_fold=_handled(p, campaign))
    out = vdir / "index.table.html"
    out.write_text(doc, encoding="utf-8")
    unreached = [f.name for f in written if f.name not in rep.reached]
    return out, rep, unreached


def _handled(p: Plan, campaign: Path) -> set:
    """Every scene's cards and branches (absolute paths): the reading version already handles
    them (a card is the merge's original, a branch folds through its in-view copy), so the
    page never folds the original file."""
    return {campaign / x for s in p.scenes for x in s.cards + s.branches}


def _folded_files(vdir: Path, campaign: Path, skip: "set | frozenset" = frozenset()) -> list[Path]:
    """The files outside the view folder that the page folds: notes/locations/*.md and the
    .md files in tonight's session folder (notes/session_prep/<master-stem>/) not in `skip`,
    linked from a generated view file, or from such a file in turn."""
    folds = (campaign / "notes" / "locations", campaign / "notes" / "session_prep" / vdir.parent.name)
    todo = [f for f in sorted(vdir.glob("*.md")) if _is_generated(f)]
    seen: list[Path] = []
    while todo:
        f = todo.pop(0)
        for href in _links(_MD.parse(f.read_text(encoding="utf-8"))):
            path = href.partition("#")[0]
            if not path or _SCHEME_RE.match(href):
                continue
            target = Path(os.path.normpath(f.parent / unquote(path)))
            if (target.suffix == ".md" and any(target.is_relative_to(d) for d in folds) and target.is_file()
                    and not (target.is_relative_to(folds[1]) and target in skip)
                    and target not in seen):
                seen.append(target)
                todo.append(target)
    return seen


def check(master: Path, campaign_dir: Path) -> list[str]:
    """Why the reading version is not current; empty if it is. Writes nothing."""
    master, campaign = Path(master).resolve(), Path(campaign_dir).resolve()
    p = plan(master, campaign)
    vdir = view_dir(master, campaign)
    out = [f"merge not approved for the current inputs: {slug}" for slug in unapproved(p, vdir)]
    out += [TEXT_CHANGED.format(slug) for slug in text_changed(p, vdir)]
    built_files = [vdir / "index.md", vdir / "index.table.html"]
    absent = [f.name for f in built_files if not f.is_file()]
    if absent:
        return out + [f"not built: no {' and no '.join(absent)}"]
    built = min(f.stat().st_mtime for f in built_files)
    inputs = [master] + [campaign / x for s in p.scenes for x in s.cards + s.branches]
    inputs += [_merges_dir(vdir) / f"{s.slug}.md" for s in p.scenes if s.kind == "merge"]
    inputs += _folded_files(vdir, campaign, _handled(p, campaign))
    for f in _dedupe(inputs):
        if f.is_file() and f.stat().st_mtime > built:
            out.append(f"changed since the last build: {os.path.relpath(f, campaign)}")
    ruled = _classify_file(master, campaign)
    if ruled.is_file() and ruled.stat().st_mtime > built:
        out.append(f"link rulings changed since the last build: {os.path.relpath(ruled, campaign)}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def command(name, help):
        c = sub.add_parser(name, help=help)
        c.add_argument("master", help="the session's master prep .md")
        if name == "approve":
            c.add_argument("slug", help="the merged scene's slug, e.g. scene-3-the-fork")
        if name == "classify":
            c.add_argument("target", help="the link's target, campaign-relative "
                                          "(as the plan table's confirm column lists it in plan.json)")
            c.add_argument("role", choices=CLASSIFY_ROLES, help="the GM's ruling")
        c.add_argument("--campaign-dir", required=True, help="the campaign folder")

    command("plan", "read the master into a scene plan (plan.json)")
    command("classify", "record the GM's ruling on an unclassified link: card, branch or plain")
    command("draft-inputs", "write each unapproved merged scene's drafting inputs")
    command("approve", "approve a merged scene's draft under its current inputs")
    command("build", "write the reading version and index.table.html")
    command("check", "exit 0 if the reading version is current, 1 if not; writes nothing")
    args = ap.parse_args(argv)

    master = Path(args.master).resolve()
    campaign = Path(args.campaign_dir)
    try:
        if args.cmd == "plan":
            return _cmd_plan(master, campaign)
        if args.cmd == "classify":
            print(f"{args.target}: {args.role}; recorded in {classify(master, args.target, args.role, campaign)}")
            print("re-run plan to see the scene with this ruling applied")
            return
        if args.cmd == "draft-inputs":
            written, removed = draft_inputs(master, campaign)
            for d in removed:
                print(f"removed {d}: superseded, it was drafted from older inputs")
            for f in written:
                print(f"inputs: {f}")
            print(f"{len(written)} merged scene(s) to draft" if written else "every merged scene is approved")
            return
        if args.cmd == "approve":
            print(f"approved {approve(master, args.slug, campaign)}")
            return
        if args.cmd == "build":
            out, rep, unreached = build(master, campaign)
            print(f"{out}: {rep.folds} folds, {len(rep.missing)} missing, {len(rep.unresolved)} unresolved, "
                  f"{rep.name_only} name-only cite(s), {len(rep.broken)} broken, {len(unreached)} unreached, "
                  f"{rep.size_bytes} bytes")
            for m in rep.missing:
                print(f"  missing: {m}")
            if rep.unresolved:
                print(f"  unresolved module ids (left as tags): {', '.join(rep.unresolved)}")
            for x in rep.broken:
                print(f"  broken link: {x}")
            for name in unreached:
                print(f"  unreached: {name}")
            return
        reasons = check(master, campaign)
        for r in reasons:
            print(r)
        if reasons:
            sys.exit(1)
        print("current")
    except Unapproved as exc:
        stale, changed = exc.args[0], (exc.args[1] if len(exc.args) > 1 else [])
        if stale:
            print("prep_view.py: refusing to build; merged scenes need an approved draft "
                  f"(draft-inputs, then approve): {', '.join(stale)}", file=sys.stderr)
        for slug in changed:
            print(f"prep_view.py: refusing to build; {TEXT_CHANGED.format(slug)}", file=sys.stderr)
        sys.exit(2)
    except (FileNotFoundError, FileExistsError, ValueError) as exc:
        sys.exit(f"prep_view.py: {exc}")


def _cmd_plan(master: Path, campaign: Path):
    p = plan(master, campaign)
    out_dir = view_dir(master, campaign)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = {"_generated": f"gm-prep-view: generated from {master}; do not edit", **asdict(p)}
    (out_dir / "plan.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(_table(p, campaign))
    print(f"\nwrote {out_dir / 'plan.json'}")


if __name__ == "__main__":
    main()
