#!/usr/bin/env python3
"""Read-only tool for a sandbox's actor-moves table (docs/arcs/sandboxes/<place>-moves.md).

Deterministic, stdlib only. It never writes a file. See
gm-assistant/working/arc-tracking/MOVES-DESIGN.md.
"""
import argparse, dataclasses, glob, json, os, re, sys
from dataclasses import dataclass, field
from typing import Callable, Literal, Optional

NONE_CELLS = {"", "—", "-", "--"}

COLUMNS = ["id", "actor", "move", "aim", "where", "trigger", "default", "present",
           "elsewhere", "reacts_to", "outcomes", "knows", "commit", "state", "tag"]
LIST_SEPS = {"reacts_to": ",", "knows": ",", "outcomes": "·"}


@dataclass
class Move:
    id: str
    actor: str
    move: str
    aim: str
    where: str
    trigger: str
    default: str
    present: str
    elsewhere: str
    reacts_to: list[str]
    outcomes: list[str]
    knows: list[str]
    commit: str
    state: str
    tag: str
    path: str = ""
    line: int = 0


@dataclass
class MovesFile:
    sandbox: str
    places: dict[str, str] = field(default_factory=dict)
    party_choices: dict[str, str] = field(default_factory=dict)
    moves: list[Move] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def split_row(line):
    """Split a markdown table row into stripped cells. `\\|` is a literal pipe."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells = re.split(r"(?<!\\)\|", s)
    return [c.replace("\\|", "|").strip() for c in cells]


def split_list(cell, sep):
    if cell.strip() in NONE_CELLS:
        return []
    return [p.strip() for p in cell.split(sep) if p.strip()]


def _sections(lines):
    """Yield (heading, [(lineno, text)]) for each `## ` section."""
    heading, rows = None, []
    for n, text in enumerate(lines, 1):
        if text.startswith("## "):
            if heading is not None:
                yield heading, rows
            heading, rows = text[3:].strip(), []
        elif heading is not None:
            rows.append((n, text))
    if heading is not None:
        yield heading, rows


_SEP_ROW = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")


def _table_rows(rows):
    """Data rows of the first table in a section: skips the header and `|---|` rows."""
    out, seen_header = [], False
    for n, text in rows:
        if not text.lstrip().startswith("|"):
            continue
        if not seen_header:
            seen_header = True
            continue
        if _SEP_ROW.match(text):
            continue
        out.append((n, split_row(text)))
    return out


def _read(path, errors):
    """Lines of a file, or [] after recording `<path>: cannot read (<reason>)`."""
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().splitlines()
    except UnicodeDecodeError:
        errors.append(f"{path}: cannot read (not UTF-8)")
    except OSError as e:
        errors.append(f"{path}: cannot read ({e.strerror or e})")
    return []


def parse_moves_file(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    sandbox = stem[:-len("-moves")] if stem.endswith("-moves") else stem
    mf = MovesFile(sandbox=sandbox)
    lines = _read(path, mf.errors)

    for heading, rows in _sections(lines):
        key = heading.lower()
        if key == "places":
            width, target = 3, mf.places
        elif key == "party choices":
            width, target = 4, mf.party_choices
        elif key == "moves":
            width, target = len(COLUMNS), None
        else:
            continue
        for n, cells in _table_rows(rows):
            if len(cells) != width:
                mf.errors.append(f"{path}:{n}: expected {width} cells, got {len(cells)}")
                continue
            if target is not None:
                if cells[0] in target:
                    what = "place" if key == "places" else "party choice"
                    mf.errors.append(f"{path}:{n}: duplicate {what} {cells[0]!r}")
                target[cells[0]] = cells[2] if key == "party choices" else cells[1]
                continue
            vals = dict(zip(COLUMNS, cells))
            for col, sep in LIST_SEPS.items():
                vals[col] = split_list(vals[col], sep)
            mf.moves.append(Move(path=path, line=n, **vals))
    return mf


@dataclass
class Term:
    kind: Literal["day", "after", "party", "when"]
    arg: str
    token: Optional[str]


def parse_trigger(s):
    """Parse a trigger cell: terms joined by ` & `."""
    terms = []
    for raw in s.split(" & "):
        t = raw.strip()
        m = re.fullmatch(r"(day|after|party|when):(.+)", t)
        if not m:
            raise ValueError(f"bad trigger term {t!r}")
        kind, arg = m.group(1), m.group(2).strip()
        token = None
        if kind == "day":
            if not re.fullmatch(r"\d+", arg):
                raise ValueError(f"bad trigger term {t!r}")
        elif kind == "after" and "=" in arg:
            arg, token = (x.strip() for x in arg.split("=", 1))
            if not arg or not token:
                raise ValueError(f"bad trigger term {t!r}")
        elif not arg:
            raise ValueError(f"bad trigger term {t!r}")
        terms.append(Term(kind, arg, token))
    return terms


@dataclass
class State:
    kind: Literal["pending", "fired", "fired-offscreen", "held", "changed", "dead"]
    chapter: Optional[int]
    day: Optional[int]
    token: Optional[str]
    committed: bool


_STATE_KIND = re.compile(r"(pending|fired\s+offscreen|fired|held|changed|dead)(?=\s|\[|\(|$)")
_SEPARATOR = re.compile(r"\s+[—-]\s+")
_COMMITTED = re.compile(r"\[committed GM \d{4}-\d{2}-\d{2}\]")
_BRACKET = re.compile(r"\[([^\]]*)\]")


def parse_state(s):
    """Parse a state cell, e.g. `fired Ch. 61 [rally] — free text`."""
    text = s.strip()
    m = _STATE_KIND.match(text)
    if not m:
        raise ValueError(f"bad state {s!r}")
    kind = re.sub(r"\s+", "-", m.group(1))
    head = _SEPARATOR.split(text, maxsplit=1)[0]
    ch = re.search(r"\bCh\.\s*(\d+)", head)
    day = re.search(r"\bDay\s*(\d+)", head)
    token = None
    for b in _BRACKET.findall(head):
        if not (b.startswith("GM ") or b.startswith("committed GM")):
            token = b.strip()
            break
    return State(kind, int(ch.group(1)) if ch else None,
                 int(day.group(1)) if day else None, token,
                 bool(_COMMITTED.search(text)))


def parse_commit(s):
    """`ask` -> False; `committed [GM yyyy-mm-dd]` -> True."""
    t = s.strip()
    if t == "ask":
        return False
    if re.fullmatch(r"committed \[GM \d{4}-\d{2}-\d{2}\]", t):
        return True
    raise ValueError(f"bad commit {s!r}")


_CITE = re.compile(r"(?:([A-Za-z0-9][A-Za-z0-9-]*)\s+)?§([0-9A-Za-z]+\.\d+)")
def cited_units(cell):
    """Playbook units a default cell cites, as (stem, unit id). A bare `§N.N` takes
    the most recent stem before it in the cell; with none, its stem is None."""
    out, stem = [], None
    for mt in _CITE.finditer(cell):
        stem = mt.group(1) or stem
        out.append((stem, mt.group(2)))
    return out


ID_RE = re.compile(r"^[a-z0-9-]+\.[a-z0-9-]+\.\d+$")
POINTER_RE = re.compile(r"(?:→|->)\s*move\s+([a-z0-9-]+\.[a-z0-9-]+\.\d+)")
LEDGER_RE = re.compile(r"^[A-Z]+\d+$")
_GM_STAMP = re.compile(r"\[GM (\d{4}-\d{2}-\d{2})\]")
_BAD_COMMITTED_TAG = re.compile(r"\[committed(?! GM \d{4}-\d{2}-\d{2}\])")


@dataclass
class Campaign:
    dir: str
    files: list = field(default_factory=list)
    moves: dict = field(default_factory=dict)
    ledger_ids: set = field(default_factory=set)
    pointers: list = field(default_factory=list)
    playbook_units: Optional[Callable] = None
    duplicates: list = field(default_factory=list)
    errors: list = field(default_factory=list)



def playbooks_root():
    """Where module playbooks live: $GM_PLAYBOOKS_DIR, else ~/src/homebrew-private/playbooks.
    Playbooks are module-only, so they sit outside every campaign, one folder per module."""
    return os.path.expanduser(os.environ.get("GM_PLAYBOOKS_DIR") or "~/src/homebrew-private/playbooks")


def playbook_file(stem, ext=".md"):
    """The one file named <stem><ext> under playbooks_root(), searched recursively.
    Returns the expected (missing) path when there is none; raises OSError when two match."""
    root = playbooks_root()
    hits = sorted(glob.glob(os.path.join(glob.escape(root), "**", glob.escape(stem + ext)), recursive=True))
    if len(hits) > 1:
        raise OSError(f"ambiguous playbook {stem}{ext}: {', '.join(hits)}")
    return hits[0] if hits else os.path.join(root, stem + ext)


def load_campaign(campaign_dir, drafts=()):
    """Load a campaign. Each draft path is a `<place>-moves.md` kept outside the
    campaign; it replaces the on-disk file with the same basename, or is added."""
    d = campaign_dir
    c = Campaign(dir=d)
    by_name = {os.path.basename(p): p for p in glob.glob(
        os.path.join(d, "docs", "arcs", "sandboxes", "*-moves.md"))}
    for dr in drafts:
        by_name[os.path.basename(dr)] = dr
    for path in [by_name[k] for k in sorted(by_name)]:
        mf = parse_moves_file(path)
        c.files.append(mf)
        for m in mf.moves:
            if m.id in c.moves:
                c.duplicates.append(m)
            else:
                c.moves[m.id] = m
    strategy = sorted(glob.glob(os.path.join(d, "notes", "**", "*_strategy.md"), recursive=True))
    texts = {}

    def read_once(path):
        if path not in texts:
            texts[path] = _read(path, c.errors)
        return texts[path]

    for path in strategy:
        stem = os.path.splitext(os.path.basename(path))[0]
        for text in read_once(path):
            if text.lstrip().startswith("|"):
                first = split_row(text)[0]
                if LEDGER_RE.match(first):
                    c.ledger_ids.add(f"{stem}#{first}")
    arcs = glob.glob(os.path.join(d, "docs", "arcs", "**", "*.md"), recursive=True)
    for path in sorted(set(arcs) | set(strategy)):
        if path.endswith("-moves.md"):
            continue
        for n, text in enumerate(read_once(path), 1):
            for m in POINTER_RE.finditer(text):
                c.pointers.append((path, n, m.group(1).rstrip(".,;:)")))
    cache = {}

    def playbook_units(stem):
        if stem not in cache:
            try:
                p = playbook_file(stem, ".source.json")
                with open(p, encoding="utf-8") as fh:
                    cache[stem] = {u["id"] for u in json.load(fh).get("units", [])}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                cache[stem] = None
        return cache[stem]

    c.playbook_units = playbook_units
    return c


def check(c, asked=(), asked_on=None):
    errs = []
    by_sandbox = {mf.sandbox: mf for mf in c.files}
    all_choices = {s for mf in c.files for s in mf.party_choices}
    errs += c.errors
    for mf in c.files:
        errs += mf.errors
    for m in c.duplicates:
        errs.append(f"{m.path}:{m.line}: duplicate id {m.id!r} (first at "
                    f"{c.moves[m.id].path}:{c.moves[m.id].line})")
    for mf in c.files:
        for m in mf.moves:
            def err(msg, m=m):
                errs.append(f"{m.path}:{m.line}: {msg}")
            if not ID_RE.match(m.id):
                err(f"bad id {m.id!r}")
            w = m.where
            if ":" in w:
                sb, slug = w.split(":", 1)
                target = by_sandbox.get(sb)
                if target is None or slug not in target.places:
                    err(f"unknown place {w!r}")
            elif w not in mf.places:
                err(f"unknown place {w!r}")
            try:
                terms = parse_trigger(m.trigger)
            except ValueError as e:
                err(f"bad trigger: {e}")
                terms = []
            for t in terms:
                if t.kind == "after":
                    tgt = c.moves.get(t.arg)
                    if tgt is None:
                        err(f"unknown move {t.arg!r} in trigger")
                    elif t.token is not None and t.token not in tgt.outcomes:
                        err(f"undeclared outcome {t.token!r} on {t.arg}")
                elif t.kind == "party" and t.arg not in all_choices:
                    err(f"unknown party choice {t.arg!r}")
            for r in m.reacts_to:
                if r not in c.moves:
                    err(f"unknown move {r!r} in reacts_to")
            for k in m.knows:
                if k not in c.ledger_ids:
                    err(f"unknown ledger row {k!r}")
            for stem, unit in cited_units(m.default):
                if stem is None:
                    err(f"§{unit} has no playbook stem")
                    continue
                units = c.playbook_units(stem)
                if units is None:
                    err(f"no playbook source {stem}")
                elif unit not in units:
                    err(f"§{unit} not in {stem}.source.json")
            try:
                committed = parse_commit(m.commit)
            except ValueError:
                err(f"bad commit {m.commit!r}")
                committed = False
            if committed and (m.present.strip() in NONE_CELLS or m.elsewhere.strip() in NONE_CELLS):
                err("committed without present/elsewhere")
            try:
                st = parse_state(m.state)
            except ValueError:
                err(f"bad state {m.state!r}")
                st = None
            if st and st.kind in ("fired", "fired-offscreen") and m.outcomes:
                if st.token is None:
                    err("fired without outcome token")
                elif st.token not in m.outcomes:
                    err(f"outcome token {st.token!r} not declared")
            if st and st.kind in ("held", "changed") and not _GM_STAMP.search(m.state):
                err(f"{st.kind} without [GM yyyy-mm-dd]")
            if _BAD_COMMITTED_TAG.search(m.state):
                err(f"bad committed tag in state {m.state!r}")
    for aid in asked:
        m = c.moves.get(aid)
        if m is None:
            errs.append(f"{c.dir}: unknown move {aid!r} in --asked")
            continue
        try:
            pending = parse_state(m.state).kind == "pending"
        except ValueError:
            pending = False
        if pending:
            tonight = (f"[GM {asked_on}]" if asked_on else None)
            ruled = tonight is not None and (tonight in m.elsewhere
                                             or m.commit.strip() == f"committed {tonight}")
            if not ruled:
                where = f"{m.path}:{m.line}: asked but still pending {aid!r}"
                if asked_on is None:
                    errs.append(where + "; pass --asked-on DATE if its elsewhere or commit was ruled tonight")
                else:
                    errs.append(where + f"; fire it, hold it, or (horizon) stamp its elsewhere {tonight} or set commit to committed {tonight}")
        if m.state.lstrip().startswith("held"):
            stamp = _GM_STAMP.search(m.state)
            if asked_on is None:
                errs.append(f"{m.path}:{m.line}: held move {aid!r} in --asked needs --asked-on DATE")
            elif stamp and stamp.group(1) != asked_on:
                errs.append(f"{m.path}:{m.line}: held stamp {stamp.group(1)} is not tonight "
                            f"({asked_on}); re-ask {aid!r}")
    for path, n, mid in c.pointers:
        if mid not in c.moves:
            errs.append(f"{path}:{n}: dangling pointer to move {mid!r}")
    return errs


@dataclass
class DueItem:
    move: Move
    party_here: Optional[bool]
    held_since: Optional[str] = None


@dataclass
class DueReport:
    committed: list = field(default_factory=list)
    ask: list = field(default_factory=list)
    horizon: list = field(default_factory=list)
    conditions: list = field(default_factory=list)


def _party_at(lines):
    for text in lines:
        if text.startswith("**Party at:**"):
            words = text[len("**Party at:**"):].split()
            return (words[0].strip("`") or None) if words else None
    return None


def read_party_at(calendar_path):
    """The `**Party at:**` slug from calendar.md, or None (also when unreadable)."""
    try:
        with open(calendar_path, encoding="utf-8") as fh:
            return _party_at(fh.read().splitlines())
    except (OSError, UnicodeDecodeError):
        return None


def read_today(calendar_path):
    """(day, party_at slug or None) from calendar.md. ValueError if no `Day <N>` on Today."""
    with open(calendar_path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    day = None
    for text in lines:
        if text.startswith("**Today"):
            m = re.search(r"\bDay\s+(\d+)", text)
            if not m:
                raise ValueError("no Day <N> on the Today line")
            day = int(m.group(1))
            break
    if day is None:
        raise ValueError("no Today line")
    return day, read_party_at(calendar_path)


def _party_here(where, party_at):
    if party_at is None:
        return None
    return where == party_at or where.endswith(":" + party_at)


def due(c, day, party_at, through=None, after=()):
    after = set(after)
    choices = {}
    for mf in c.files:
        choices.update(mf.party_choices)
    rep = DueReport()
    for m in c.moves.values():
        try:
            if parse_state(m.state).kind not in ("pending", "held"):
                continue
            terms = parse_trigger(m.trigger)
        except ValueError:
            continue

        def holds(t, horizon):
            if t.kind == "day":
                return (through if horizon and through is not None else day) >= int(t.arg)
            if t.kind == "after":
                if horizon and t.arg in after:
                    return True
                tgt = c.moves.get(t.arg)
                if tgt is None:
                    return False
                try:
                    st = parse_state(tgt.state)
                except ValueError:
                    return False
                if st.kind not in ("fired", "fired-offscreen"):
                    return False
                return t.token is None or st.token == t.token
            if t.kind == "party":
                return choices.get(t.arg, "").startswith("made")
            return False

        stamp = _GM_STAMP.search(m.state) if m.state.lstrip().startswith("held") else None
        item = DueItem(m, _party_here(m.where, party_at), stamp.group(1) if stamp else None)
        has_when = any(t.kind == "when" for t in terms)
        core = [t for t in terms if t.kind != "when"]
        if all(holds(t, False) for t in core):
            if has_when:
                rep.conditions.append(item)
            else:
                try:
                    committed = parse_commit(m.commit) and not m.state.lstrip().startswith("held")
                except ValueError:
                    committed = False
                (rep.committed if committed else rep.ask).append(item)
        elif (through is not None or after) and all(holds(t, True) for t in core):
            (rep.conditions if has_when else rep.horizon).append(item)
    return rep


def cmd_due(args):
    d = args.campaign_dir
    cal = os.path.join(d, "docs", "arcs", "calendar.md")
    party_at = read_party_at(cal)
    try:
        today, party_at = read_today(cal)
    except (OSError, ValueError, UnicodeDecodeError):
        today = None
        if args.day is None:
            print(f"cannot read Today from {cal}; pass --day", file=sys.stderr)
            return 2
    day = args.day if args.day is not None else today
    after = [a.strip() for a in (args.after or "").split(",") if a.strip()]
    report = due(load_campaign(d), day, party_at, args.through, after)
    if args.json:
        print(json.dumps(dataclasses.asdict(report), indent=1, ensure_ascii=False))
        return 0
    for title, items in (("Fired on its own (committed)", report.committed),
                         ("Due now", report.ask), ("Horizon", report.horizon),
                         ("Conditions", report.conditions)):
        print(title)
        for it in items:
            here = "?" if it.party_here is None else ("party here" if it.party_here else "elsewhere")
            held = f" (held since {it.held_since})" if it.held_since else ""
            print(f"  {it.move.id} — {it.move.actor}: {it.move.move} ({here}){held}")
    return 0


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _after_ids(m):
    try:
        return [t.arg for t in parse_trigger(m.trigger) if t.kind == "after"]
    except ValueError:
        return []


def chain(c, move_id, depth=1):
    """Dependants of a move (reacts_to or after:), breadth-first, no repeats."""
    seen, out, frontier = {move_id}, [], [move_id]
    for level in range(1, depth + 1):
        nxt = []
        for m in c.moves.values():
            if m.id in seen:
                continue
            if any(f in m.reacts_to or f in _after_ids(m) for f in frontier):
                seen.add(m.id)
                out.append((level, m))
                nxt.append(m.id)
        frontier = nxt
        if not frontier:
            break
    return out


def _unquote(s):
    return re.sub(r"['’]", "", s).lower()


def _alnum(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _names(name):
    """Does `name` name this actor: the whole cell, its slug, or one whole word of it?"""
    key, slug = _unquote(name).strip(), _slug(_unquote(name))

    def match(actor):
        a = _unquote(actor)
        return key == a.strip() or slug == _slug(a) or key in re.findall(r"[a-z0-9]+", a)
    return match


def who(c, name):
    match = _names(name)
    mine = [m for m in c.moves.values() if match(m.actor)]
    res = {"moves": mine, "pointers": [], "reacts_to": [], "reacted_by": [],
           "strategy_doc": None}
    if not mine:
        return res
    ids = {m.id for m in mine}
    res["pointers"] = [f"{os.path.relpath(p, c.dir)}:{n}" for p, n, mid in c.pointers if mid in ids]
    for m in mine:
        for r in m.reacts_to:
            if r not in res["reacts_to"]:
                res["reacts_to"].append(r)
    for m in c.moves.values():
        if m.id not in ids and (ids & set(m.reacts_to) or ids & set(_after_ids(m))):
            res["reacted_by"].append(m.id)
    want = _alnum(mine[0].actor)
    hits = [p for p in sorted(glob.glob(os.path.join(c.dir, "notes", "**", "*_strategy.md"),
                                        recursive=True))
            if _alnum(os.path.basename(p)[:-len("_strategy.md")]) == want]
    if hits:
        res["strategy_doc"] = os.path.relpath(hits[0], c.dir)
    return res


def at(c, place):
    def key(m):
        try:
            days = [int(t.arg) for t in parse_trigger(m.trigger) if t.kind == "day"]
        except ValueError:
            days = []
        return (0, min(days)) if days else (1, 0)

    here = [m for m in c.moves.values() if m.where == place or m.where.endswith(":" + place)]
    return sorted(here, key=key)


_STEP_ID = re.compile(r"§([0-9A-Za-z]+\.\d+)")


def _running_order_steps(text):
    """All `### ` steps under `## Running order` as (heading, ids)."""
    steps, in_order, cur = [], False, None
    for line in text.splitlines():
        if line.startswith("## "):
            in_order = line[3:].strip().lower() == "running order"
            cur = None
        elif in_order and line.startswith("### "):
            cur = (line[4:].strip(), [])
            steps.append(cur)
        if cur is not None:
            for i in _STEP_ID.findall(line):
                if i not in cur[1]:
                    cur[1].append(i)
    return steps


def _coverage(c, playbook_stem):
    """(uncovered steps, total steps). Raises OSError if the playbook is missing."""
    path = playbook_file(playbook_stem)
    with open(path, encoding="utf-8") as fh:
        steps = _running_order_steps(fh.read())
    covered = {unit for m in c.moves.values() for stem, unit in cited_units(m.default)
               if stem == playbook_stem}
    return [(h, ids) for h, ids in steps if not (set(ids) & covered)], len(steps)


def coverage(c, playbook_stem):
    """Uncovered playbook steps as (heading, ids). Raises OSError if the playbook is missing."""
    return _coverage(c, playbook_stem)[0]


def _move_json(m):
    return dataclasses.asdict(m)


def cmd_chain(args):
    c = load_campaign(args.campaign_dir)
    if args.id not in c.moves:
        print(f"unknown move {args.id!r}", file=sys.stderr)
        return 2
    rows = chain(c, args.id, args.depth)
    if args.json:
        print(json.dumps([{"depth": d, "move": _move_json(m)} for d, m in rows],
                         indent=1, ensure_ascii=False))
        return 0
    for d, m in rows:
        print(f"{'  ' * d}{m.id} — {m.actor}: {m.move} [{m.trigger}]")
    return 0


def cmd_who(args):
    res = who(load_campaign(args.campaign_dir), args.name)
    if args.json:
        res = dict(res, moves=[_move_json(m) for m in res["moves"]])
        print(json.dumps(res, indent=1, ensure_ascii=False))
        return 0
    if not res["moves"]:
        print(f"no moves for {args.name}")
        print("hint: resolve the name with registry_resolve_name; "
              "who matches the actor cell or a whole word of it", file=sys.stderr)
        return 0
    print(f"Moves ({len(res['moves'])})")
    for m in res["moves"]:
        print(f"  {m.id} — {m.move} [{m.trigger}]")
    for title, key in (("Pointers", "pointers"), ("Reacts to", "reacts_to"),
                       ("Reacted by", "reacted_by")):
        print(title)
        for x in res[key]:
            print(f"  {x}")
    print(f"Strategy doc: {res['strategy_doc'] or 'none'}")
    return 0


def cmd_at(args):
    rows = at(load_campaign(args.campaign_dir), args.place)
    if args.json:
        print(json.dumps([_move_json(m) for m in rows], indent=1, ensure_ascii=False))
        return 0
    for m in rows:
        print(f"  {m.id} — {m.actor}: {m.move} [{m.trigger}]")
    return 0


def cmd_coverage(args):
    c = load_campaign(args.campaign_dir, args.draft)
    for mf in c.files:
        for e in mf.errors:
            if ": cannot read (" in e:
                print(e, file=sys.stderr)
    try:
        path = playbook_file(args.stem)
    except OSError as e:
        print(e, file=sys.stderr)
        return 2
    try:
        missing, total = _coverage(c, args.stem)
    except UnicodeDecodeError:
        print(f"cannot read {path} (not UTF-8)", file=sys.stderr)
        return 2
    except OSError:
        print(f"no playbook {path}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps([{"heading": h, "ids": ids} for h, ids in missing],
                         indent=1, ensure_ascii=False))
        return 0
    for h, ids in missing:
        print(f"  {h} — {', '.join(ids)}")
    print(f"{len(missing)} of {total} steps uncovered")
    return 0


def cmd_check(args):
    c = load_campaign(args.campaign_dir, args.draft)
    asked = [a.strip() for a in (args.asked or "").split(",") if a.strip()]
    errs = check(c, asked, args.asked_on)
    print(f"{len(c.moves)} moves, {len(c.files)} files")
    for e in errs:
        print(f"  {e}")
    print("PASS" if not errs else f"FAIL ({len(errs)})")
    return 1 if errs else 0


def deferred(campaign_dir):
    """Open rows of every `## Deferred decisions` table under docs/arcs/ (arcs and sandboxes,
    not moves files). A row whose decision cell starts with `~~` is closed and skipped."""
    out, errors = [], []
    base = os.path.join(campaign_dir, "docs", "arcs")
    paths = sorted(glob.glob(os.path.join(base, "*.md"))) + sorted(
        p for p in glob.glob(os.path.join(base, "sandboxes", "*.md")) if not p.endswith("-moves.md"))
    for path in paths:
        for heading, rows in _sections(_read(path, errors)):
            if heading.lower() != "deferred decisions":
                continue
            for n, cells in _table_rows(rows):
                if not cells or not cells[0] or cells[0].startswith("~~"):
                    continue
                cells += [""] * (3 - len(cells))
                out.append({"file": os.path.relpath(path, campaign_dir), "line": n,
                            "decision": cells[0], "decide_by": cells[1], "raised": cells[2]})
    return out, errors


def cmd_deferred(args):
    rows, errors = deferred(args.campaign_dir)
    for e in errors:
        print(e, file=sys.stderr)
    if args.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        return 0
    for r in rows:
        print(f"  {r['file']}:{r['line']} — {r['decision']}  [decide by: {r['decide_by'] or '?'}]")
    print(f"{len(rows)} open deferred decisions")
    return 0


_DRAFT_RE = re.compile(r"^\s*-\s+\*\*(D\d+)\*\*\s+·\s+state:\s+`([^`]*)`\s+·\s*(.*)$")
_DRAFTS_SECTION = "Ideas and rulings (drafts)"
_FILE_RE = re.compile(r"[\w./-]+\.(md|ya?ml|json)\b")
_DRAFT_START_RE = re.compile(r"^\s*[-*]\s+\*\*D\d+\*\*")
_WOULD_GO_RE = re.compile(r"\*\*Would go to:\*\*\s*(.*)")
_STATE_RE = re.compile(r"^(open|pulled \d{4}-\d{2}-\d{2} → \S.*|dropped \d{4}-\d{2}-\d{2})$")


def _target(text):
    """The text after **Would go to:**, cut at '. Text:' when the draft carries its own text."""
    m = _WOULD_GO_RE.search(text)
    return m.group(1).split(". Text:")[0].strip() if m else ""


def drafts(campaign_dir, include_closed=False):
    """Drafts in every notes/session_prep/*_post_session.md. A `##`-`####` heading resets the
    section target; an unindented line starting `**Would go to:**`, before the section's first
    draft, sets it. Lines inside a <details> block (one opened at the start of a line) are skipped.
    Errors: a state that isn't open / pulled <date> → <path> / dropped <date>; an id used twice in
    one file; a `- **D<n>**` line not in the draft form, or outside `## Ideas and rulings (drafts)`; a section target after drafts; an
    unclosed <details>. A row's `details` is True when a <details> block follows the draft line
    directly (the draft owns it); `warning` is set when its target names no file."""
    out, errors = [], []
    pattern = os.path.join(campaign_dir, "notes", "session_prep", "*_post_session.md")
    for path in sorted(glob.glob(pattern)):
        rel = os.path.relpath(path, campaign_dir)
        target, in_details, seen, section_has_drafts = "", 0, {}, False
        h2, last_draft, last_nonblank = "", None, 0
        for n, line in enumerate(_read(path, errors), 1):
            if re.match(r"^\s*<details", line) and not in_details:
                in_details = n
                if last_draft and last_draft["line"] == last_nonblank:
                    last_draft["details"] = True
            if in_details:
                if "</details>" in line:
                    in_details = 0
                continue
            if line.strip():
                last_nonblank = n
            if re.match(r"^#{2,4}\s", line):
                target, section_has_drafts = "", False
                if line.startswith("## "):
                    h2 = line[3:].strip()
                continue
            m = _DRAFT_RE.match(line)
            if not m:
                if _DRAFT_START_RE.match(line):
                    errors.append(f"{rel}:{n}: draft line not in the form "
                                  "- **D<n>** · state: `<state>` · <text>")
                elif line.startswith("**Would go to:**"):
                    if section_has_drafts:
                        errors.append(f"{rel}:{n}: a section's **Would go to:** must come before "
                                      "its drafts")
                    else:
                        target = _target(line)
                continue
            if h2 != _DRAFTS_SECTION:
                errors.append(f"{rel}:{n}: draft line outside ## {_DRAFTS_SECTION}")
                continue
            section_has_drafts = True
            did, state_text, text = m.group(1), m.group(2).strip(), m.group(3).strip()
            if did in seen:
                errors.append(f"{rel}:{n}: duplicate draft id {did} (first at line {seen[did]})")
                continue
            seen[did] = n
            if not _STATE_RE.match(state_text):
                errors.append(f"{rel}:{n}: {did} has state {state_text!r}; want open, "
                              "pulled <yyyy-mm-dd> → <path>, or dropped <yyyy-mm-dd>")
                continue
            own = _target(text)
            row = {"file": rel, "line": n, "id": did, "state": state_text.split()[0],
                   "state_text": state_text, "target": own or target,
                   "text": text.split(". Text:", 1)[1].strip() if own and ". Text:" in text else text,
                   "details": False, "warning": ""}
            if row["target"] and not _FILE_RE.search(row["target"]):
                row["warning"] = "target names no file; ask the GM where it goes"
            last_draft = row
            if row["state"] == "open" or include_closed:
                out.append(row)
        if in_details:
            errors.append(f"{rel}:{in_details}: <details> never closed; later drafts would be hidden")
    return out, errors


def cmd_drafts(args):
    rows, errors = drafts(args.campaign_dir, include_closed=args.all)
    for e in errors:
        print(e, file=sys.stderr)
    if args.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
    else:
        for r in rows:
            extra = " (+ details block)" if r["details"] else ""
            print(f"  {r['file']}:{r['line']} — {r['id']} → {r['target'] or '?'}: {r['text'][:100]}{extra}")
            if r["warning"]:
                print(f"warning: {r['file']}:{r['line']}: {r['id']} {r['warning']}", file=sys.stderr)
        print(f"{sum(r['state'] == 'open' for r in rows)} open drafts")
    return 1 if errors else 0


def _iso_date(s):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        raise argparse.ArgumentTypeError(f"invalid date {s!r}, want YYYY-MM-DD")
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(prog="moves.py", description=__doc__)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("check", help="validate every moves file in a campaign")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--asked", default="", help="comma-separated move ids the GM asked about")
    p.add_argument("--asked-on", type=_iso_date, default=None, metavar="YYYY-MM-DD",
                   help="tonight's date; held moves in --asked must be stamped with it")
    p.add_argument("--draft", action="append", default=[], metavar="PATH",
                   help="a <place>-moves.md outside the campaign, checked in place of the same-named file")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("due", help="which moves are due today, on the horizon, or conditional")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--day", type=int, default=None, help="override the calendar's Today")
    p.add_argument("--through", type=int, default=None, help="horizon: treat day as this")
    p.add_argument("--after", default="", help="horizon: comma-separated move ids assumed fired")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_due)
    p = sub.add_parser("chain", help="moves that depend on a move")
    p.add_argument("id")
    p.add_argument("--depth", type=int, default=1)
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_chain)
    p = sub.add_parser("who", help="everything about one actor")
    p.add_argument("name")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_who)
    p = sub.add_parser("at", help="moves at a place")
    p.add_argument("place")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_at)
    p = sub.add_parser("coverage", help="playbook steps no move's default cites")
    p.add_argument("stem")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--draft", action="append", default=[], metavar="PATH",
                   help="a <place>-moves.md outside the campaign, used in place of the same-named file")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_coverage)
    p = sub.add_parser("deferred", help="open rows of every arc's Deferred decisions table")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_deferred)
    p = sub.add_parser("drafts", help="drafts in the post-session notes (notes/session_prep/*_post_session.md)")
    p.add_argument("--campaign-dir", default=".")
    p.add_argument("--all", action="store_true", help="include pulled and dropped drafts")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_drafts)
    args = ap.parse_args(argv)
    if not getattr(args, "fn", None):
        ap.print_help()
        return 2
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
