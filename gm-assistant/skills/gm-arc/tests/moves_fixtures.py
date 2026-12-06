"""Shared fixture writers for the moves.py tests (a helper module, not a test module)."""
from pathlib import Path

MOVE_HEADER = ("| id | actor | move | aim | where | trigger | default | present | elsewhere "
               "| reacts_to | outcomes | knows | commit | state | tag |")


def move_row(**over):
    """A 15-cell move row (string) with defaults; override any column by name."""
    cols = dict(id="x.a.1", actor="A", move="does it", aim="aim", where="keep",
                trigger="day:1", default="—", present="as written", elsewhere="",
                reacts_to="—", outcomes="—", knows="—", commit="ask", state="pending",
                tag="t")
    cols.update(over)
    return "| " + " | ".join(cols.values()) + " |"


def write_moves(dir, name, places=(), choices=(), rows=None):
    """Write <dir>/<name> with Places, Party choices and Moves tables.

    places: (slug, place, stage) tuples; choices: (slug, choice, status, source) tuples;
    rows: ready-made row strings, or None to omit the `## Moves` section entirely.
    Returns the path as a str.
    """
    out = ["# Moves", "", "## Places", "", "| slug | place | stage |", "|---|---|---|"]
    out += ["| " + " | ".join(p) + " |" for p in places]
    if choices or rows is not None:
        out += ["", "## Party choices", "", "| slug | choice | status | source |", "|---|---|---|---|"]
        out += ["| " + " | ".join(c) + " |" for c in choices]
    if rows is not None:
        out += ["", "## Moves", "", MOVE_HEADER, "|" + "---|" * 15]
        out += list(rows)
    path = Path(dir) / name
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return str(path)


def write_calendar(dir, today="**Today (end of Ch. 60):** Day 9 = 27 Nightal", party_at="western-forward-base"):
    """Write <dir>/docs/arcs/calendar.md; party_at=None omits the Party at line."""
    arcs = Path(dir) / "docs" / "arcs"
    arcs.mkdir(parents=True, exist_ok=True)
    lines = ["# Calendar", "", today]
    if party_at is not None:
        lines += ["", f"**Party at:** `{party_at}` (camp)"]
    path = arcs / "calendar.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)
