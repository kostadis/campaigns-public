"""moves.py drafts: the drafts in every notes/session_prep/*_post_session.md."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from test_moves_query import QueryBase, moves  # noqa: E402

NOTES = """# Post-session notes

## What happened (leads)
- The siege ended `[GM REPORT 2026-12-08, Ch. 80 unrecorded]`

## Ideas and rulings (drafts)

### The stakes
**Would go to:** `docs/arcs/sandboxes/place.md`, a new section *The stakes*

- **D1** · state: `open` · The reward is the favour `[GM DRAFT 2026-12-08]`
- **D2** · state: `pulled 2026-12-10 → docs/arcs/sandboxes/place.md` · ~~The ring is not the prize~~

### Someone
- **D3** · state: `open` · **Would go to:** notes/x.md. Text: he must live
- **D4** · state: `dropped 2026-12-10` · ~~a dropped idea~~

<details><summary>a stat block</summary>

- **D9** · state: `open` · inside details

</details>
"""


class DraftsTests(QueryBase):
    def setUp(self):
        super().setUp()
        self.sp = self.root / "notes" / "session_prep"
        self.sp.mkdir(parents=True, exist_ok=True)
        self.notes = self.sp / "20261208_post_session.md"
        self.notes.write_text(NOTES, encoding="utf-8")

    def test_lists_open_only(self):
        rows, errors = moves.drafts(str(self.root))
        self.assertEqual(errors, [])
        self.assertEqual([r["id"] for r in rows], ["D1", "D3"])
        self.assertIn("docs/arcs/sandboxes/place.md", rows[0]["target"])
        self.assertEqual(rows[1]["target"], "notes/x.md")
        self.assertEqual(rows[0]["file"], "notes/session_prep/20261208_post_session.md")
        self.assertEqual(rows[0]["state"], "open")

    def test_all_includes_closed(self):
        rows, errors = moves.drafts(str(self.root), include_closed=True)
        self.assertEqual(errors, [])
        self.assertEqual([r["id"] for r in rows], ["D1", "D2", "D3", "D4"])
        self.assertEqual(rows[1]["state"], "pulled")
        self.assertEqual(rows[1]["state_text"], "pulled 2026-12-10 → docs/arcs/sandboxes/place.md")
        self.assertEqual(rows[3]["state"], "dropped")

    def test_details_block_ignored(self):
        rows, _ = moves.drafts(str(self.root), include_closed=True)
        self.assertNotIn("D9", [r["id"] for r in rows])

    def test_bad_state_is_error(self):
        self.notes.write_text(NOTES + "- **D5** · state: `opne` · typo\n", encoding="utf-8")
        rows, errors = moves.drafts(str(self.root), include_closed=True)
        self.assertNotIn("D5", [r["id"] for r in rows])
        self.assertEqual(len(errors), 1)
        line = NOTES.count("\n") + 1
        self.assertIn(f"20261208_post_session.md:{line}:", errors[0])

    def test_duplicate_id_is_error(self):
        self.notes.write_text(NOTES + "- **D1** · state: `open` · again\n", encoding="utf-8")
        _, errors = moves.drafts(str(self.root))
        self.assertEqual(len(errors), 1)
        self.assertIn("D1", errors[0])

    def test_no_files(self):
        self.notes.unlink()
        self.assertEqual(moves.drafts(str(self.root)), ([], []))
        rc, out, _ = self.run_cli("drafts")
        self.assertEqual(rc, 0)
        self.assertIn("0 open drafts", out)

    def test_cli_text_and_json(self):
        rc, out, _ = self.run_cli("drafts")
        self.assertEqual(rc, 0)
        self.assertIn("2 open drafts", out)
        self.assertIn("— D3 → notes/x.md: he must live", out)
        rc, out, _ = self.run_cli("drafts", "--json")
        self.assertEqual(len(json.loads(out)), 2)

    def test_cli_errors_exit_1(self):
        self.notes.write_text(NOTES + "- **D5** · state: `opne` · typo\n", encoding="utf-8")
        rc, _, err = self.run_cli("drafts")
        self.assertEqual(rc, 1)
        self.assertIn("opne", err)


class DraftsShapeTests(DraftsTests):  # reuses the setUp
    def write(self, body):
        self.notes.write_text("## Ideas and rulings (drafts)\n" + body, encoding="utf-8")
        return moves.drafts(str(self.root))

    def test_details_in_prose_does_not_hide_drafts(self):
        rows, errors = self.write("- **D1** · state: `open` · see the <details> block below\n"
                                  "- **D2** · state: `open` · still here\n")
        self.assertEqual([r["id"] for r in rows], ["D1", "D2"])
        self.assertEqual(errors, [])

    def test_unclosed_details_is_error(self):
        _, errors = self.write("<details><summary>x</summary>\n- **D1** · state: `open` · hidden\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("<details>", errors[0])

    def test_malformed_draft_line_is_error(self):
        rows, errors = self.write("- **D1** - state: `open` · dash\n"
                                  "- **D2** · state: open · no backticks\n"
                                  "* **D3** state `open` x\n")
        self.assertEqual(rows, [])
        self.assertEqual(len(errors), 3)

    def test_indented_would_go_to_does_not_move_section_target(self):
        rows, errors = self.write("### S\n**Would go to:** a.md\n\n"
                                  "- **D1** · state: `open` · one\n"
                                  "  continued: **Would go to:** b.md is wrong\n"
                                  "- **D2** · state: `open` · two\n"
                                  "#### Sub\n- **D3** · state: `open` · three\n")
        self.assertEqual(errors, [])
        self.assertEqual([r["target"] for r in rows], ["a.md", "a.md", ""])

    def test_section_target_after_drafts_is_error(self):
        _, errors = self.write("### S\n- **D1** · state: `open` · one\n**Would go to:** b.md\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("Would go to", errors[0])

    def test_draft_outside_drafts_section_is_error(self):
        self.notes.write_text("## What happened (leads)\n- **D1** · state: `open` · misplaced\n",
                              encoding="utf-8")
        rows, errors = moves.drafts(str(self.root))
        self.assertEqual(rows, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("Ideas and rulings", errors[0])

    def test_details_block_marks_its_draft(self):
        rows, errors = self.write("- **D1** · state: `open` · **Would go to:** a.md. Text: stub\n\n"
                                  "<details><summary>s</summary>\nbody\n</details>\n"
                                  "- **D2** · state: `open` · **Would go to:** a.md. Text: plain\n")
        self.assertEqual(errors, [])
        self.assertEqual([r["details"] for r in rows], [True, False])
        rc, out, _ = self.run_cli("drafts")
        self.assertIn("(+ details block)", out)

    def test_target_without_file_warns(self):
        rows, errors = self.write("- **D1** · state: `open` · **Would go to:** the same place, after D9. Text: x\n"
                                  "- **D2** · state: `open` · **Would go to:** `notes/x.md`, *Sec*. Text: y\n")
        self.assertEqual(errors, [])
        self.assertIn("file", rows[0]["warning"])
        self.assertEqual(rows[1]["warning"], "")
        rc, _, err = self.run_cli("drafts")
        self.assertEqual(rc, 0)
        self.assertIn("warning", err)
