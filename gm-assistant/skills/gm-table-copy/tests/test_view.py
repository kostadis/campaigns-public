"""table_copy.py view: view files and location sections fold in place, recursively."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from view import build_view, section_of

SCRIPT = Path(__file__).resolve().parents[1] / "table_copy.py"


def _campaign(tmp_path, index_md, files=None):
    c = tmp_path / "C"
    (c / "notes" / "locations").mkdir(parents=True)
    (c / "notes" / "locations" / "inn.md").write_text(
        "# The Inn\n\n## Courtyard\n\nCourtyard text here.\n\n### Well\n\nA deep well.\n\n"
        "## Cellar\n\nCellar text here.\n",
        encoding="utf-8",
    )
    (c / "notes" / "statblocks").mkdir()
    (c / "notes" / "statblocks" / "x.md").write_text("# X\n\nStat text.\n", encoding="utf-8")
    view = c / "notes" / "reading_copies" / "s" / "view"
    view.mkdir(parents=True)
    (view / "index.md").write_text(index_md, encoding="utf-8")
    for name, text in (files or {}).items():
        (view / name).write_text(text, encoding="utf-8")
    return c, view


INDEX = (
    "<!-- gm-prep-view: generated from master.md; do not edit -->\n"
    "# Tonight\n\n## Scenes\n\n- [Scene 1](scene-01.md)\n- [Stat block](../../../statblocks/x.md)\n"
    "- [Scene 2](scene-02.md)\n\n## Reference\n\nNothing.\n"
)
SCENE1 = "# Scene 1\n\nGo to [the courtyard](../../../locations/inn.md#courtyard).\n\nBack to [index](index.md).\n"


def _built(tmp_path):
    c, view = _campaign(tmp_path, INDEX, {"scene-01.md": SCENE1})
    return build_view(view, c)


def _fold_body(doc, summary_part):
    """The markup of the first fold whose summary contains summary_part (to its matching close)."""
    start = doc.index(summary_part)
    start = doc.rindex("<details", 0, start)
    depth, i = 0, start
    for m in re.finditer(r"<details|</details>", doc[start:]):
        depth += 1 if m.group(0) == "<details" else -1
        if depth == 0:
            return doc[start : start + m.end()]
    raise AssertionError("unbalanced")


def test_scene_folds_and_location_section_only(tmp_path):
    doc, rep = _built(tmp_path)
    scene = _fold_body(doc, "(scene-01.md)</summary>")
    assert "Courtyard text here." in scene and "A deep well." in scene
    assert "Cellar text here." not in doc
    assert "gm-prep-view: generated" not in doc  # the generated-file comment is not shown


def test_statblock_plain_link(tmp_path):
    doc, _ = _built(tmp_path)
    assert '<a href="../../../statblocks/x.md">Stat block</a>' in doc
    assert "Stat text." not in doc


def test_cycle_marked(tmp_path):
    doc, _ = _built(tmp_path)
    cyc = _fold_body(doc, "already open above")
    assert 'data-kind="cycle"' in cyc and 'href="#view"' in cyc
    assert doc.count("Courtyard text here.") == 1  # no recursion through the cycle


def test_cycle_links_to_ancestor_fold(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n[A](a.md)\n", {"a.md": "# A\n\n[B](b.md)\n", "b.md": "# B\n\n[back](a.md)\n"})
    doc, _ = build_view(view, c)
    fold_id = re.search(r'<details id="([^"]+)" class="bk" data-kind="file"><summary>[^<]*a\.md', doc).group(1)
    cyc = _fold_body(doc, "already open above")
    assert f'href="#{fold_id}"' in cyc


def test_missing_visible_and_reported(tmp_path):
    doc, rep = _built(tmp_path)
    assert "missing: scene-02.md" in doc
    assert any("scene-02.md" in m for m in rep.missing) and len(rep.missing) == 1
    assert rep.folds == doc.count("<details") and rep.size_bytes == len(doc.encode("utf-8"))


def test_bad_anchor_missing(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n[gone](../../../locations/inn.md#nope)\n")
    doc, rep = build_view(view, c)
    assert "missing: ../../../locations/inn.md#nope" in doc
    assert rep.missing and "Courtyard text here." not in doc


def test_whole_location_file_without_anchor(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n[inn](../../../locations/inn.md)\n")
    doc, _ = build_view(view, c)
    assert "Courtyard text here." in doc and "Cellar text here." in doc


def test_table_links(tmp_path):
    md = "# T\n\n| who | where |\n|---|---|\n| [A](a.md) | [A again](a.md) |\n| [B](b.md) | z |\n\nAfter.\n"
    c, view = _campaign(tmp_path, md, {"a.md": "# A\n\nAlpha.\n", "b.md": "# B\n\nBeta.\n"})
    doc, rep = build_view(view, c)
    head, tail = doc.split("</table>", 1)
    assert "<tbody>" in head and "<details" not in head
    assert tail.split("<p>After.</p>")[0].count("<details") == 2
    assert rep.folds == 2


def test_already_played_folded(tmp_path):
    md = (
        "# T\n\n## Beats\n\n### Already played (Ch. 62)\n\n1. Beat one.\n2. Beat two.\n\n"
        "### Tonight\n\n3. Beat three.\n"
    )
    c, view = _campaign(tmp_path, md)
    doc, rep = build_view(view, c)
    played = _fold_body(doc, "Already played (Ch. 62)")
    assert "Beat one." in played and "Beat two." in played and "Beat three." not in played
    assert "open" not in played.split(">", 1)[0]
    assert rep.folds == 1


def test_contents_strip_lists_index_h2(tmp_path):
    doc, _ = _built(tmp_path)
    nav = doc.split("<nav", 1)[1].split("</nav>", 1)[0]
    assert ">Scenes</a>" in nav and ">Reference</a>" in nav
    assert re.search(r'<h2 id="[^"]+">Scenes</h2>', doc)
    assert "<title>Tonight: table copy</title>" in doc


def test_section_of_github_slugs():
    md = "# Inn\n\n## Exterior and courtyard (Scene 3, night)\n\nOut.\n\n### What they see first\n\nA.\n\n" \
         "## The common room\n\n### What they see first\n\nB.\n"
    sec = section_of(md, "exterior-and-courtyard-scene-3-night")
    assert sec.startswith("## Exterior") and "Out." in sec and "A." in sec and "common room" not in sec
    assert section_of(md, "what-they-see-first-1").strip().endswith("B.")
    assert section_of(md, "nope") is None


def test_section_of_real_wayside_inn():
    p = Path("/home/kostadis/phandalin/Phandalin/notes/locations/wayside-inn.md")
    if not p.exists():
        pytest.skip("Phandalin wayside-inn.md not on this machine")
    sec = section_of(p.read_text(encoding="utf-8"), "exterior-and-courtyard-scene-3-night")
    assert sec and sec.startswith("## Exterior and courtyard") and "## The common room" not in sec


def test_module_ids_colliding_across_modules(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n- fight [MODULE M1 §001.1] and [MODULE M2 §001.1], bare §001.1\n")
    hb = tmp_path / "hb"
    for m in ("M1", "M2"):
        (hb / "playbooks" / m).mkdir(parents=True)
        (hb / "playbooks" / m / "x.source.json").write_text(
            json.dumps({"units": [{"id": "001.1", "text": f"{m} text."}]}), encoding="utf-8")
    (c / "config").mkdir()
    (c / "config" / "refs.yaml").write_text("playbooks:\n  - M1\n  - M2\n", encoding="utf-8")
    (c / "config" / "refs.local.yaml").write_text(f"roots:\n  homebrew_private: {hb}\n", encoding="utf-8")
    doc, rep = build_view(view, c)
    assert "M1 text." in doc and "M2 text." in doc
    assert "M1 §001.1" in doc and "M2 §001.1" in doc
    assert rep.unresolved == ["001.1"] and rep.folds == 1


def test_cli_default_output_and_exit_zero(tmp_path):
    c, view = _campaign(tmp_path, INDEX, {"scene-01.md": SCENE1})
    r = subprocess.run([sys.executable, str(SCRIPT), "view", str(view), "--campaign-dir", str(c)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (view / "index.table.html").exists()
    assert "1 missing" in r.stdout and "scene-02.md" in r.stdout


LOC_LINKS = "# T\n\n[inn](../../../locations/inn.md#courtyard)\n"
INN_WITH_LINK = (
    "# The Inn\n\n## Courtyard\n\nSee [the guard](../statblocks/x.md) and [cellar](inn.md#cellar).\n\n"
    "## Cellar\n\nCellar text here.\n"
)


def test_links_in_folded_file_relative_to_page(tmp_path):
    c, view = _campaign(tmp_path, LOC_LINKS)
    (c / "notes" / "locations" / "inn.md").write_text(INN_WITH_LINK, encoding="utf-8")
    doc, _ = build_view(view, c)
    assert '<a href="../../../statblocks/x.md">the guard</a>' in doc
    assert '<a href="../../../locations/inn.md#courtyard">inn</a>' in doc  # folded target's own link


def test_links_relative_to_output_elsewhere(tmp_path):
    c, view = _campaign(tmp_path, LOC_LINKS, {"scene-01.md": "# S\n\n[web](https://x.org/) [top](#t)\n"})
    (c / "notes" / "locations" / "inn.md").write_text(INN_WITH_LINK, encoding="utf-8")
    out = tmp_path / "pages"
    r = subprocess.run([sys.executable, str(SCRIPT), "view", str(view), "--campaign-dir", str(c),
                        "-o", str(out / "p.html")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    doc = (out / "p.html").read_text(encoding="utf-8")
    assert '<a href="../C/notes/statblocks/x.md">the guard</a>' in doc
    assert '<a href="../C/notes/locations/inn.md#courtyard">inn</a>' in doc


def test_external_and_anchor_links_untouched(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n[web](https://x.org/a b) [mail](mailto:a@b.c) [here](#t)\n")
    doc, _ = build_view(view, c, tmp_path)
    assert 'href="mailto:a@b.c"' in doc and 'href="#t"' in doc


def test_non_markdown_under_locations_plain(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n[map](../../../locations/map.png) [notes](../../../locations/n.txt)\n")
    (c / "notes" / "locations" / "map.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe\x00")
    (c / "notes" / "locations" / "n.txt").write_text("plain notes", encoding="utf-8")
    doc, rep = build_view(view, c)
    assert '<a href="../../../locations/map.png">map</a>' in doc
    assert "plain notes" not in doc and rep.folds == 0 and not rep.missing


def test_broken_plain_link_reported(tmp_path):
    md = "# T\n\n[Map](../../../maps/gone.png) [Stat](../../../statblocks/x.md) [Web](https://x.y/z.md)\n"
    c, view = _campaign(tmp_path, md)
    doc, rep = build_view(view, c)
    assert rep.broken == ["../../../maps/gone.png (in index.md)"]
    assert '<a href="../../../maps/gone.png">Map</a>' in doc and rep.folds == 0
    assert rep.missing == []


def test_cli_prints_broken(tmp_path):
    c, view = _campaign(tmp_path, "# T\n\n[Map](../../../maps/gone.png)\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "view", str(view), "--campaign-dir", str(c)],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "broken link: ../../../maps/gone.png (in index.md)" in r.stdout


# ---- tonight's session folder (notes/session_prep/<master-stem>/) folds like view files ----

TONIGHT = "../../../session_prep/s"


def _with_tonight(tmp_path, index_md, files):
    c, view = _campaign(tmp_path, index_md)
    for rel, text in files.items():
        f = c / "notes" / "session_prep" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return c, view


def test_tonight_session_file_folds_whole(tmp_path):
    c, view = _with_tonight(tmp_path, f"# T\n\n**Lines:** [Scene 1]({TONIGHT}/scene-01-walk.md#beat-2)\n", {
        "s/scene-01-walk.md": "# Scene 1: the walk\n\n## Beat 1\n\nFirst.\n\n## Beat 2\n\n"
                              "In the [courtyard](../../locations/inn.md#courtyard). [Again](scene-01-walk.md). "
                              "[Gone](gone.md). [Old](../other/x.md).\n",
        "other/x.md": "# Other session\n\nNot tonight.\n",
    })
    doc, rep = build_view(view, c)
    fold = _fold_body(doc, f"Scene 1: the walk ({TONIGHT}/scene-01-walk.md)</summary>")
    assert "First." in fold  # the whole file, not the anchor's section
    assert "Courtyard text here." in fold
    assert "already open above" in fold  # its link to itself is a cycle
    assert "missing: gone.md" in fold and any("gone.md" in m for m in rep.missing)
    assert "Not tonight." not in doc  # another session's folder stays a plain link
    assert rep.reached == ["index.md"]  # reached lists view files only


def test_other_session_folder_stays_plain(tmp_path):
    c, view = _with_tonight(tmp_path, "# T\n\n[Old](../../../session_prep/s2/x.md)\n",
                            {"s2/x.md": "# X\n\nOld text.\n"})
    doc, rep = build_view(view, c)
    assert "Old text." not in doc and rep.folds == 0


def test_no_fold_paths_stay_plain_links(tmp_path):
    c, view = _with_tonight(tmp_path, f"# T\n\n[Card]({TONIGHT}/card.md) [Sheet]({TONIGHT}/sheet.md)\n", {
        "s/card.md": "# Card\n\nPre-merge text.\n",
        "s/sheet.md": "# Sheet\n\nRun sheet text.\n",
    })
    card = c / "notes" / "session_prep" / "s" / "card.md"
    doc, rep = build_view(view, c, no_fold={card})
    assert "Pre-merge text." not in doc and f'href="{TONIGHT}/card.md"' in doc
    assert "Run sheet text." in doc and not rep.broken
    doc, _ = build_view(view, c)  # default: everything in tonight's folder folds
    assert "Pre-merge text." in doc
