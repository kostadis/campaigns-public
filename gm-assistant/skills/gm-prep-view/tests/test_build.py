import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

import prep_view

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "campaign"
SP = "notes/session_prep"
MASTER_REL = f"{SP}/20260101_chapter_9.md"
MERGES = ["scene-1-the-door-resumed", "scene-3-the-fork"]


@pytest.fixture
def campaign(tmp_path):
    dst = tmp_path / "campaign"
    shutil.copytree(FIXTURE, dst)
    return dst


def run(campaign, cmd, *extra):
    args = [cmd, str(campaign / MASTER_REL), *extra, "--campaign-dir", str(campaign)]
    try:
        prep_view.main(args)
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        print(exc.code, file=sys.stderr)  # what the interpreter does with sys.exit("message")
        return 1
    return 0


def vdir(campaign):
    return campaign / "notes" / "reading_copies" / "20260101_chapter_9" / "view"


def header(campaign):
    return f"<!-- gm-prep-view: generated from {(campaign / MASTER_REL).resolve()}; do not edit -->"


CHANGES = "## Tonight's changes (the master's section)\n\n"


def stand_in(campaign, slug):
    """A stand-in draft: the inputs' change text and card texts, as given (with the played-beat
    headings when the scene runs from a beat)."""
    inputs = (vdir(campaign) / "merges" / f"{slug}.inputs.md").read_text()
    s = next(s for s in prep_view.plan(campaign / MASTER_REL, campaign).scenes if s.slug == slug)
    played = (f"### Already played (prev)\n\n### From beat {s.from_beat}\n\n" if s.from_beat else "")
    return (f"# {slug}\nRewritten from the card for 20260101_chapter_9; changes: none\n\n"
            + played + inputs.split(CHANGES, 1)[1])


def approve_all(campaign, slugs=MERGES):
    """Stand-in drafts (see stand_in), approved."""
    assert run(campaign, "draft-inputs") == 0
    for slug in slugs:
        (vdir(campaign) / "merges" / f"{slug}.draft.md").write_text(stand_in(campaign, slug))
        assert run(campaign, "approve", slug) == 0


def make_scene1_copy(campaign, card_text):
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace("- **Changes from scene-03:** wave 1 has run.\n", ""))
    (campaign / SP / "prev" / "scene-03.md").write_text(card_text)


def test_build_refuses_unapproved_merge(campaign, capsys):
    assert run(campaign, "build") == 2
    err = capsys.readouterr().err
    assert all(slug in err for slug in MERGES)
    assert not (vdir(campaign) / "index.md").exists()


def test_approve_refuses_without_draft(campaign, capsys):
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    assert not (vdir(campaign) / "merges" / "approved.json").exists()


def test_draft_inputs_content(campaign, capsys):
    assert run(campaign, "draft-inputs") == 0
    printed = capsys.readouterr().out
    text = (vdir(campaign) / "merges" / "scene-3-the-fork.inputs.md").read_text()
    assert "scene-3-the-fork.inputs.md" in printed
    assert f"## Card: {SP}/20260101_chapter_9/card-a.md" in text
    assert f"## Card: {SP}/20260101_chapter_9/card-b.md" in text
    assert "See [the aside](aside.md)." in text  # branch link -> its in-view copy
    assert "run [Late](late.md)" in text  # master's change text, view coordinates
    assert "[Ch. 8 prep](../../../session_prep/20251201_chapter_8.md)" in text
    assert "Rewritten from [card-a](../../../session_prep/20260101_chapter_9/card-a.md)" in text
    assert "**Changes not placed:**" in text and "[RULED" in text
    s1 = (vdir(campaign) / "merges" / "scene-1-the-door-resumed.inputs.md").read_text()
    assert "### Already played (prev)" in s1 and "beat 4" in s1


def test_draft_inputs_skips_approved(campaign, capsys):
    approve_all(campaign)
    capsys.readouterr()
    for f in (vdir(campaign) / "merges").glob("*.inputs.md"):
        f.unlink()
    assert run(campaign, "draft-inputs") == 0
    assert not list((vdir(campaign) / "merges").glob("*.inputs.md"))


def test_approve_then_build_writes_all_files(campaign, capsys):
    approve_all(campaign)
    approved = json.loads((vdir(campaign) / "merges" / "approved.json").read_text())
    p = prep_view.plan(campaign / MASTER_REL, campaign)
    sha = lambda slug: hashlib.sha256((vdir(campaign) / "merges" / f"{slug}.md").read_bytes()).hexdigest()
    assert approved == {s.slug: {"inputs": s.fingerprint, "text": sha(s.slug)}
                        for s in p.scenes if s.kind == "merge"}
    assert not (vdir(campaign) / "merges" / "scene-3-the-fork.draft.md").exists()
    assert run(campaign, "build") == 0
    names = {f.name for f in vdir(campaign).iterdir() if f.is_file()}
    assert {
        "index.md", "index.table.html", "scene-1-the-door-resumed.md", "scene-2-drinks.md",
        "scene-3-the-fork.md", "late.md", "aside.md", "ref-opening.md",
        "ref-how-to-read-this-doc-provenance-legend.md", "ref-rulings-already-on-file.md",
        "ref-anticipated-player-questions.md",
    } <= names
    merged = (vdir(campaign) / "scene-3-the-fork.md").read_text()
    draft = (vdir(campaign) / "merges" / "scene-3-the-fork.md").read_text()
    assert merged == header(campaign) + "\n" + draft
    page = (vdir(campaign) / "index.table.html").read_text()
    assert "Drinks" in page and "The bard sings." in page
    assert "0 missing" in capsys.readouterr().out


def test_stale_after_card_edit(campaign, capsys):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    assert run(campaign, "check") == 0
    card = campaign / SP / "20260101_chapter_9" / "card-b.md"
    card.write_text(card.read_text() + "More.\n")
    capsys.readouterr()
    assert run(campaign, "check") == 1
    assert "scene-3-the-fork" in capsys.readouterr().out
    assert run(campaign, "build") == 2


def test_check_stale_when_branch_newer(campaign, capsys):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    late = campaign / SP / "20260101_chapter_9" / "late.md"
    future = (vdir(campaign) / "index.md").stat().st_mtime + 10
    os.utime(late, (future, future))
    capsys.readouterr()
    assert run(campaign, "check") == 1
    assert "late.md" in capsys.readouterr().out


def test_check_writes_nothing(campaign):
    assert run(campaign, "check") == 1  # never built
    assert not (campaign / "notes" / "reading_copies").exists()


def test_generated_header_on_every_file(campaign):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    files = [f for f in vdir(campaign).glob("*.md")]
    assert len(files) >= 10
    for f in files:
        assert f.read_text().splitlines()[0] == header(campaign), f.name


def test_stale_generated_file_removed(campaign):
    approve_all(campaign)
    (vdir(campaign) / "scene-9-old.md").write_text(header(campaign) + "\nold\n")
    (vdir(campaign) / "notes-by-hand.md").write_text("mine\n")
    assert run(campaign, "build") == 0
    assert not (vdir(campaign) / "scene-9-old.md").exists()
    assert (vdir(campaign) / "notes-by-hand.md").exists()


CARD = """# Scene 03
## Beats, in order
1. One.
2. Two.
   - Two, more.
3. Three.
4. Four.
5. Five.

## Never says
- Nothing.
"""


def test_played_beats_folded(campaign):
    make_scene1_copy(campaign, CARD)
    approve_all(campaign, ["scene-3-the-fork"])
    assert run(campaign, "build") == 0
    md = (vdir(campaign) / "scene-1-the-door-resumed.md").read_text()
    played = md.index("### Already played (prev)")
    tonight = md.index("### From beat 4")
    for beat in ("1. One.", "2. Two.", "   - Two, more.", "3. Three."):
        assert played < md.index(beat) < tonight
    assert tonight < md.index("4. Four.") < md.index("5. Five.") < md.index("## Never says")
    page = (vdir(campaign) / "index.table.html").read_text()
    fold = re.search(r'<details[^>]*data-kind="played"[^>]*>(.*?)</details>', page, re.S).group(1)
    assert "Three." in fold and "One." in fold and "Four." not in fold


def test_index_first_screen_order(campaign):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    lines = (vdir(campaign) / "index.md").read_text().splitlines()
    assert lines[0] == header(campaign)
    text = "\n".join(lines[1:])
    order = [
        "# The Mini Session",
        "> **Don't pull forward:** the dragon's name,",
        "> **Open alongside:** [Goblin](../../../statblocks/goblin.md) · [Inn](../../../locations/inn.md)",
        "## The Win Condition",
        "## The Default Trajectory",
        "## The Clever Play",
        "## Scenes",
        "- [Scene 1 — The Door, resumed (night)](scene-1-the-door-resumed.md)",
        "- [Scene 2 — Drinks (the evening)](scene-2-drinks.md)",
        "- [Scene 3 — The Fork (morning) **— new**](scene-3-the-fork.md)",
        "## Reference (read once)",
        "(ref-opening.md)",
        "(ref-how-to-read-this-doc-provenance-legend.md)",
        "(ref-rulings-already-on-file.md)",
        "(ref-anticipated-player-questions.md)",
    ]
    pos = [text.index(s) for s in order]
    assert pos == sorted(pos)
    assert lines[1] == "# The Mini Session"


def test_links_survive_move(campaign, capsys):
    """A card in another session folder linking ../../locations/x.md#a still resolves."""
    (campaign / "notes" / "locations" / "inn.md").write_text("# Inn\n\n## Yard\nMud.\n")
    card = CARD.replace("1. One.", "1. One, in the [yard](../../locations/inn.md#yard).")
    card += "\n[ref-yard]: ../../locations/inn.md#yard\n"
    make_scene1_copy(campaign, card)
    approve_all(campaign, ["scene-3-the-fork"])
    capsys.readouterr()
    assert run(campaign, "build") == 0
    out = capsys.readouterr().out
    assert "0 missing" in out
    md = (vdir(campaign) / "scene-1-the-door-resumed.md").read_text()
    assert "[yard](../../../locations/inn.md#yard)" in md
    assert "[ref-yard]: ../../../locations/inn.md#yard" in md
    assert "[scene-03](../../../session_prep/prev/scene-03.md)" in md  # card link stays on the original
    page = (vdir(campaign) / "index.table.html").read_text()
    assert "Location: Inn › Yard" in page and "Mud." in page
    s3 = (vdir(campaign) / "scene-3-the-fork.md").read_text()
    assert "[Late](late.md)" in (vdir(campaign) / "merges" / "scene-3-the-fork.inputs.md").read_text()
    assert "Card A" in s3 and "[the aside](aside.md)" in s3
    assert "Aside (aside.md)" in page  # the branch copy folds open in place


def test_relink_leaves_web_and_anchor_links():
    src = Path("/c/notes/session_prep/a.md")
    dst = Path("/c/notes/reading_copies/a/view/index.md")
    md = "[w](https://x.y/z.md) [m](mailto:a@b) [h](#here) `[c](x.md)` [f](b.md#s)\n```\n[k](x.md)\n```\n"
    out = prep_view.relink(md, src, dst, {})
    assert out == ("[w](https://x.y/z.md) [m](mailto:a@b) [h](#here) `[c](x.md)` "
                   "[f](../../../session_prep/b.md#s)\n```\n[k](x.md)\n```\n")


def write_draft(campaign, slug, text="# S\nRewritten from [c](c.md) for x; changes: none\n"):
    (vdir(campaign) / "merges" / f"{slug}.draft.md").write_text(text)


def test_approve_refuses_draft_from_stale_inputs(campaign, capsys):
    approve_all(campaign, ["scene-1-the-door-resumed"])
    before = (vdir(campaign) / "merges" / "approved.json").read_text()
    assert run(campaign, "draft-inputs") == 0
    card = campaign / SP / "20260101_chapter_9" / "card-b.md"
    card.write_text(card.read_text() + "More.\n")
    write_draft(campaign, "scene-3-the-fork")
    capsys.readouterr()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    assert "inputs changed since draft-inputs" in capsys.readouterr().err
    assert (vdir(campaign) / "merges" / "approved.json").read_text() == before
    assert (vdir(campaign) / "merges" / "scene-3-the-fork.draft.md").exists()


def test_approve_refuses_draft_without_heading_or_rewritten_line(campaign):
    assert run(campaign, "draft-inputs") == 0
    write_draft(campaign, "scene-3-the-fork", "Rewritten from [c](c.md) for x; changes: none\n")
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    write_draft(campaign, "scene-3-the-fork", "# Scene 3\nBeat one.\n")
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    assert not (vdir(campaign) / "merges" / "approved.json").exists()


def test_played_beats_lazy_numbering(campaign):
    lazy = CARD.replace("2. Two.", "1. Two.").replace("3. Three.", "1. Three.").replace(
        "4. Four.", "1. Four.").replace("5. Five.", "1. Five.")
    make_scene1_copy(campaign, lazy)
    approve_all(campaign, ["scene-3-the-fork"])
    assert run(campaign, "build") == 0
    md = (vdir(campaign) / "scene-1-the-door-resumed.md").read_text()
    played, tonight = md.index("### Already played (prev)"), md.index("### From beat 4")
    assert played < md.index("1. Three.") < tonight < md.index("1. Four.") < md.index("1. Five.")


def test_build_refuses_to_overwrite_hand_file(campaign, capsys):
    approve_all(campaign)
    vdir(campaign).mkdir(parents=True, exist_ok=True)
    hand = vdir(campaign) / "scene-2-drinks.md"
    hand.write_text("my notes\n")
    (vdir(campaign) / "latin1.md").write_bytes(b"caf\xe9\n")
    capsys.readouterr()
    assert run(campaign, "build") != 0
    assert "scene-2-drinks.md" in capsys.readouterr().err
    assert hand.read_text() == "my notes\n"
    assert not (vdir(campaign) / "index.md").exists()
    hand.unlink()
    assert run(campaign, "build") == 0
    assert (vdir(campaign) / "latin1.md").read_bytes() == b"caf\xe9\n"



# ---- final fix wave ----------------------------------------------------------------------

def merges(campaign):
    return vdir(campaign) / "merges"


def edit_master(campaign, old, new):
    master = campaign / MASTER_REL
    text = master.read_text()
    assert old in text
    master.write_text(text.replace(old, new))


def test_draft_inputs_removes_superseded_draft(campaign, capsys):
    """Repro: draft v1 exists; the master changes; draft-inputs writes v2; approve must not take v1."""
    assert run(campaign, "draft-inputs") == 0
    (merges(campaign) / "scene-3-the-fork.draft.md").write_text(stand_in(campaign, "scene-3-the-fork"))
    edit_master(campaign, "- **WHY:** the choice.", "- **WHY:** the hard choice.")
    capsys.readouterr()
    assert run(campaign, "draft-inputs") == 0
    out = capsys.readouterr().out
    assert "removed" in out and "scene-3-the-fork.draft.md" in out
    assert not (merges(campaign) / "scene-3-the-fork.draft.md").exists()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    assert not (merges(campaign) / "approved.json").exists()


def test_draft_inputs_keeps_draft_when_inputs_unchanged(campaign, capsys):
    assert run(campaign, "draft-inputs") == 0
    (merges(campaign) / "scene-3-the-fork.draft.md").write_text(stand_in(campaign, "scene-3-the-fork"))
    assert run(campaign, "draft-inputs") == 0
    assert (merges(campaign) / "scene-3-the-fork.draft.md").exists()
    assert run(campaign, "approve", "scene-3-the-fork") == 0


def test_approve_refuses_draft_older_than_inputs(campaign, capsys):
    assert run(campaign, "draft-inputs") == 0
    draft = merges(campaign) / "scene-3-the-fork.draft.md"
    draft.write_text(stand_in(campaign, "scene-3-the-fork"))
    old = (merges(campaign) / "scene-3-the-fork.inputs.md").stat().st_mtime - 10
    os.utime(draft, (old, old))
    capsys.readouterr()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    assert "older than its inputs" in capsys.readouterr().err
    assert draft.exists()


TEXT_CHANGED = "approved text changed since approval: {} — back to the GM"


def test_approved_text_edited_after_approval(campaign, capsys):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    approved = merges(campaign) / "scene-3-the-fork.md"
    approved.write_text(approved.read_text() + "A line nobody reviewed.\n")
    capsys.readouterr()
    assert run(campaign, "check") == 1
    out = capsys.readouterr().out
    assert TEXT_CHANGED.format("scene-3-the-fork") in out
    assert "scene-1-the-door-resumed" not in out.split("approved text changed")[-1]
    assert run(campaign, "build") == 2
    assert TEXT_CHANGED.format("scene-3-the-fork") in capsys.readouterr().err
    assert "A line nobody reviewed." not in (vdir(campaign) / "scene-3-the-fork.md").read_text()


def test_old_string_approval_entry_is_stale(campaign, capsys):
    approve_all(campaign)
    f = merges(campaign) / "approved.json"
    f.write_text(json.dumps({k: v["inputs"] for k, v in json.loads(f.read_text()).items()}))
    capsys.readouterr()
    assert run(campaign, "check") == 1
    out = capsys.readouterr().out
    assert all(TEXT_CHANGED.format(slug) in out for slug in MERGES)
    assert "merge not approved" not in out
    assert run(campaign, "build") == 2


def test_rules_keep_labelled_lines(campaign):
    assert run(campaign, "draft-inputs") == 0
    text = (merges(campaign) / "scene-3-the-fork.inputs.md").read_text()
    assert ("Keep the master section's labelled lines (Where, Lines, Run, WHY, WHEN, What it's for, "
            "Resume state, Ends) verbatim at the top of the draft, under the heading.") in text


def test_approve_refuses_dropped_tag(campaign, capsys):
    edit_master(campaign, "- **WHY:** the choice.", "- **WHY:** the choice `[RULED 2026-01-01]`. [OPEN] `[RULED 2026-01-01]`")
    card = campaign / SP / "20260101_chapter_9" / "card-a.md"
    card.write_text(card.read_text() + "Cited [§041.2] and [MODULE A §041.3]. [GM ruling] [TABLE Ch. 8] [OVERLAY]\n")
    assert run(campaign, "draft-inputs") == 0
    full = stand_in(campaign, "scene-3-the-fork")
    draft = merges(campaign) / "scene-3-the-fork.draft.md"
    draft.write_text(full.replace("`[RULED 2026-01-01]`", "", 1).replace("[MODULE A §041.3]", "")
                     .replace("[OVERLAY]", ""))
    capsys.readouterr()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    err = capsys.readouterr().err
    assert "missing tag: [RULED 2026-01-01]" in err
    assert "missing tag: [MODULE A §041.3]" in err and "missing tag: [OVERLAY]" in err
    assert "[OPEN]" not in err and "[§041.2]" not in err and "[GM ruling]" not in err
    assert not (merges(campaign) / "approved.json").exists()
    draft.write_text(full)
    assert run(campaign, "approve", "scene-3-the-fork") == 0


def test_approve_refuses_dropped_link(campaign, capsys):
    assert run(campaign, "draft-inputs") == 0
    full = stand_in(campaign, "scene-3-the-fork")
    assert "[Late](late.md)" in full and "[the aside](aside.md)" in full
    draft = merges(campaign) / "scene-3-the-fork.draft.md"
    draft.write_text(full.replace("[Late](late.md)", "Late").replace("[the aside](aside.md)", "the aside"))
    capsys.readouterr()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    err = capsys.readouterr().err
    assert "missing link: late.md" in err and "missing link: aside.md" in err
    # the same target written another way counts
    draft.write_text(full.replace("[Late](late.md)", "[Late](./late.md)"))
    assert run(campaign, "approve", "scene-3-the-fork") == 0


def test_approve_refuses_draft_without_played_headings(campaign, capsys):
    slug = "scene-1-the-door-resumed"
    assert run(campaign, "draft-inputs") == 0
    full = stand_in(campaign, slug)
    draft = merges(campaign) / f"{slug}.draft.md"
    draft.write_text(full.replace("### From beat 4\n", ""))
    capsys.readouterr()
    assert run(campaign, "approve", slug) != 0
    assert "### From beat " in capsys.readouterr().err
    draft.write_text(full.replace("### Already played (prev)\n", ""))
    assert run(campaign, "approve", slug) != 0
    draft.write_text(full)
    assert run(campaign, "approve", slug) == 0


def test_build_reports_unreached_view_file(campaign, capsys, monkeypatch):
    approve_all(campaign)
    real = prep_view._scene_file

    def no_aside(s, *a):
        return real(s, *a).replace("[the aside](aside.md)", "the aside")

    monkeypatch.setattr(prep_view, "_scene_file", no_aside)
    capsys.readouterr()
    assert run(campaign, "build") == 0
    out = capsys.readouterr().out
    assert "unreached: aside.md" in out
    assert "unreached: late.md" not in out and "unreached: index.md" not in out


def test_earlier_prep_marked(campaign):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    opening = (vdir(campaign) / "ref-opening.md").read_text()
    assert "[Ch. 8 prep](../../../session_prep/20251201_chapter_8.md) *(earlier prep)*" in opening
    inputs = (merges(campaign) / "scene-3-the-fork.inputs.md").read_text()
    assert "[Ch. 8 prep](../../../session_prep/20251201_chapter_8.md) *(earlier prep)*." in inputs
    assert "[card-a](../../../session_prep/20260101_chapter_9/card-a.md) *(earlier" not in inputs


def test_relink_marks_earlier_master_only():
    master = Path("/c/notes/session_prep/20260101_chapter_9.md")
    dst = Path("/c/notes/reading_copies/20260101_chapter_9/view/index.md")
    md = ('[old](20251201_chapter_8.md "t") [self](20260101_chapter_9.md) [card](20260101_chapter_9/x.md)'
          " `[c](20251201_chapter_8.md)`\n")
    out = prep_view.relink(md, master, dst, {}, master=master)
    assert out == ('[old](../../../session_prep/20251201_chapter_8.md "t") *(earlier prep)* '
                   "[self](../../../session_prep/20260101_chapter_9.md) "
                   "[card](../../../session_prep/20260101_chapter_9/x.md) `[c](20251201_chapter_8.md)`\n")
    assert prep_view.relink(out, dst, dst, {}, master=master) == out  # never marked twice


def test_ref_opening_heading(campaign):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    assert (vdir(campaign) / "ref-opening.md").read_text().splitlines()[1] == "# Opening"


def test_index_escapes_brackets_in_titles(campaign):
    edit_master(campaign, "## Scene 2 — Drinks (the evening)", "## Scene 2 — Drinks [loud] (the evening)")
    edit_master(campaign, "## Rulings already on file", "## Rulings [on file]")
    approve_all(campaign)
    assert run(campaign, "build") == 0
    index = (vdir(campaign) / "index.md").read_text()
    assert r"- [Scene 2 — Drinks \[loud\] (the evening)](scene-2-drinks-loud.md)" in index
    assert r"- [Rulings \[on file\]](ref-rulings-on-file.md)" in index
    page = (vdir(campaign) / "index.table.html").read_text()
    assert "The bard sings." in page


def test_check_against_page_and_locations(campaign, capsys):
    approve_all(campaign)
    assert run(campaign, "build") == 0
    page = vdir(campaign) / "index.table.html"
    built = page.stat().st_mtime
    other = campaign / "notes" / "locations" / "other.md"
    other.write_text("# Other\n")
    os.utime(other, (built + 10, built + 10))
    capsys.readouterr()
    assert run(campaign, "check") == 0  # a location nothing folds is not an input
    inn = campaign / "notes" / "locations" / "inn.md"
    os.utime(inn, (built + 10, built + 10))
    assert run(campaign, "check") == 1
    assert "changed since the last build: notes/locations/inn.md" in capsys.readouterr().out
    os.utime(inn, (built - 10, built - 10))
    late = campaign / SP / "20260101_chapter_9" / "late.md"
    os.utime(late, (built - 5, built - 5))
    os.utime(page, (built - 20, built - 20))  # the page is older than the inputs, index.md is not
    assert run(campaign, "check") == 1
    assert "changed since the last build" in capsys.readouterr().out
    page.unlink()
    assert run(campaign, "check") == 1
    assert "not built: no index.table.html" in capsys.readouterr().out


# ---- follow-up: checkpoint gaps -----------------------------------------------------------

CARD_LINKS = ("Rewritten from [card-a](../../../session_prep/20260101_chapter_9/card-a.md) → "
              "[card-b](../../../session_prep/20260101_chapter_9/card-b.md) for 20260101_chapter_9; changes: none")


def test_approve_ignores_links_in_heading_and_rewritten_line(campaign, capsys):
    """The card links on the required `Rewritten from` line do not stand in for the master's
    own `**Lines:**` line: a draft that drops it is refused."""
    assert run(campaign, "draft-inputs") == 0
    full = stand_in(campaign, "scene-3-the-fork").replace(
        "Rewritten from the card for 20260101_chapter_9; changes: none", CARD_LINKS)
    full = "# [Scene 3](../../../session_prep/20260101_chapter_9/card-a.md)\n" + full.split("\n", 1)[1]
    lines_line = next(l for l in full.splitlines() if l.startswith("**Lines:**"))
    draft = merges(campaign) / "scene-3-the-fork.draft.md"
    draft.write_text(full.replace(lines_line + "\n", ""))
    capsys.readouterr()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    err = capsys.readouterr().err
    assert "missing link: ../../../session_prep/20260101_chapter_9/card-a.md" in err
    assert "missing link: ../../../session_prep/20260101_chapter_9/card-b.md" in err
    assert not (merges(campaign) / "approved.json").exists()
    draft.write_text(full)
    assert run(campaign, "approve", "scene-3-the-fork") == 0


def test_check_stale_after_classify(campaign, capsys):
    """A classify ruling after the build makes the page stale, even for a scene with no merge."""
    edit_master(campaign, "- The bard sings.\n", "- The bard sings.\n- Then [the old scene](prev/scene-03.md).\n")
    approve_all(campaign)
    assert run(campaign, "build") == 0
    assert run(campaign, "check") == 0
    assert run(campaign, "classify", f"{SP}/prev/scene-03.md", "plain") == 0
    past = (merges(campaign) / "classify.json").stat().st_mtime - 10
    for built in ("index.md", "index.table.html"):  # the build came before the ruling
        os.utime(vdir(campaign) / built, (past, past))
    capsys.readouterr()
    assert run(campaign, "check") == 1
    out = capsys.readouterr().out
    assert "link rulings changed since the last build" in out and "merge not approved" not in out
    assert run(campaign, "build") == 0
    assert run(campaign, "check") == 0


def test_tonight_folder_file_folds_and_is_a_check_input(campaign, capsys):
    """A link into tonight's session folder (not a card or branch) folds on the page, so the
    file and what it folds in turn are inputs to check."""
    tonight = campaign / SP / "20260101_chapter_9"
    (tonight / "scene-01-walk.md").write_text("# The walk\n\nWalk on. See [deeper](deeper.md).\n")
    (tonight / "deeper.md").write_text("# Deeper\n\nDown we go.\n")
    edit_master(campaign, "**What I understood", "**Lines:** [the walk](20260101_chapter_9/scene-01-walk.md)\n\n**What I understood")
    approve_all(campaign)
    capsys.readouterr()
    assert run(campaign, "build") == 0
    assert "0 missing" in capsys.readouterr().out
    page = (vdir(campaign) / "index.table.html").read_text()
    assert "Walk on." in page and "Down we go." in page
    assert run(campaign, "check") == 0
    built = (vdir(campaign) / "index.md").stat().st_mtime
    for name in ("scene-01-walk.md", "deeper.md"):
        os.utime(tonight / name, (built + 10, built + 10))
        capsys.readouterr()
        assert run(campaign, "check") == 1
        assert f"changed since the last build: {SP}/20260101_chapter_9/{name}" in capsys.readouterr().out
        os.utime(tonight / name, (built - 10, built - 10))


def test_cards_and_branches_in_tonight_folder_do_not_fold(campaign, capsys):
    """A merged scene's "Rewritten from" link and an in-card link into tonight's folder are
    the originals: they stay plain links. A non-card run sheet there still folds."""
    tonight = campaign / SP / "20260101_chapter_9"
    (tonight / "sheet.md").write_text("# Sheet\n\nRun sheet text.\n")
    edit_master(campaign, "**What I understood", "**Lines:** [the sheet](20260101_chapter_9/sheet.md)\n\n**What I understood")
    (tonight / "card-a.md").write_text("# Card A\nPre-merge beat one. Back to [card-b](card-b.md).\n")
    assert run(campaign, "draft-inputs") == 0
    for slug in MERGES:
        text = stand_in(campaign, slug)
        if slug == "scene-3-the-fork":
            text = text.replace("Rewritten from the card for 20260101_chapter_9; changes: none", CARD_LINKS)
            text = text.replace("Pre-merge beat one.", "Merged beat one.")
        (merges(campaign) / f"{slug}.draft.md").write_text(text)
        assert run(campaign, "approve", slug) == 0
    capsys.readouterr()
    assert run(campaign, "build") == 0
    out = capsys.readouterr().out
    assert "0 missing" in out and "0 broken" in out
    page = (vdir(campaign) / "index.table.html").read_text()
    assert "Merged beat one." in page and "Pre-merge beat one." not in page
    assert "(../../../session_prep/20260101_chapter_9/card-a.md)</summary>" not in page
    assert "(../../../session_prep/20260101_chapter_9/late.md)</summary>" not in page
    assert page.count("(late.md)</summary>") >= 1  # the branch folds through its in-view copy
    assert "Run sheet text." in page


def test_approve_ignores_links_in_a_wrapped_rewritten_paragraph(campaign, capsys):
    """The `Rewritten from …` paragraph is skipped whole: a card link on its second line does
    not stand in for the master's Lines line either."""
    assert run(campaign, "draft-inputs") == 0
    wrapped = CARD_LINKS.replace(" → ", "\n→ ", 1)
    full = stand_in(campaign, "scene-3-the-fork").replace(
        "Rewritten from the card for 20260101_chapter_9; changes: none", wrapped)
    assert "\n→ [card-b]" in full
    lines_line = next(l for l in full.splitlines() if l.startswith("**Lines:**"))
    draft = merges(campaign) / "scene-3-the-fork.draft.md"
    draft.write_text(full.replace(lines_line + "\n", ""))
    capsys.readouterr()
    assert run(campaign, "approve", "scene-3-the-fork") != 0
    assert "missing link: ../../../session_prep/20260101_chapter_9/card-b.md" in capsys.readouterr().err
    draft.write_text(full)
    assert run(campaign, "approve", "scene-3-the-fork") == 0


def test_table_copy_cli_folds_as_build_does(campaign, capsys):
    """`table_copy.py view` on a built reading version reads plan.json and leaves the same
    cards and branches unfolded as `build`."""
    import subprocess
    tonight = campaign / SP / "20260101_chapter_9"
    edit_master(campaign, "**What I understood", "**Lines:** [card-a](20260101_chapter_9/card-a.md)\n\n**What I understood")
    approve_all(campaign)
    assert run(campaign, "plan") == 0
    capsys.readouterr()
    assert run(campaign, "build") == 0
    folds = re.search(r": (\d+) folds", capsys.readouterr().out).group(1)
    page = (vdir(campaign) / "index.table.html").read_text()
    assert "(../../../session_prep/20260101_chapter_9/card-a.md)</summary>" not in page
    script = Path(prep_view.__file__).resolve().parent.parent / "gm-table-copy" / "table_copy.py"
    r = subprocess.run([sys.executable, str(script), "view", str(vdir(campaign)), "--campaign-dir", str(campaign)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert f": {folds} folds" in r.stdout
    assert (vdir(campaign) / "index.table.html").read_text() == page
