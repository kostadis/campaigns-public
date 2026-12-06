"""GM rulings 2026-11-27: a later held beats an earlier commit (I-2); a re-asked held move
must be re-stamped tonight (I-1)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row  # noqa: E402
from test_moves_check import moves  # noqa: E402
from test_moves_due import DueBase  # noqa: E402
from test_moves_final import run_cli  # noqa: E402

COMMIT = "committed [GM 2026-11-01]"


class HeldBeatsCommitTests(DueBase):
    def test_held_committed_goes_to_ask(self):
        rows = [move_row(id="x.a.1", trigger="day:3", commit=COMMIT, elsewhere="gone",
                          state="held [GM 2026-11-20]")]
        rep = self.report(rows, 5)
        self.assertEqual(self.ids(rep.ask), ["x.a.1"])
        self.assertEqual(rep.ask[0].held_since, "2026-11-20")
        self.assertEqual(self.ids(rep.committed), [])

    def test_pending_committed_control(self):
        rows = [move_row(id="x.a.1", trigger="day:3", commit=COMMIT, state="pending")]
        rep = self.report(rows, 5)
        self.assertEqual(self.ids(rep.committed), ["x.a.1"])
        self.assertEqual(self.ids(rep.ask), [])

    def test_check_accepts_held_committed(self):
        self.moves_file(rows=[move_row(id="x.a.1", commit=COMMIT, elsewhere="gone",
                                    state="held [GM 2026-11-20]")])
        self.assertEqual(moves.check(moves.load_campaign(str(self.root))), [])


class AskedOnTests(DueBase):
    def run_check(self, state, asked_on, asked=("x.a.1",)):
        self.moves_file(rows=[move_row(id="x.a.1", state=state)])
        return moves.check(moves.load_campaign(str(self.root)), asked, asked_on)

    def test_held_tonight_passes(self):
        self.assertEqual(self.run_check("held [GM 2026-11-27]", "2026-11-27"), [])

    def test_held_earlier_fails(self):
        errs = self.run_check("held [GM 2026-11-20]", "2026-11-27")
        self.assertTrue(any("held stamp 2026-11-20 is not tonight (2026-11-27); re-ask 'x.a.1'" in e
                            for e in errs), errs)

    def test_held_without_asked_on_fails(self):
        errs = self.run_check("held [GM 2026-11-27]", None)
        self.assertTrue(any("held move 'x.a.1' in --asked needs --asked-on DATE" in e for e in errs), errs)

    def test_fired_without_asked_on_passes(self):
        self.assertEqual(self.run_check("fired Ch. 61", None), [])

    def test_pending_still_errors(self):
        errs = self.run_check("pending", "2026-11-27")
        self.assertTrue(any("asked but still pending" in e for e in errs), errs)

    def test_cli_asked_on(self):
        self.moves_file(rows=[move_row(id="x.a.1", state="held [GM 2026-11-27]")])
        base = ["check", "--campaign-dir", str(self.root), "--asked", "x.a.1"]
        self.assertEqual(run_cli(*base, "--asked-on", "2026-11-27")[0], 0)
        self.assertEqual(run_cli(*base, "--asked-on", "2026-11-28")[0], 1)

    def test_cli_bad_date_exits_2(self):
        with self.assertRaises(SystemExit) as cm:
            run_cli("check", "--campaign-dir", str(self.root), "--asked-on", "27-11-2026")
        self.assertEqual(cm.exception.code, 2)


class HorizonAskedTests(DueBase):
    """GM ruling 2026-11-28: a horizon move ruled tonight stays pending and still passes --asked."""
    def run_row(self, asked_on, **over):
        self.moves_file(rows=[move_row(id="x.a.1", state="pending", **over)])
        return moves.check(moves.load_campaign(str(self.root)), ("x.a.1",), asked_on)

    def test_elsewhere_stamped_tonight_passes(self):
        self.assertEqual(self.run_row("2026-11-27", elsewhere="raids the camp [GM 2026-11-27]"), [])

    def test_commit_stamped_tonight_passes(self):
        self.assertEqual(self.run_row("2026-11-27", commit="committed [GM 2026-11-27]",
                                      elsewhere="raids the camp"), [])

    def test_elsewhere_stamped_earlier_fails(self):
        errs = self.run_row("2026-11-27", elsewhere="raids the camp [GM 2026-11-20]")
        self.assertTrue(any("asked but still pending" in e for e in errs), errs)

    def test_commit_stamped_earlier_fails(self):
        errs = self.run_row("2026-11-27", commit="committed [GM 2026-11-20]", elsewhere="raids the camp")
        self.assertTrue(any("asked but still pending" in e for e in errs), errs)

    def test_elsewhere_dash_fails(self):
        errs = self.run_row("2026-11-27", elsewhere="—")
        self.assertTrue(any("asked but still pending" in e for e in errs), errs)

    def test_stamped_without_asked_on_mentions_flag(self):
        errs = self.run_row(None, elsewhere="raids the camp [GM 2026-11-27]")
        self.assertTrue(any("asked but still pending" in e and "--asked-on" in e for e in errs), errs)

    def test_message_text_with_asked_on(self):
        errs = self.run_row("2026-11-27", elsewhere="—")
        self.assertTrue(any("; fire it, hold it, or (horizon) stamp its elsewhere [GM 2026-11-27] "
                            "or set commit to committed [GM 2026-11-27]" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
