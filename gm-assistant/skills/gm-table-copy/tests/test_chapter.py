"""table_copy.py chapter: folds carry the cited units; read-aloud already quoted is not repeated."""
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "table_copy.py"


def build(tmp_path, md, out_name="out.html"):
    d = tmp_path / "MOD"
    d.mkdir(exist_ok=True)
    (d / "MOD-001-x.source.json").write_text(json.dumps({"units": [
        {"id": "001.1", "text": "The door is iron & old."},
        {"id": "001.2", "text": "Two ghouls wait behind it."},
        {"id": "001.3", "text": "A third unit."},
    ]}), encoding="utf-8")
    (d / "MOD-001-x.md").write_text(md, encoding="utf-8")
    out = tmp_path / out_name
    r = subprocess.run([sys.executable, str(SCRIPT), "chapter", "--title", "Ch 1", str(d / "MOD-001-x.md"),
                        "-o", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return out.read_text(encoding="utf-8"), r


def test_fold_has_cited_units_and_ranges(tmp_path):
    html, _ = build(tmp_path, "# X — as the module runs it\n\n## Beat\n- **Do:** fight. [§001.2–001.3]\n")
    assert html.count("<details") == 1
    assert "Two ghouls wait behind it." in html and "A third unit." in html
    assert "The door is iron &amp; old." not in html  # not cited
    assert "<title>MOD Ch 1: table copy</title>" in html


def test_read_aloud_not_repeated(tmp_path):
    md = "# X\n\n## Beat\n- **Read aloud:** [§001.1]\n\n> The door is iron & old.\n"
    html, _ = build(tmp_path, md)
    assert html.count("The door is iron &amp; old.") == 1
    assert re.search(r"<blockquote>\s*<p>The door is iron &amp; old.</p>", html)
    assert "<details" not in html


def test_missing_unit_warns(tmp_path):
    _, r = build(tmp_path, "# X\n\n## Beat\n- gone [§001.9]\n")
    assert "001.9" in r.stderr


def test_fold_state_ids_stable(tmp_path):
    md = "# X\n\nIntro [§001.1]\n\n## Beat\n- fight [§001.2]\n- more [§001.3]\n\n## Other\nText §001.1\n"
    a, _ = build(tmp_path, md, "a.html")
    b, _ = build(tmp_path, md, "b.html")
    ids = re.findall(r'<details id="([^"]+)"', a)
    assert len(ids) == 4 == len(set(ids))
    assert ids == re.findall(r'<details id="([^"]+)"', b)
    assert ids[0] == "pb-MOD-001-x-1"
    assert "localStorage" in a
