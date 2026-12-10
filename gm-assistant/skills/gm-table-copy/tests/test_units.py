import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from units import ModuleUnits


def _mod(root, name, units, kind="source"):
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"x.{kind}.json").write_text(
        json.dumps({"file": "x", "sections": [], "units": [{"id": i, "text": t} for i, t in units]}),
        encoding="utf-8",
    )
    return d


def _mu(tmp_path):
    a = _mod(tmp_path, "A", [("017.1", "A one"), ("041.2", "a2"), ("041.12", "a12"), ("041.13", "a13"), ("009.1", "uniq")])
    b = _mod(tmp_path, "B", [("017.1", "B one")])
    _mod(tmp_path, "A", [("041.2", "a2"), ("041.3", "ctx")], kind="context")
    return ModuleUnits({"A": a, "B": b})


def test_named_module_wins(tmp_path):
    assert _mu(tmp_path).resolve("[MODULE B §017.1]").units == [("B", "017.1", "B one")]


def test_bare_collision_unresolved(tmp_path):
    r = _mu(tmp_path).resolve("§017.1")
    assert r.unresolved == ["017.1"] and r.units == []


def test_bare_unique_resolves(tmp_path):
    assert _mu(tmp_path).resolve("[§009.1]").units == [("A", "009.1", "uniq")]


def test_range_and_short_range(tmp_path):
    r = _mu(tmp_path).resolve("§041.12–13")
    assert [u[1] for u in r.units] == ["041.12", "041.13"]


def test_list(tmp_path):
    r = _mu(tmp_path).resolve("§041.2, §041.12–13")
    assert [u[1] for u in r.units] == ["041.2", "041.12", "041.13"]


def test_dedupe_source_and_context(tmp_path):
    assert len(_mu(tmp_path).resolve("§041.2").units) == 1


def test_module_with_trailing_notes_and_unfound(tmp_path):
    r = _mu(tmp_path).resolve("[MODULE A §041.2; scene-05l beat 1]")
    assert r.units == [("A", "041.2", "a2")]
    assert _mu(tmp_path).resolve("[MODULE A §099.9]").unresolved == ["099.9"]


def test_name_only_counted(tmp_path):
    mu = _mu(tmp_path)
    assert mu.resolve("[MODULE §Aftermath]").name_only == 1
    assert mu.resolve("[MODULE]").name_only == 1


def test_from_refs(tmp_path):
    root = tmp_path / "root"
    _mod(root / "playbooks", "A", [("017.1", "A one")])
    camp = tmp_path / "camp"
    (camp / "config").mkdir(parents=True)
    (camp / "config" / "refs.yaml").write_text("playbooks:\n  - A\n")
    (camp / "config" / "refs.local.yaml").write_text(f"roots:\n  homebrew_private: {root}\n")
    assert ModuleUnits.from_refs(camp).resolve("§017.1").units == [("A", "017.1", "A one")]


def test_from_folders(tmp_path):
    d = _mod(tmp_path, "Z", [("001.1", "z")])
    assert ModuleUnits.from_folders([d]).resolve("[MODULE Z §001.1]").units[0][0] == "Z"


def test_named_undeclared_module_never_falls_back(tmp_path):
    r = _mu(tmp_path).resolve("[MODULE C §009.1]")
    assert r.units == [] and r.unresolved == ["C:009.1"]
    assert _mu(tmp_path).resolve("[MODULE SLW §009.1]").unresolved == ["SLW:009.1"]
    assert _mu(tmp_path).resolve("see §009.1").units[0][0] == "A"


def test_from_refs_missing_module_folder(tmp_path):
    camp = tmp_path / "camp"
    (camp / "config").mkdir(parents=True)
    (camp / "config" / "refs.yaml").write_text("playbooks:\n  - Nope\n")
    (camp / "config" / "refs.local.yaml").write_text(f"roots:\n  homebrew_private: {tmp_path}\n")
    with pytest.raises(FileNotFoundError, match="Nope"):
        ModuleUnits.from_refs(camp)


def test_from_folders_missing_or_empty_folder(tmp_path):
    with pytest.raises(FileNotFoundError, match="Gone"):
        ModuleUnits.from_folders([tmp_path / "Gone"])
    (tmp_path / "Empty").mkdir()
    with pytest.raises(FileNotFoundError, match="Empty"):
        ModuleUnits.from_folders([tmp_path / "Empty"])


def test_reversed_range_unresolved_whole_cite(tmp_path):
    r = _mu(tmp_path).resolve("[MODULE A §041.13–12]")
    assert r.units == [] and r.unresolved == ["[MODULE A §041.13–12]"]


def test_cross_section_range_unresolved_whole_cite(tmp_path):
    r = _mu(tmp_path).resolve("§041.30–042.2")
    assert r.units == [] and r.unresolved == ["§041.30–042.2"]


def test_bad_range_does_not_block_other_items(tmp_path):
    r = _mu(tmp_path).resolve("§041.2, §041.13–12")
    assert [u[1] for u in r.units] == ["041.2"] and r.unresolved == ["§041.2, §041.13–12"]
