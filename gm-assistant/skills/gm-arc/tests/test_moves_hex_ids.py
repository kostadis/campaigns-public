"""moves.py: playbook unit ids from official 5etools data are hex (§34e.16, §0a9.3).

Official 5etools adventures number sections with a three-character hex counter
(000, 001, ... 009, 00a, ...). The Hillsfar homebrew conversion numbers them in
decimal, which is all the first regexes accepted, so on OotA `check` silently
skipped every citation (a bogus §34e.999 passed) and `coverage` saw no step ids.
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row  # noqa: E402
from test_moves_check import CheckBase, moves  # noqa: E402

STEM = "OotA-34e-mantol-derith"


class HexUnitIdTests(CheckBase):
    def playbook(self, units=("34e.16", "34e.29", "0a9.3")):
        pb = self.root / "notes" / "module_playbooks"
        pb.mkdir(parents=True, exist_ok=True)
        (pb / f"{STEM}.source.json").write_text(json.dumps({"units": [{"id": u} for u in units]}))
        return pb

    def test_cited_units_reads_hex_ids(self):
        self.assertEqual(moves.cited_units(f"{STEM} §34e.16, §34e.29; other §0a9.3"),
                         [(STEM, "34e.16"), (STEM, "34e.29"), ("other", "0a9.3")])

    def test_decimal_ids_still_read(self):
        self.assertEqual(moves.cited_units("pb §208.31"), [("pb", "208.31")])

    def test_check_passes_real_hex_units(self):
        self.playbook()
        self.moves_file(rows=[move_row(default=f"{STEM} §34e.16, §34e.29")])
        self.assertEqual(self.run_check(), [])

    def test_check_flags_bogus_hex_unit(self):
        self.playbook()
        self.moves_file(rows=[move_row(default=f"{STEM} §34e.16, §34e.999")])
        errs = self.run_check()
        self.assertErr(f"§34e.999 not in {STEM}.source.json", errs)
        self.assertEqual(len(errs), 1, errs)

    def test_check_flags_mistyped_id_instead_of_skipping_it(self):
        # A non-hex letter or a capital is a typo; it must be reported, not ignored.
        self.playbook()
        self.moves_file(rows=[move_row(default=f"{STEM} §34g.16, §34E.16")])
        errs = self.run_check()
        self.assertErr(f"§34g.16 not in {STEM}.source.json", errs)
        self.assertErr(f"§34E.16 not in {STEM}.source.json", errs)

    def test_coverage_sees_hex_step_ids(self):
        pb = self.playbook()
        (pb / f"{STEM}.md").write_text(
            "## Running order\n\n### 1. The rift [§34e.16]\n\n### 2. The doors [§34e.29]\n",
            encoding="utf-8")
        steps = moves.coverage(moves.load_campaign(str(self.root)), STEM)
        self.assertEqual(len(steps), 2)
        self.moves_file(rows=[move_row(default=f"{STEM} §34e.16, §34e.29")])
        self.assertEqual(moves.coverage(moves.load_campaign(str(self.root)), STEM), [])


if __name__ == "__main__":
    unittest.main()
