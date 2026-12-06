"""Parser behavior for moves files; fixtures are built in a temp dir."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from moves_fixtures import move_row, write_moves  # noqa: E402

SPEC = importlib.util.spec_from_file_location("moves", HERE.parent / "moves.py")
moves = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(moves)


class ParseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name

    def parse(self, rows, name="maerimydra-moves.md", **kw):
        return moves.parse_moves_file(write_moves(self.dir, name, rows=rows, **kw))

    def test_parses_rows_and_lists(self):
        row = move_row(id="maerimydra.mother.1", reacts_to="a.b.1, a.b.2",
                       outcomes="rally · rescue-won", knows="—")
        mf = self.parse([row])
        self.assertEqual(mf.errors, [])
        self.assertEqual(mf.sandbox, "maerimydra")
        m = mf.moves[0]
        self.assertEqual(m.reacts_to, ["a.b.1", "a.b.2"])
        self.assertEqual(m.outcomes, ["rally", "rescue-won"])
        self.assertEqual(m.knows, [])
        self.assertEqual(m.id, "maerimydra.mother.1")
        # heading, blank, Places(2)+hdr+sep, blank, Party choices..., Moves: row is last line
        text = Path(m.path).read_text().splitlines()
        self.assertEqual(text[m.line - 1], row)

    def test_wrong_cell_count_is_an_error(self):
        row = move_row(move="a | b")
        mf = self.parse([row])
        self.assertEqual(mf.moves, [])
        path = Path(self.dir, "maerimydra-moves.md")
        self.assertEqual(mf.errors, [f"{path}:{self._line_of(row)}: expected 15 cells, got 16"])

    def _line_of(self, row):
        lines = Path(self.dir, "maerimydra-moves.md").read_text().splitlines()
        return lines.index(row) + 1

    def test_none_cells_variants(self):
        for cell in ("-", "--", "", "—"):
            with self.subTest(cell=cell):
                mf = self.parse([move_row(reacts_to=cell, outcomes=cell, knows=cell)])
                self.assertEqual(mf.errors, [])
                m = mf.moves[0]
                self.assertEqual((m.reacts_to, m.outcomes, m.knows), ([], [], []))

    def test_missing_moves_section(self):
        mf = self.parse(None, places=[("keep", "The Keep", "ground")])
        self.assertEqual(mf.moves, [])
        self.assertEqual(mf.errors, [])

    def test_places_and_choices(self):
        mf = self.parse([move_row()],
                        places=[("keep", "The Keep", "ground"), ("road", "Leilon Road", "outer")],
                        choices=[("rescue-solom", "Rescue Solom", "open", "—"),
                                 ("rest", "Take a rest", "made Ch. 3", "Ch. 3 scene 2")])
        self.assertEqual(mf.places, {"keep": "The Keep", "road": "Leilon Road"})
        self.assertEqual(mf.party_choices, {"rescue-solom": "open", "rest": "made Ch. 3"})

    def test_escaped_pipe_stays_in_cell(self):
        mf = self.parse([move_row(move=r"a \| b")])
        self.assertEqual(mf.errors, [])
        self.assertEqual(mf.moves[0].move, "a | b")


if __name__ == "__main__":
    unittest.main()
