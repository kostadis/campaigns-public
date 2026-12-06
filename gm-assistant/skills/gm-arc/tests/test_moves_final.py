"""moves.py final-review fixes: multi-unit defaults, fork tokens, held, GM stamps,
ledger ids, who matching and strategy lookup, unreadable --draft."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row  # noqa: E402
from test_moves_check import CheckBase, moves  # noqa: E402

STEM = "DDEX316A-208-surprise-visit-from-mother"


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = moves.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


class CitedUnitsTests(CheckBase):
    def playbook(self, units=("208.31",)):
        pb = self.root / "notes" / "module_playbooks"
        pb.mkdir(parents=True, exist_ok=True)
        (pb / f"{STEM}.source.json").write_text(json.dumps({"units": [{"id": u} for u in units]}))
        return pb

    def test_cited_units_carries_stem(self):
        self.assertEqual(moves.cited_units(f"{STEM} §208.31, §208.999"),
                         [(STEM, "208.31"), (STEM, "208.999")])
        self.assertEqual(moves.cited_units("a §1.1, §1.2; b §2.1, §2.2"),
                         [("a", "1.1"), ("a", "1.2"), ("b", "2.1"), ("b", "2.2")])
        self.assertEqual(moves.cited_units("§3.1 then pb §3.2"), [(None, "3.1"), ("pb", "3.2")])
        self.assertEqual(moves.cited_units("—"), [])

    def test_check_every_unit(self):
        self.playbook()
        self.moves_file(rows=[move_row(default=f"{STEM} §208.31, §208.999")])
        errs = self.run_check()
        self.assertErr(f"§208.999 not in {STEM}.source.json", errs)
        self.assertEqual(len(errs), 1, errs)

    def test_check_unit_without_stem(self):
        self.moves_file(rows=[move_row(default="§208.31 as written")])
        self.assertErr("§208.31 has no playbook stem", self.run_check())

    def test_coverage_uses_carried_stem(self):
        pb = self.playbook(("208.31", "208.37"))
        (pb / f"{STEM}.md").write_text(
            "## Running order\n\n### 1. A [§208.31]\n\n### 2. B [§208.37]\n", encoding="utf-8")
        c = moves.load_campaign(str(self.root))
        self.assertEqual(len(moves.coverage(c, STEM)), 2)
        self.moves_file(rows=[move_row(default=f"{STEM} §208.31, §208.37")])
        self.assertEqual(moves.coverage(moves.load_campaign(str(self.root)), STEM), [])


class ForkTokenTests(CheckBase):
    def test_fired_needs_declared_token(self):
        for st in ("fired Ch. 61", "fired offscreen Day 3"):
            self.moves_file(rows=[move_row(outcomes="won · lost", state=st)])
            self.assertErr("fired without outcome token", self.run_check())
        self.moves_file(rows=[move_row(outcomes="won · lost", state="fired Ch. 61 [drawn]")])
        self.assertErr("outcome token 'drawn' not declared", self.run_check())
        self.moves_file(rows=[move_row(outcomes="won · lost", state="fired offscreen Ch. 61 [lost]")])
        self.assertEqual(self.run_check(), [])

    def test_no_outcomes_needs_no_token(self):
        self.moves_file(rows=[move_row(state="fired Ch. 61")])
        self.assertEqual(self.run_check(), [])

    def test_committed_tag_is_not_a_token(self):
        self.moves_file(rows=[move_row(outcomes="won · lost",
                                       state="fired Ch. 61 [committed GM 2026-11-01] [won]")])
        self.assertEqual(self.run_check(), [])


class GmStampTests(CheckBase):
    def test_held_and_changed_need_stamp(self):
        for kind in ("held", "changed"):
            self.moves_file(rows=[move_row(state=f"{kind} — GM said not yet")])
            self.assertErr(f"{kind} without [GM yyyy-mm-dd]", self.run_check())
            self.moves_file(rows=[move_row(state=f"{kind} [GM 2026-11-20] — not yet")])
            self.assertEqual(self.run_check(), [])


class HeldDueTests(CheckBase):
    def report(self, rows, day):
        self.moves_file(rows=rows)
        return moves.due(moves.load_campaign(str(self.root)), day, None)

    def test_held_stays_live(self):
        r = self.report([move_row(id="x.a.1", trigger="day:3", state="held [GM 2026-11-20]")], 5)
        self.assertEqual([i.move.id for i in r.ask], ["x.a.1"])
        self.assertEqual(r.ask[0].held_since, "2026-11-20")
        r = self.report([move_row(id="x.a.1", trigger="day:9", state="held [GM 2026-11-20]")], 5)
        self.assertEqual(r.ask, [])

    def test_pending_has_no_held_since(self):
        self.assertIsNone(self.report([move_row()], 5).ask[0].held_since)

    def test_held_committed_asks_and_when(self):
        r = self.report([move_row(id="x.a.1", state="held [GM 2026-11-20]",
                                  commit="committed [GM 2026-11-01]", elsewhere="e"),
                         move_row(id="x.b.1", trigger="day:1 & when:x", state="held [GM 2026-11-21]")], 5)
        self.assertEqual([i.move.id for i in r.committed], [])
        self.assertEqual([i.move.id for i in r.ask], ["x.a.1"])
        self.assertEqual([(i.move.id, i.held_since) for i in r.conditions], [("x.b.1", "2026-11-21")])

    def test_cli_text_and_json(self):
        self.moves_file(rows=[move_row(id="x.a.1", state="held [GM 2026-11-20] — not yet")])
        rc, out, _ = run_cli("due", "--campaign-dir", str(self.root), "--day", "5")
        self.assertEqual(rc, 0)
        self.assertIn("  x.a.1 — A: does it (?) (held since 2026-11-20)", out.splitlines())
        data = json.loads(run_cli("due", "--campaign-dir", str(self.root), "--day", "5", "--json")[1])
        self.assertEqual(data["ask"][0]["held_since"], "2026-11-20")


class LedgerIdTests(CheckBase):
    def test_multi_letter_ledger_ids(self):
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "velasta_strategy.md").write_text(
            "| id | x |\n|---|---|\n| VL2 | a |\n| D1 | b |\n| H3 | c |\n| V4 | d |\n| L7 | e |\n")
        ks = ",".join(f"velasta_strategy#{i}" for i in ("VL2", "D1", "H3", "V4", "L7"))
        self.moves_file(rows=[move_row(knows=ks)])
        self.assertEqual(self.run_check(), [])
        for bad in ("velasta_strategy#vl2", "velasta_strategy#VL", "velasta_strategy#id"):
            self.moves_file(rows=[move_row(knows=bad)])
            self.assertErr("unknown ledger row", self.run_check())


class WhoMatchTests(CheckBase):
    def setUp(self):
        super().setUp()
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "dorina-tsarran_strategy.md").write_text("# d\n")
        (notes / "grazzt_strategy.md").write_text("# g\n")
        self.moves_file(rows=[move_row(id="x.dorina-tsarran.1", actor="Dorina T'sarran"),
                              move_row(id="x.grazzt.1", actor="Graz'zt")])
        self.c = moves.load_campaign(str(self.root))

    def ids(self, name):
        return [m.id for m in moves.who(self.c, name)["moves"]]

    def test_whole_word_and_apostrophes(self):
        for name in ("Dorina", "dorina", "T'sarran", "Tsarran", "dorina tsarran",
                     "Dorina T’sarran", "dorina-tsarran"):
            self.assertEqual(self.ids(name), ["x.dorina-tsarran.1"], name)
        for name in ("Grazzt", "graz'zt", "GRAZ’ZT"):
            self.assertEqual(self.ids(name), ["x.grazzt.1"], name)
        for name in ("Dori", "sarran", "Graz"):
            self.assertEqual(self.ids(name), [], name)

    def test_strategy_doc_by_alnum_stem(self):
        self.assertEqual(moves.who(self.c, "Dorina")["strategy_doc"],
                         "notes/dorina-tsarran_strategy.md")
        self.assertEqual(moves.who(self.c, "Graz'zt")["strategy_doc"], "notes/grazzt_strategy.md")

    def test_cli_no_match_hint(self):
        rc, out, err = run_cli("who", "Nobody", "--campaign-dir", str(self.root))
        self.assertEqual((rc, out), (0, "no moves for Nobody\n"))
        self.assertEqual(err, "hint: resolve the name with registry_resolve_name; "
                              "who matches the actor cell or a whole word of it\n")


class DraftReadTests(CheckBase):
    def test_missing_draft_is_an_error_line(self):
        missing = str(self.root / "nope" / "y-moves.md")
        rc, out, err = run_cli("check", "--campaign-dir", str(self.root), "--draft", missing)
        self.assertEqual(rc, 1)
        self.assertIn(f"  {missing}: cannot read (", out)
        self.assertNotIn("Traceback", err)

    def test_directory_draft_is_an_error_line(self):
        d = self.root / "z-moves.md"
        d.mkdir()
        errs = moves.check(moves.load_campaign(str(self.root), [str(d)]), ())
        self.assertTrue(any(e.startswith(f"{d}: cannot read (") for e in errs), errs)

    def test_unreadable_arc_file(self):
        (self.root / "docs" / "arcs" / "dir.md").mkdir()
        errs = self.run_check()
        self.assertTrue(any("dir.md: cannot read (" in e for e in errs), errs)

    def test_coverage_missing_draft(self):
        pb = self.root / "notes" / "module_playbooks"
        pb.mkdir(parents=True)
        (pb / "pb.md").write_text("## Running order\n\n### 1. S [§1.1]\n", encoding="utf-8")
        missing = str(self.root / "nope-moves.md")
        rc, out, err = run_cli("coverage", "pb", "--campaign-dir", str(self.root), "--draft", missing)
        self.assertIn(f"{missing}: cannot read (", err)
        self.assertIn("1 of 1 steps uncovered", out)


if __name__ == "__main__":
    unittest.main()
