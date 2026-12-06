"""moves.py due: triggers, classification, horizon, calendar; plus Task 3 review fixes."""
import contextlib
import dataclasses
import io
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row, write_calendar  # noqa: E402
from test_moves_check import CheckBase, moves  # noqa: E402

COMMIT = "committed [GM 2026-11-01]"


class DueBase(CheckBase):
    def report(self, rows, day, party_at=None, through=None, after=(), choices=None):
        kw = {} if choices is None else {"choices": choices}
        self.moves_file(rows=rows, **kw)
        return moves.due(moves.load_campaign(str(self.root)), day, party_at, through, list(after))

    @staticmethod
    def ids(items):
        return [i.move.id for i in items]


class DueTests(DueBase):
    def test_day_trigger_holds_on_or_after(self):
        rows = [move_row(id="x.a.1", trigger="day:11")]
        self.assertEqual(self.ids(self.report(rows, 10).ask), [])
        self.assertEqual(self.ids(self.report(rows, 11).ask), ["x.a.1"])

    def test_after_needs_fired_and_token(self):
        b = move_row(id="x.b.1", trigger="after:x.a.1=rescue-won")
        a = lambda st: move_row(id="x.a.1", outcomes="rescue-won · rally", state=st)  # noqa: E731
        self.assertEqual(self.ids(self.report([a("fired Ch. 61 [rally]"), b], 1).ask), [])
        self.assertEqual(self.ids(self.report([a("fired Ch. 61 [rescue-won]"), b], 1).ask), ["x.b.1"])

    def test_after_any_token_and_offscreen(self):
        a = move_row(id="x.a.1", state="fired offscreen Ch. 61")
        b = move_row(id="x.b.1", trigger="after:x.a.1")
        self.assertEqual(self.ids(self.report([a, b], 1).ask), ["x.b.1"])

    def test_party_choice_made(self):
        rows = [move_row(trigger="party:rescue")]
        self.assertEqual(self.report(rows, 1, choices=[("rescue", "R", "open", "s")]).ask, [])
        self.assertEqual(len(self.report(rows, 1, choices=[("rescue", "R", "made Ch. 61", "s")]).ask), 1)

    def test_conjunction_all_must_hold(self):
        rows = [move_row(trigger="day:1 & party:rescue")]
        self.assertEqual(self.report(rows, 5, choices=[("rescue", "R", "open", "s")]).ask, [])
        self.assertEqual(len(self.report(rows, 5, choices=[("rescue", "R", "made Ch. 61", "s")]).ask), 1)

    def test_committed_separated(self):
        r = self.report([move_row(commit=COMMIT)], 5)
        self.assertEqual(len(r.committed), 1)
        self.assertEqual(r.ask, [])

    def test_when_goes_to_conditions(self):
        r = self.report([move_row(id="x.a.1", trigger="day:1 & when:x"),
                         move_row(id="x.b.1", trigger="when:x & day:9")], 5)
        self.assertEqual(self.ids(r.conditions), ["x.a.1"])
        self.assertEqual((r.ask, r.committed, r.horizon), ([], [], []))

    def test_fired_changed_dead_never_due(self):
        for st in ("fired Ch. 1", "fired offscreen Ch. 1", "changed [GM 2026-11-01]", "dead"):
            r = self.report([move_row(state=st)], 5, through=9)
            self.assertEqual((r.ask, r.committed, r.horizon, r.conditions), ([], [], [], []), st)

    def test_horizon_by_day(self):
        r = self.report([move_row(trigger="day:12")], 10, through=12)
        self.assertEqual(len(r.horizon), 1)
        self.assertEqual(r.ask, [])

    def test_horizon_by_staged_after(self):
        rows = [move_row(id="x.b.1"), move_row(id="x.c.1", trigger="after:x.b.1=any-token")]
        r = self.report(rows, 5, after=["x.b.1"])
        self.assertEqual(self.ids(r.horizon), ["x.c.1"])
        self.assertEqual(self.ids(r.ask), ["x.b.1"])

    def test_horizon_needs_through_or_after(self):
        self.assertEqual(self.report([move_row(trigger="day:12")], 10).horizon, [])

    def test_horizon_when_routes_to_conditions(self):
        r = self.report([move_row(trigger="day:12 & when:x")], 10, through=12)
        self.assertEqual((len(r.conditions), r.horizon), (1, []))

    def test_party_here(self):
        rows = [move_row(id="x.a.1", where="keep"), move_row(id="x.b.1", where="castle")]
        places = [("keep", "K", "s"), ("castle", "C", "s")]
        self.moves_file(rows=rows, places=places)
        c = moves.load_campaign(str(self.root))
        r = moves.due(c, 5, "keep")
        self.assertEqual({i.move.id: i.party_here for i in r.ask}, {"x.a.1": True, "x.b.1": False})
        self.assertTrue(all(i.party_here is None for i in moves.due(c, 5, None).ask))

    def test_party_here_cross_sandbox(self):
        self.assertTrue(moves._party_here("phandalin:keep", "keep"))
        self.assertFalse(moves._party_here("phandalin:keep", "ke"))


class CalendarAndCliTests(DueBase):
    def test_read_today(self):
        path = write_calendar(self.root)
        self.assertEqual(moves.read_today(path), (9, "western-forward-base"))
        path = write_calendar(self.root, party_at=None)
        self.assertEqual(moves.read_today(path), (9, None))
        path = write_calendar(self.root, today="**Today:** Day ?")
        with self.assertRaises(ValueError):
            moves.read_today(path)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = moves.main(["due", "--campaign-dir", str(self.root), *argv])
        return rc, out.getvalue(), err.getvalue()

    def test_cli_due_without_today_exits_2(self):
        rc, out, err = self.run_cli()
        self.assertEqual(rc, 2)
        self.assertIn("cannot read Today from", err)
        self.assertIn("; pass --day", err)
        write_calendar(self.root, today="**Today:** Day ?")
        self.assertEqual(self.run_cli()[0], 2)

    def test_cli_empty_sections_print(self):
        rc, out, _ = self.run_cli("--day", "3")
        self.assertEqual(rc, 0)
        self.assertEqual(out.splitlines(), ["Fired on its own (committed)", "Due now", "Horizon", "Conditions"])

    def test_cli_text_and_calendar(self):
        write_calendar(self.root, party_at="keep")
        self.moves_file(rows=[move_row(id="x.a.1", commit=COMMIT)])
        rc, out, _ = self.run_cli()
        self.assertEqual(rc, 0)
        self.assertEqual(out.splitlines()[:2], ["Fired on its own (committed)",
                                                "  x.a.1 — A: does it (party here)"])

    def test_cli_day_overrides_calendar_and_json(self):
        write_calendar(self.root)
        self.moves_file(rows=[move_row(trigger="day:20")])
        rc, out, _ = self.run_cli("--day", "20", "--json")
        data = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertEqual(len(data["ask"]), 1)
        self.assertEqual(data["ask"][0]["party_here"], False)
        self.assertEqual(set(data), {"committed", "ask", "horizon", "conditions"})
        self.assertEqual(json.loads(self.run_cli("--json")[1])["ask"], [])

    def test_cli_through_after(self):
        self.moves_file(rows=[move_row(trigger="day:12")])
        _, out, _ = self.run_cli("--day", "10", "--through", "12")
        self.assertIn("Horizon\n  x.a.1", out)


class Task3ReviewFixes(CheckBase):
    def test_prose_move_is_not_a_pointer(self):
        (self.root / "docs" / "arcs" / "a.md").write_text("→ move toward the keep\n")
        self.assertEqual(self.run_check(), [])

    def test_playbook_top_level_list(self):
        pb = self.root / "notes" / "module_playbooks"
        pb.mkdir(parents=True)
        (pb / "pb.source.json").write_text("[]")
        self.moves_file(rows=[move_row(default="see pb §1.1")])
        errs = self.run_check()
        self.assertErr("no playbook source pb", errs)

    def test_non_utf8_files_reported(self):
        self.moves_file(name="bad-moves.md")
        (self.sb / "bad-moves.md").write_bytes(b"\xff\xfe\x00bad")
        (self.root / "docs" / "arcs" / "a.md").write_bytes(b"\xff\xff")
        strat = self.root / "notes" / "s"
        strat.mkdir(parents=True)
        (strat / "z_strategy.md").write_bytes(b"\xff\xff")
        errs = self.run_check()
        for name in ("bad-moves.md", "a.md", "z_strategy.md"):
            self.assertTrue(any(e.endswith(f"{name}: cannot read (not UTF-8)") for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
