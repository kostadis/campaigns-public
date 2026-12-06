"""Trigger and state grammar for moves.py."""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("moves", HERE.parent / "moves.py")
moves = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(moves)
Term, State = moves.Term, moves.State


class TriggerTests(unittest.TestCase):
    def test_day_term(self):
        self.assertEqual(moves.parse_trigger("day:11"), [Term("day", "11", None)])

    def test_after_with_token_and_conjunction(self):
        t = moves.parse_trigger("after:m.elanil.1=breach-won & party:rescue-solom")
        self.assertEqual(t, [Term("after", "m.elanil.1", "breach-won"),
                             Term("party", "rescue-solom", None)])

    def test_after_without_token(self):
        self.assertEqual(moves.parse_trigger("after:m.a.1"), [Term("after", "m.a.1", None)])

    def test_when_keeps_free_text(self):
        self.assertEqual(moves.parse_trigger("when:Velasta reaches the Temple"),
                         [Term("when", "Velasta reaches the Temple", None)])

    def test_terms_stripped(self):
        self.assertEqual(moves.parse_trigger("  day:3  &  party:x "),
                         [Term("day", "3", None), Term("party", "x", None)])

    def test_bad_terms(self):
        for bad in ("soon", "day:eleven", "day:", "foo:bar"):
            with self.assertRaises(ValueError, msg=bad):
                moves.parse_trigger(bad)


class StateTests(unittest.TestCase):
    def test_fired_chapter(self):
        self.assertEqual(moves.parse_state("fired Ch. 61 [rally] — they held"),
                         State("fired", 61, None, "rally", False))

    def test_fired_offscreen_hyphen_committed(self):
        s = moves.parse_state(
            "fired offscreen Day 11 [rescue-lost] - Solom gone [committed GM 2026-11-26]")
        self.assertEqual(s, State("fired-offscreen", None, 11, "rescue-lost", True))

    def test_held_changed_dead_pending(self):
        self.assertEqual(moves.parse_state("held [GM 2026-11-26] — not yet"),
                         State("held", None, None, None, False))
        self.assertEqual(moves.parse_state("changed [GM 2026-11-26] — new aim"),
                         State("changed", None, None, None, False))
        self.assertEqual(moves.parse_state("dead (Nerevenans destroyed)"),
                         State("dead", None, None, None, False))
        self.assertEqual(moves.parse_state("pending"),
                         State("pending", None, None, None, False))

    def test_bad_state(self):
        for bad in ("maybe", "", "firedx Ch. 1"):
            with self.assertRaises(ValueError, msg=bad):
                moves.parse_state(bad)


class CommitTests(unittest.TestCase):
    def test_commit(self):
        self.assertFalse(moves.parse_commit("ask"))
        self.assertTrue(moves.parse_commit("committed [GM 2026-11-26]"))

    def test_bad_commit(self):
        for bad in ("yes", "", "committed", "committed [GM 26-11-26]"):
            with self.assertRaises(ValueError, msg=bad):
                moves.parse_commit(bad)


if __name__ == "__main__":
    unittest.main()
