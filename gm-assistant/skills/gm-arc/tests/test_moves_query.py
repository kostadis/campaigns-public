"""moves.py chain, who, at, coverage; plus Task 4 review fixes."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row, write_calendar  # noqa: E402
from test_moves_check import CheckBase, moves  # noqa: E402


class QueryBase(CheckBase):
    def load(self, rows):
        self.moves_file(rows=rows)
        return moves.load_campaign(str(self.root))

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = moves.main([*argv, "--campaign-dir", str(self.root)])
        return rc, out.getvalue(), err.getvalue()


class ChainTests(QueryBase):
    ROWS = [move_row(id="x.a.1"),
            move_row(id="x.b.1", reacts_to="x.a.1"),
            move_row(id="x.c.1", trigger="after:x.b.1")]

    def test_chain_depth_one_and_two(self):
        c = self.load(self.ROWS)
        self.assertEqual([(d, m.id) for d, m in moves.chain(c, "x.a.1")], [(1, "x.b.1")])
        self.assertEqual([(d, m.id) for d, m in moves.chain(c, "x.a.1", 2)],
                         [(1, "x.b.1"), (2, "x.c.1")])

    def test_cycle_terminates(self):
        c = self.load([move_row(id="x.a.1", reacts_to="x.b.1"),
                       move_row(id="x.b.1", reacts_to="x.a.1")])
        self.assertEqual([(d, m.id) for d, m in moves.chain(c, "x.a.1", 9)], [(1, "x.b.1")])

    def test_bad_trigger_skipped(self):
        c = self.load([move_row(id="x.a.1"), move_row(id="x.b.1", trigger="garbage"),
                       move_row(id="x.c.1", trigger="after:x.a.1")])
        self.assertEqual([m.id for _, m in moves.chain(c, "x.a.1")], ["x.c.1"])

    def test_cli(self):
        self.load(self.ROWS)
        rc, out, _ = self.run_cli("chain", "x.a.1", "--depth", "2")
        self.assertEqual(rc, 0)
        self.assertEqual(out.splitlines(), ["  x.b.1 — A: does it [day:1]",
                                            "    x.c.1 — A: does it [after:x.b.1]"])
        data = json.loads(self.run_cli("chain", "x.a.1", "--json")[1])
        self.assertEqual(data[0]["depth"], 1)
        self.assertEqual(data[0]["move"]["id"], "x.b.1")
        self.assertEqual(self.run_cli("chain", "x.zz.9")[0], 2)


class WhoTests(QueryBase):
    def setUp(self):
        super().setUp()
        (self.root / "docs" / "arcs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "arcs" / "a.md").write_text("x\n→ move x.mother.2\n")
        (self.root / "notes" / "deep").mkdir(parents=True)
        (self.root / "notes" / "deep" / "mother_strategy.md").write_text("# s\n")

    def rows(self):
        return [move_row(id="x.mother.1", actor="Mother", reacts_to="x.kid.1"),
                move_row(id="x.mother.2", actor="Mother"),
                move_row(id="x.kid.1", actor="Kid"),
                move_row(id="x.kid.2", actor="Kid", trigger="after:x.mother.1"),
                move_row(id="x.kid.3", actor="Kid", reacts_to="x.mother.2")]

    def test_who(self):
        res = moves.who(self.load(self.rows()), "mother")
        self.assertEqual([m.id for m in res["moves"]], ["x.mother.1", "x.mother.2"])
        self.assertEqual(res["pointers"], ["docs/arcs/a.md:2"])
        self.assertEqual(res["strategy_doc"], "notes/deep/mother_strategy.md")
        self.assertEqual(res["reacts_to"], ["x.kid.1"])
        self.assertEqual(res["reacted_by"], ["x.kid.2", "x.kid.3"])

    def test_who_slug_form_and_unknown(self):
        c = self.load([move_row(id="x.old-man.1", actor="Old Man")])
        self.assertEqual(len(moves.who(c, "old-man")["moves"]), 1)
        self.assertEqual(len(moves.who(c, "OLD MAN")["moves"]), 1)
        res = moves.who(c, "nobody")
        self.assertEqual(res, {"moves": [], "pointers": [], "reacts_to": [],
                               "reacted_by": [], "strategy_doc": None})

    def test_cli(self):
        self.load(self.rows())
        rc, out, _ = self.run_cli("who", "Mother")
        self.assertEqual(rc, 0)
        self.assertIn("x.mother.1", out)
        self.assertIn("notes/deep/mother_strategy.md", out)
        data = json.loads(self.run_cli("who", "Mother", "--json")[1])
        self.assertEqual(data["moves"][0]["id"], "x.mother.1")
        rc, out, _ = self.run_cli("who", "nobody")
        self.assertEqual((rc, out), (0, "no moves for nobody\n"))


class AtTests(QueryBase):
    def test_at_orders_by_day(self):
        c = self.load([move_row(id="x.a.1", trigger="after:x.a.2"),
                       move_row(id="x.a.2", trigger="day:12"),
                       move_row(id="x.a.3", trigger="day:9"),
                       move_row(id="x.a.5", where="elsewhere")])
        self.assertEqual([m.id for m in moves.at(c, "keep")], ["x.a.3", "x.a.2", "x.a.1"])

    def test_at_cross_sandbox_suffix(self):
        c = self.load([move_row(id="x.a.1", where="phandalin:keep"), move_row(id="x.a.2")])
        self.assertEqual(sorted(m.id for m in moves.at(c, "keep")), ["x.a.1", "x.a.2"])
        self.assertEqual(moves.at(c, "eep"), [])

    def test_cli(self):
        self.load([move_row(id="x.a.1")])
        rc, out, _ = self.run_cli("at", "keep")
        self.assertEqual((rc, out), (0, "  x.a.1 — A: does it [day:1]\n"))
        self.assertEqual(json.loads(self.run_cli("at", "keep", "--json")[1])[0]["id"], "x.a.1")


PLAYBOOK = """# PB

## Overview

### 0. Not a step §1.1

## Running order

### 1. Rally the Lines, Part One: go
Say it. [§208.5]

### 2. Hold: stuff
Text [§208.31, §208.37] and more

### 3. Last [§208.5–7]
Also §208.57 here.

### 4. Nothing cited
No ids.

## Easy to miss

### 5. outside §208.99
"""


class CoverageTests(QueryBase):
    def write_pb(self, text=PLAYBOOK):
        d = self.root / "playbooks"
        d.mkdir(parents=True, exist_ok=True)
        (d / "pb.md").write_text(text, encoding="utf-8")

    def test_coverage(self):
        self.write_pb()
        c = self.load([move_row(default="see pb §208.31")])
        self.assertEqual(moves.coverage(c, "pb"),
                         [("1. Rally the Lines, Part One: go", ["208.5"]),
                          ("3. Last [§208.5–7]", ["208.5", "208.57"]),
                          ("4. Nothing cited", [])])

    def test_other_stem_or_bare_cite_does_not_cover(self):
        self.write_pb()
        c = self.load([move_row(id="x.a.1", default="see other §208.31"),
                       move_row(id="x.a.2", default="bare §208.31")])
        self.assertIn(("2. Hold: stuff", ["208.31", "208.37"]), moves.coverage(c, "pb"))

    def test_found_in_a_module_folder(self):
        d = self.root / "playbooks" / "MOD"
        d.mkdir(parents=True)
        (d / "pb.md").write_text(PLAYBOOK, encoding="utf-8")
        c = self.load([move_row(default="see pb §208.31")])
        self.assertEqual(len(moves.coverage(c, "pb")), 3)

    def test_same_stem_in_two_module_folders_is_refused(self):
        for mod in ("A", "B"):
            d = self.root / "playbooks" / mod
            d.mkdir(parents=True)
            (d / "pb.md").write_text(PLAYBOOK, encoding="utf-8")
        self.load([move_row(default="see pb §208.31")])
        rc, _, err = self.run_cli("coverage", "pb")
        self.assertEqual(rc, 2)
        self.assertIn("ambiguous playbook pb.md", err)

    def test_non_utf8_playbook(self):
        self.write_pb()
        (self.root / "playbooks" / "pb.md").write_bytes(b"\xff\xfe\xff")
        rc, _, err = self.run_cli("coverage", "pb")
        self.assertEqual(rc, 2)
        self.assertIn("(not UTF-8)", err)
        self.assertNotIn("no playbook", err)

    def test_cli(self):
        self.write_pb()
        self.load([move_row(default="see pb §208.31")])
        rc, out, _ = self.run_cli("coverage", "pb")
        self.assertEqual(rc, 0)
        self.assertEqual(out.splitlines(), ["  1. Rally the Lines, Part One: go — 208.5",
                                            "  3. Last [§208.5–7] — 208.5, 208.57",
                                            "  4. Nothing cited — ",
                                            "3 of 4 steps uncovered"])
        data = json.loads(self.run_cli("coverage", "pb", "--json")[1])
        self.assertEqual(data[2], {"heading": "4. Nothing cited", "ids": []})

    def test_missing_playbook(self):
        self.load([move_row()])
        rc, out, err = self.run_cli("coverage", "nope")
        self.assertEqual(rc, 2)
        self.assertIn("no playbook", err)
        self.assertIn("nope.md", err)


class Task4ReviewFixes(QueryBase):
    def test_non_utf8_strategy_reported_once(self):
        strat = self.root / "notes" / "s"
        strat.mkdir(parents=True)
        (strat / "z_strategy.md").write_bytes(b"\xff\xff")
        errs = self.run_check()
        hits = [e for e in errs if e.endswith("z_strategy.md: cannot read (not UTF-8)")]
        self.assertEqual(len(hits), 1, errs)

    def test_read_party_at(self):
        self.assertEqual(moves.read_party_at(write_calendar(self.root)), "western-forward-base")
        self.assertIsNone(moves.read_party_at(write_calendar(self.root, party_at=None)))
        self.assertEqual(moves.read_party_at(write_calendar(self.root, today="**Today:** Day ?")),
                         "western-forward-base")
        self.assertIsNone(moves.read_party_at(str(self.root / "missing.md")))
        self.assertEqual(moves.read_today(write_calendar(self.root)), (9, "western-forward-base"))

    def test_due_day_with_unreadable_today_keeps_party_at(self):
        write_calendar(self.root, today="**Today:** Day ?", party_at="keep")
        self.moves_file(rows=[move_row(id="x.a.1")])
        rc, out, _ = self.run_cli("due", "--day", "3")
        self.assertEqual(rc, 0)
        self.assertIn("(party here)", out)


if __name__ == "__main__":
    unittest.main()
