import json
import shutil
from pathlib import Path

import pytest

import prep_view
from prep_view import plan

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "campaign"
SP = "notes/session_prep"
MASTER_REL = f"{SP}/20260101_chapter_9.md"


@pytest.fixture
def campaign(tmp_path):
    dst = tmp_path / "campaign"
    shutil.copytree(FIXTURE, dst)
    return dst


@pytest.fixture
def p(campaign):
    return plan(campaign / MASTER_REL, campaign)


def scene(p, n):
    return next(s for s in p.scenes if s.n == n)


def test_first_screen_sections(p):
    assert len(p.first_screen) == 5
    assert p.first_screen[0] == "> **Don't pull forward:** the dragon's name,\n> the cult."
    assert p.first_screen[1].startswith("> **Open alongside:** [Goblin]")
    assert p.first_screen[2] == "## The Win Condition\nThey choose."
    assert p.first_screen[3].startswith("## The Default Trajectory\n")
    assert p.first_screen[4].startswith("## The Clever Play\n")
    assert not any("---" in block for block in p.first_screen)


def test_opening_reference(p):
    assert [b.splitlines()[0] for b in p.opening_reference] == [
        "Co-GM working doc. Staging for the session after Chapter 8.",
        "> **Scope.** One night at the inn.",
        "> **Built on:** the [Ch. 8 prep](20251201_chapter_8.md).",
        "> **New tonight:** the fork.",
        "**What I understood from the docs.** The party reached the inn.",
    ]


def test_scene_kinds(p):
    assert [(s.n, s.kind) for s in p.scenes] == [("1", "merge"), ("2", "inline"), ("3", "merge")]
    assert scene(p, "1").cards == [f"{SP}/prev/scene-03.md"]
    assert scene(p, "2").cards == []
    assert scene(p, "3").cards == [f"{SP}/20260101_chapter_9/card-a.md", f"{SP}/20260101_chapter_9/card-b.md"]
    assert [s.slug for s in p.scenes] == ["scene-1-the-door-resumed", "scene-2-drinks", "scene-3-the-fork"]


def test_copy_kind_when_only_labelled_bullets(campaign):
    master = campaign / MASTER_REL
    text = master.read_text().replace("- The bard sings.\n", "").replace(
        "## Scene 2 — Drinks (the evening)\n", "## Scene 2 — Drinks (the evening)\n**Lines:** [card-a](20260101_chapter_9/card-a.md).\n"
    )
    master.write_text(text)
    assert scene(plan(master, campaign), "2").kind == "copy"


def test_from_beat(p):
    assert scene(p, "1").from_beat == 4
    assert scene(p, "2").from_beat is None
    assert scene(p, "3").from_beat is None


def test_branch_from_bullet(p):
    s3 = scene(p, "3")
    assert f"{SP}/20260101_chapter_9/late.md" in s3.branches
    assert f"{SP}/20260101_chapter_9/aside.md" in s3.branches  # linked inside card-b


def test_earlier_master_not_branch(p):
    s3 = scene(p, "3")
    earlier = f"{SP}/20251201_chapter_8.md"
    assert earlier not in s3.cards + s3.branches + s3.unclassified
    assert s3.unclassified == []


def test_unclassified_prep_link_kept(campaign):
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace(
        "- **WHY:** the choice.\n", "- **WHY:** the choice.\n- Then [the old scene](prev/scene-03.md).\n"
    ))
    s3 = scene(plan(master, campaign), "3")
    assert s3.unclassified == [f"{SP}/prev/scene-03.md"]
    assert f"{SP}/prev/scene-03.md" not in s3.branches


def test_reference_order(p):
    assert [r.title for r in p.reference] == [
        "How to read this doc — provenance legend",
        "Rulings already on file",
        "Anticipated player questions",
    ]
    assert p.reference[0].slug == "ref-how-to-read-this-doc-provenance-legend"
    assert p.reference[1].md == "## Rulings already on file\n\n- The fork is made openly."


def test_fingerprint_changes_with_card_text(campaign):
    master = campaign / MASTER_REL
    before = scene(plan(master, campaign), "3").fingerprint
    assert before and len(before) == 64
    assert scene(plan(master, campaign), "2").fingerprint is None
    card = campaign / SP / "20260101_chapter_9" / "card-b.md"
    card.write_text(card.read_text() + "More.\n")
    assert scene(plan(master, campaign), "3").fingerprint != before


def test_cli_writes_plan_json(campaign, capsys):
    prep_view.main(["plan", str(campaign / MASTER_REL), "--campaign-dir", str(campaign)])
    out = campaign / "notes" / "reading_copies" / "20260101_chapter_9" / "view" / "plan.json"
    data = json.loads(out.read_text())
    assert [s["n"] for s in data["scenes"]] == ["1", "2", "3"]
    printed = capsys.readouterr().out
    assert "scene-3-the-fork" in printed and "merge" in printed


def test_duplicate_first_screen_section_goes_to_reference(campaign):
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace(
        "## Anticipated player questions", "## The Clever Play\n2. Bribe the cook.\n\n## Anticipated player questions"
    ))
    p = plan(master, campaign)
    assert p.first_screen[4] == "## The Clever Play\n1. Ask the innkeeper."
    assert [r.md for r in p.reference if r.title == "The Clever Play"] == ["## The Clever Play\n2. Bribe the cook."]


def test_opening_link_reference_definition_kept(campaign):
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace(
        "**What I understood", '[late]: 20260101_chapter_9/late.md "Late"\n\n**What I understood'
    ))
    p = plan(master, campaign)
    assert '[late]: 20260101_chapter_9/late.md "Late"' in p.opening_reference


def test_coverage_check_reports_lost_lines(p):
    from prep_view import CoverageError, check_coverage
    lines = [l for b in p.first_screen + p.opening_reference for l in b.splitlines()]
    lines += [l for s in p.scenes for l in s.section_md.splitlines()]
    lines += [l for r in p.reference for l in r.md.splitlines()]
    check_coverage(lines, p)  # complete: no error
    p.reference.pop()
    with pytest.raises(CoverageError, match="lost: ## Anticipated player questions"):
        check_coverage(lines, p)


def test_cli_exits_nonzero_on_coverage_loss(campaign, monkeypatch, capsys):
    monkeypatch.setattr(prep_view, "_opening", lambda lines, skip: ([], []))
    with pytest.raises(SystemExit) as exc:
        prep_view.main(["plan", str(campaign / MASTER_REL), "--campaign-dir", str(campaign)])
    assert exc.value.code != 0 and "lost: > **Scope.** One night at the inn." in str(exc.value.code)


def test_non_list_block_forces_merge(campaign):
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace("- The bard sings.\n", "").replace(
        "## Scene 2 — Drinks (the evening)\n",
        "## Scene 2 — Drinks (the evening)\n**Lines:** [card-a](20260101_chapter_9/card-a.md).\n",
    ).replace("- **When:** after the fight.\n", "- **When:** after the fight.\n\nThe cook is drunk tonight.\n"))
    assert scene(plan(master, campaign), "2").kind == "merge"


def test_scene_heading_needs_digit_label(campaign):
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace(
        "## Anticipated player questions", "## Scene order and pacing\nKeep it brisk.\n\n## Anticipated player questions"
    ))
    p = plan(master, campaign)
    assert [s.n for s in p.scenes] == ["1", "2", "3"]
    assert "Scene order and pacing" in [r.title for r in p.reference]


def test_fingerprint_changes_with_master_section(campaign):
    master = campaign / MASTER_REL
    before = scene(plan(master, campaign), "3").fingerprint
    master.write_text(master.read_text().replace("- **WHY:** the choice.", "- **WHY:** the hard choice."))
    assert scene(plan(master, campaign), "3").fingerprint != before


def test_missing_branch_listed_not_error(campaign, capsys):
    (campaign / SP / "20260101_chapter_9" / "late.md").unlink()
    prep_view.main(["plan", str(campaign / MASTER_REL), "--campaign-dir", str(campaign)])
    assert "missing: late" in capsys.readouterr().out


# ---- classify: the GM's ruling on an unclassified link (Ch. 63 4P/08P) --------------------

OLD = f"{SP}/prev/scene-03.md"


def with_unclassified(campaign):
    """Scene 3 runs its cards, then (outside tonight's folder, after the first paragraph) an
    earlier session's card: the 4P -> 08P shape."""
    master = campaign / MASTER_REL
    master.write_text(master.read_text().replace(
        "- **WHY:** the choice.\n", "- **WHY:** the choice.\n- Then [the old scene](prev/scene-03.md).\n"))
    return master


def classify(campaign, target, role):
    try:
        prep_view.main(["classify", str(campaign / MASTER_REL), target, role, "--campaign-dir", str(campaign)])
    except SystemExit as exc:
        return exc.code or 0
    return 0


def classify_json(campaign):
    return campaign / "notes" / "reading_copies" / "20260101_chapter_9" / "view" / "merges" / "classify.json"


def test_classify_card(campaign):
    master = with_unclassified(campaign)
    before = scene(plan(master, campaign), "3")
    assert before.unclassified == [OLD]
    assert classify(campaign, OLD, "card") == 0
    assert json.loads(classify_json(campaign).read_text()) == {OLD: "card"}
    s3 = scene(plan(master, campaign), "3")
    assert s3.cards == [f"{SP}/20260101_chapter_9/card-a.md", f"{SP}/20260101_chapter_9/card-b.md", OLD]
    assert s3.unclassified == [] and OLD not in s3.branches
    assert s3.kind == "merge" and s3.fingerprint != before.fingerprint


def test_classify_branch_and_plain(campaign):
    master = with_unclassified(campaign)
    assert classify(campaign, OLD, "branch") == 0
    s3 = scene(plan(master, campaign), "3")
    assert OLD in s3.branches and s3.unclassified == [] and OLD not in s3.cards
    as_branch = s3.fingerprint
    assert classify(campaign, OLD, "plain") == 0
    assert json.loads(classify_json(campaign).read_text()) == {OLD: "plain"}
    s3 = scene(plan(master, campaign), "3")
    assert OLD not in s3.branches + s3.cards + s3.unclassified
    assert s3.fingerprint != as_branch  # the fingerprint covers the ruling


def test_classify_leaves_unruled_fingerprints_alone(campaign):
    master = campaign / MASTER_REL
    before = [s.fingerprint for s in plan(master, campaign).scenes]
    with_unclassified(campaign)
    master.write_text(master.read_text().replace("- Then [the old scene](prev/scene-03.md).\n", ""))
    classify_json(campaign).parent.mkdir(parents=True)
    classify_json(campaign).write_text(json.dumps({OLD: "card"}))
    assert [s.fingerprint for s in plan(master, campaign).scenes] == before


def test_classify_refuses_a_link_that_is_not_unclassified(campaign, capsys):
    with_unclassified(campaign)
    assert classify(campaign, f"{SP}/20260101_chapter_9/late.md", "card") != 0
    assert classify(campaign, OLD, "maybe") != 0
    assert not classify_json(campaign).exists()


def test_classify_json_is_tracked():
    import subprocess
    root = Path(__file__).resolve().parents[4]
    merges = "Phandalin/notes/reading_copies/20261121_chapter_63/view/merges"
    ignored = lambda rel: subprocess.run(["git", "check-ignore", "-q", rel], cwd=root).returncode == 0
    assert not ignored(f"{merges}/classify.json")
    assert not ignored(f"{merges}/approved.json")
    assert ignored(f"{merges}/x.inputs.md")


# ---- Out of the Abyss prep shape: Beat / Then scenes, (…) sections, plain labels -----------

def test_beat_and_then_headings_are_scenes(campaign):
    edit = campaign / MASTER_REL
    edit.write_text(edit.read_text().replace(
        "## Anticipated player questions",
        "## Beat 4 — The cook talks\n- She saw it.\n\n## Then: the open sandbox\n- Roam.\n\n"
        "## Beat order\nLoose.\n\n## Anticipated player questions"))
    p = plan(edit, campaign)
    assert [(s.n, s.slug) for s in p.scenes][3:] == [
        ("4", "scene-4-the-cook-talks"), ("then", "scene-then-the-open-sandbox")]
    assert scene(p, "then").title == "Then: the open sandbox" and scene(p, "then").kind == "inline"
    assert "Beat order" in [r.title for r in p.reference]


def test_then_scene_with_card_is_copy(campaign):
    edit = campaign / MASTER_REL
    edit.write_text(edit.read_text().replace(
        "## Anticipated player questions",
        "## Then: the market\n**Lines:** [the market](prev/scene-03.md).\n- **Where:** the market.\n\n"
        "## Anticipated player questions"))
    s = scene(plan(edit, campaign), "then")
    assert s.cards == [f"{SP}/prev/scene-03.md"] and s.kind == "copy"


def test_first_screen_section_with_parenthetical(campaign, capsys):
    edit = campaign / MASTER_REL
    edit.write_text(edit.read_text().replace(
        "## The Win Condition\n", "## The Win Condition (state plainly to yourself)\n"))
    p = plan(edit, campaign)
    assert p.first_screen[2] == "## The Win Condition (state plainly to yourself)\nThey choose."
    assert "The Win Condition (state plainly to yourself)" not in [r.title for r in p.reference]
    prep_view.main(["plan", str(edit), "--campaign-dir", str(campaign)])
    out = capsys.readouterr().out
    assert "first screen: 5 blocks\n" in out and "MISSING" not in out


def test_first_screen_section_needs_the_exact_name(campaign, capsys):
    edit = campaign / MASTER_REL
    edit.write_text(edit.read_text().replace("## The Win Condition\n", "## The Win Conditions\n"))
    p = plan(edit, campaign)
    assert "The Win Conditions" in [r.title for r in p.reference]
    prep_view.main(["plan", str(edit), "--campaign-dir", str(campaign)])
    assert "MISSING: The Win Condition" in capsys.readouterr().out


def test_plain_labelled_paragraphs_in_opening(campaign):
    edit = campaign / MASTER_REL
    edit.write_text(edit.read_text().replace(
        "> **Open alongside:** [Goblin](../statblocks/goblin.md) · [Inn](../locations/inn.md)\n",
        "\n**Builds on (already ruled):** [Ch. 8 prep](20251201_chapter_8.md)\n\n"
        "**Open alongside:** [Goblin](../statblocks/goblin.md) · [Inn](../locations/inn.md)\n\n"
        "**Lines:** [card-a](20260101_chapter_9/card-a.md) (Beats 1–5)\n"))
    p = plan(edit, campaign)
    assert p.first_screen[:3] == [
        "> **Don't pull forward:** the dragon's name,\n> the cult.",
        "**Open alongside:** [Goblin](../statblocks/goblin.md) · [Inn](../locations/inn.md)",
        "**Lines:** [card-a](20260101_chapter_9/card-a.md) (Beats 1–5)",
    ]
    assert "**Builds on (already ruled):** [Ch. 8 prep](20251201_chapter_8.md)" in p.opening_reference
    assert len(p.first_screen) == 6


def test_lines_blockquote_is_first_screen(campaign):
    edit = campaign / MASTER_REL
    edit.write_text(edit.read_text().replace(
        "> **New tonight:** the fork.\n", "> **New tonight:** the fork.\n> **Lines:** [card-a](20260101_chapter_9/card-a.md)\n"))
    p = plan(edit, campaign)
    assert p.first_screen[0] == "> **Lines:** [card-a](20260101_chapter_9/card-a.md)"
