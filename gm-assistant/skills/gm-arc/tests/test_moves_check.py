"""moves.py check: load a campaign and validate it."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row, write_moves  # noqa: E402

SPEC = importlib.util.spec_from_file_location("moves", HERE.parent / "moves.py")
moves = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(moves)

PLACES = [("keep", "The Keep", "stage")]
CHOICES = [("rescue", "Rescue", "open", "src")]


class CheckBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        env = mock.patch.dict(os.environ, {"GM_PLAYBOOKS_DIR": str(self.root / "playbooks")})
        env.start()
        self.addCleanup(env.stop)
        self.sb = self.root / "docs" / "arcs" / "sandboxes"
        self.sb.mkdir(parents=True)

    def moves_file(self, name="x-moves.md", rows=None, places=PLACES, choices=CHOICES):
        if rows is None:
            rows = [move_row()]
        return write_moves(self.sb, name, places, choices, rows)

    def run_check(self, asked=(), asked_on=None):
        c = moves.load_campaign(str(self.root))
        return moves.check(c, asked, asked_on)

    def assertErr(self, sub, errs):
        self.assertTrue(any(sub in e for e in errs), f"{sub!r} not in {errs}")
        for e in errs:
            self.assertRegex(e, r"^.+:\d+: |^.+: ")


class CheckTests(CheckBase):
    def test_clean_campaign_passes(self):
        self.moves_file()
        self.assertEqual(self.run_check(), [])

    def test_duplicate_id_across_sandboxes(self):
        self.moves_file("x-moves.md")
        self.moves_file("y-moves.md")
        self.assertErr("duplicate id", self.run_check())

    def test_bad_id_format(self):
        self.moves_file(rows=[move_row(id="Maerimydra.Mother.one")])
        self.assertErr("bad id", self.run_check())

    def test_unknown_state(self):
        self.moves_file(rows=[move_row(state="sleeping")])
        self.assertErr("bad state", self.run_check())

    def test_fired_offscreen_state_ok(self):
        self.moves_file(rows=[move_row(state="fired  offscreen Day 3 - x")])
        self.assertEqual(self.run_check(), [])

    def test_bad_committed_tag(self):
        self.moves_file(rows=[move_row(state="fired Ch. 1 [committed GM 2026]")])
        self.assertErr("bad committed tag", self.run_check())
        self.moves_file(rows=[move_row(state="fired Ch. 1 [committed]")])
        self.assertErr("bad committed tag", self.run_check())
        self.moves_file(rows=[move_row(state="fired Ch. 1 [committed GM 2026-11-26]")])
        self.assertEqual(self.run_check(), [])

    def test_bad_trigger(self):
        self.moves_file(rows=[move_row(trigger="soon")])
        self.assertErr("bad trigger", self.run_check())

    def test_where_must_resolve(self):
        self.moves_file(rows=[move_row(where="nowhere")])
        self.assertErr("unknown place", self.run_check())

    def test_cross_sandbox_where(self):
        write_moves(self.sb, "phandalin-moves.md", [("leilon-road", "Road", "s")], (), [])
        self.moves_file(rows=[move_row(where="phandalin:leilon-road")])
        self.assertEqual(self.run_check(), [])
        self.moves_file(rows=[move_row(where="phandalin:nope")])
        self.assertErr("unknown place", self.run_check())
        self.moves_file(rows=[move_row(where="ghost:keep")])
        self.assertErr("unknown place", self.run_check())

    def test_default_cite_must_resolve(self):
        stem = "DDEX316A-208-surprise-visit-from-mother"
        pb = self.root / "playbooks"
        pb.mkdir(parents=True)
        (pb / f"{stem}.source.json").write_text(json.dumps({"units": [{"id": "208.1"}]}))
        self.moves_file(rows=[move_row(default=f"{stem} §208.1")])
        self.assertEqual(self.run_check(), [])
        self.moves_file(rows=[move_row(default=f"{stem} §208.999")])
        self.assertErr(f"not in {stem}", self.run_check())
        self.moves_file(rows=[move_row(default="other-stem §1.1")])
        self.assertErr("no playbook source", self.run_check())

    def test_after_and_reacts_to_ids_must_exist(self):
        self.moves_file(rows=[move_row(trigger="after:m.zz.1")])
        self.assertErr("unknown move", self.run_check())
        self.moves_file(rows=[move_row(reacts_to="m.zz.1")])
        self.assertErr("unknown move", self.run_check())

    def test_after_token_must_be_declared(self):
        rows = [move_row(id="x.a.1", outcomes="won · lost"),
                move_row(id="x.a.2", trigger="after:x.a.1=drawn")]
        self.moves_file(rows=rows)
        self.assertErr("undeclared outcome", self.run_check())
        rows[1] = move_row(id="x.a.2", trigger="after:x.a.1=won")
        self.moves_file(rows=rows)
        self.assertEqual(self.run_check(), [])

    def test_party_slug_must_exist(self):
        self.moves_file(rows=[move_row(trigger="party:ghost")])
        self.assertErr("unknown party choice", self.run_check())

    def test_duplicate_place_and_party_choice(self):
        self.moves_file(places=PLACES * 2)
        self.assertErr("duplicate place", self.run_check())
        self.moves_file(choices=CHOICES * 2)
        self.assertErr("duplicate party choice", self.run_check())

    def test_knows_must_be_ledger_row(self):
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "grazzt_strategy.md").write_text("| L4 | a | b |\n|---|---|---|\n")
        self.moves_file(rows=[move_row(knows="grazzt_strategy#L4")])
        self.assertEqual(self.run_check(), [])
        self.moves_file(rows=[move_row(knows="grazzt_strategy#L99")])
        self.assertErr("unknown ledger row", self.run_check())

    def test_committed_needs_present_and_elsewhere(self):
        self.moves_file(rows=[move_row(commit="committed [GM 2026-11-26]", elsewhere="")])
        self.assertErr("committed without", self.run_check())
        self.moves_file(rows=[move_row(commit="committed [GM 2026-11-26]", elsewhere="gone")])
        self.assertEqual(self.run_check(), [])
        self.moves_file(rows=[move_row(commit="maybe")])
        self.assertErr("bad commit", self.run_check())

    def test_asked_needs_state_change(self):
        self.moves_file(rows=[move_row(id="m.a.1")])
        self.assertErr("asked but still pending", self.run_check(asked=["m.a.1"]))
        self.assertErr("unknown move", self.run_check(asked=["m.q.9"]))
        self.moves_file(rows=[move_row(id="m.a.1", state="held [GM 2026-11-26]")])
        self.assertEqual(self.run_check(asked=["m.a.1"], asked_on="2026-11-26"), [])

    def test_pipe_in_cell_reports_width(self):
        self.moves_file(rows=[move_row(move="a | b")])
        self.assertErr("expected 15 cells, got 16", self.run_check())

    def test_dangling_pointer_in_arc(self):
        arcs = self.root / "docs" / "arcs"
        (arcs / "a.md").write_text("see → move m.x.9\nalso -> move m.x.8\n")
        errs = self.run_check()
        self.assertErr("dangling pointer", errs)
        self.assertEqual(len([e for e in errs if "dangling" in e]), 2)

    def test_empty_campaign(self):
        self.assertEqual(self.run_check(), [])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = moves.main(["check", "--campaign-dir", str(self.root)])
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue().splitlines(), ["0 moves, 0 files", "PASS"])


class CliTests(CheckBase):
    def test_cli_fail_output_and_exit(self):
        self.moves_file(rows=[move_row(where="nowhere")])
        out = io.StringIO()
        with contextlib.redirect_stdout(out), \
                mock.patch.object(sys, "argv", ["moves.py", "check", "--campaign-dir", str(self.root)]):
            rc = moves.main()
        lines = out.getvalue().splitlines()
        self.assertEqual(rc, 1)
        self.assertEqual(lines[0], "1 moves, 1 files")
        self.assertTrue(lines[1].startswith("  ") and "unknown place" in lines[1])
        self.assertEqual(lines[-1], "FAIL (1)")

    def test_cli_asked(self):
        self.moves_file(rows=[move_row(id="m.a.1")])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = moves.main(["check", "--campaign-dir", str(self.root), "--asked", "m.a.1,m.b.2"])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL (2)", out.getvalue())


class DraftTests(CheckBase):
    def setUp(self):
        super().setUp()
        self.scratch = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.scratch, ignore_errors=True))

    def draft(self, name="x-moves.md", rows=None):
        if rows is None:
            rows = [move_row()]
        return write_moves(self.scratch, name, PLACES, CHOICES, rows)

    def tree(self):
        return sorted((str(p.relative_to(self.root)), p.read_bytes())
                      for p in self.root.rglob("*") if p.is_file())

    def test_draft_error_cites_draft_path(self):
        d = self.draft(rows=[move_row(where="nowhere")])
        c = moves.load_campaign(str(self.root), [str(d)])
        errs = moves.check(c, ())
        self.assertErr("unknown place", errs)
        self.assertTrue(all(str(d) in e for e in errs), errs)

    def test_draft_replaces_same_name_on_disk(self):
        self.moves_file(rows=[move_row(where="nowhere")])
        d = self.draft(rows=[move_row(id="m.new.1")])
        c = moves.load_campaign(str(self.root), [str(d)])
        self.assertEqual(moves.check(c, ()), [])
        self.assertEqual(list(c.moves), ["m.new.1"])
        self.assertEqual(len(c.files), 1)

    def test_draft_with_new_name_is_added(self):
        self.moves_file("x-moves.md", rows=[move_row(id="m.a.1")])
        d = self.draft("y-moves.md", rows=[move_row(id="m.b.1")])
        c = moves.load_campaign(str(self.root), [str(d)])
        self.assertEqual(sorted(c.moves), ["m.a.1", "m.b.1"])

    def test_coverage_counts_draft_defaults(self):
        pb = self.root / "playbooks"
        pb.mkdir(parents=True)
        (pb / "pb.md").write_text(
            "## Running order\n\n### 1. Step one [§208.5]\n\nx\n\n## Easy to miss\n", encoding="utf-8")
        before = moves.coverage(moves.load_campaign(str(self.root)), "pb")
        d = self.draft(rows=[move_row(default="pb §208.5")])
        after = moves.coverage(moves.load_campaign(str(self.root), [str(d)]), "pb")
        self.assertEqual(len(before), 1)
        self.assertEqual(after, [])

    def test_cli_draft_flag_writes_nothing(self):
        self.moves_file(rows=[move_row(id="m.a.1")])
        pb = self.root / "playbooks"
        pb.mkdir(parents=True)
        (pb / "pb.md").write_text("## Running order\n\n### 1. S [§208.5]\n\nx\n", encoding="utf-8")
        d = self.draft(rows=[move_row(id="m.a.1", where="nowhere", default="pb §208.5")])
        snap = self.tree()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = moves.main(["check", "--campaign-dir", str(self.root), "--draft", str(d)])
        self.assertEqual(rc, 1)
        self.assertIn(str(d), out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = moves.main(["coverage", "pb", "--campaign-dir", str(self.root), "--draft", str(d)])
        self.assertEqual(rc, 0)
        self.assertIn("0 of 1 steps uncovered", out.getvalue())
        self.assertEqual(self.tree(), snap)


if __name__ == "__main__":
    unittest.main()
