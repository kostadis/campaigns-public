"""moves.py deferred: open rows of every arc's Deferred decisions table."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from test_moves_query import QueryBase, moves  # noqa: E402

ARC = """# Arc

## Rulings
| Date | Ruling | Reveal state | Source |
|---|---|---|---|
| 2026-01-01 | not a deferred row | unrevealed | chat |

## Deferred decisions
| Decision | Decide by | Raised |
|---|---|---|
| Who holds the copy | First Leilon prep | 2026-10-21 |
| ~~Build the strategy doc~~ done | — | 2026-10-26 |
| Pipe \\| inside | Before SDW | 2026-12-01 |

## Beats played
"""


class DeferredTests(QueryBase):
    def setUp(self):
        super().setUp()
        (self.root / "docs" / "arcs" / "a.md").write_text(ARC, encoding="utf-8")
        (self.sb / "place.md").write_text(
            "# P\n\n## Deferred decisions\n| Decision | Decide by | Raised |\n|---|---|---|\n"
            "| Sandbox one | When they arrive | 2026-11-01 |\n", encoding="utf-8")
        self.moves_file()  # a moves file with the same heading text must be ignored

    def test_lists_open_rows_only(self):
        rows, errors = moves.deferred(str(self.root))
        self.assertEqual(errors, [])
        self.assertEqual([r["decision"] for r in rows],
                         ["Who holds the copy", "Pipe | inside", "Sandbox one"])
        self.assertEqual(rows[0]["decide_by"], "First Leilon prep")
        self.assertEqual(rows[0]["file"], "docs/arcs/a.md")
        self.assertEqual(rows[2]["file"], "docs/arcs/sandboxes/place.md")

    def test_cli_text_and_json(self):
        rc, out, _ = self.run_cli("deferred")
        self.assertEqual(rc, 0)
        self.assertIn("3 open deferred decisions", out)
        self.assertIn("[decide by: Before SDW]", out)
        rc, out, _ = self.run_cli("deferred", "--json")
        self.assertEqual(len(json.loads(out)), 3)

    def test_no_arcs_dir(self):
        rows, errors = moves.deferred(str(self.root / "nowhere"))
        self.assertEqual((rows, errors), ([], []))
