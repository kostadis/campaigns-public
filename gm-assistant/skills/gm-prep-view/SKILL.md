---
name: gm-prep-view
description: Build a reading copy of tonight's prep, made to be run from. Reads the session's master prep, splits it into the first screen, one file per scene and the reference sections, folds earlier sessions' scene cards (already-played beats shut), and merges tonight's changes into the scene cards they change, once the GM approves each merged scene. Renders one standalone, offline page, index.table.html, where scene files, location sections and cited module text fold open in place. Separate from /gm-session-prep, which writes the master; this never writes or edits the master. Use when the GM says "reading copy of tonight's prep", "prep view", "make the prep easier to run", or invokes /gm-prep-view <master.md>.
---

# gm-prep-view

`/gm-session-prep` writes the master prep: complete, but long, and its scenes lean on
earlier sessions' cards plus "tonight's changes". This skill turns the master into a
**reading version** the GM runs the table from: the first screen, then one file per scene
with the changes already worked into the beats, then the reference. Everything is built from
the master, so a change to the master is a rebuild, not an edit.

`/gm-session-prep` and `prep-reading-copy` are untouched by this skill; it only reads the
master they leave behind.

Design: `gm-assistant/working/table-copy/DESIGN.md`.

## Requirement

The scripts parse Markdown with **markdown-it-py**, installed into `~/.venv`:

```bash
~/.venv/bin/python -m pip install markdown-it-py
```

Without it, `prep_view.py` stops with that one-line hint.

## What decision this removes from the GM

None, except the merge drafts, which the GM approves. The script classifies and splits
mechanically and lists what it could not classify for the GM to confirm. The one LLM step is
drafting a merged scene (tonight's changes worked into the cards' beats), and the GM reviews
every draft before it replaces anything. Nothing the model writes reaches the reading
version unreviewed.

## Hard rules

- **Never edit the reading version.** Every file under `view/` starts with
  `<!-- gm-prep-view: generated from <master path>; do not edit -->`. It is a replica: fix
  content in the master (or the card it came from), then rebuild.
- **Nothing replaces a scene until the GM approves it.** A merged scene is built only from
  an approved draft, recorded with the fingerprint of its inputs and the hash of the approved
  text. `build` refuses (exit 2) while a merged scene lacks an approval matching today's
  inputs, or its approved file was edited after approval.
- **`/gm-session-prep` and `prep-reading-copy` are not modified**, and the master is never
  written.
- **The classification is the GM's.** Show the plan table and confirm cards and branches
  before drafting anything.
- **UNDECIDED is not a verdict.** A scene the GM did not mark gets re-asked, never approved
  on the model's recommendation. A Discuss note is an instruction to talk, not an approval.

## Workflow

`P` is the script; `M` the master; `C` the campaign folder:

```bash
P=<workspace>/gm-assistant/skills/gm-prep-view/prep_view.py
M=<campaign>/notes/session_prep/<master>.md      # the session's master prep
C=<campaign>
```

### 1. Plan

```bash
~/.venv/bin/python $P plan $M --campaign-dir $C
```

Writes `view/plan.json` and prints a table: the first screen, one row per scene with its
kind (`inline` — no cards; `copy` — cards whose beats are WHY/WHEN/Where/Ends lists, taken
as they are; `merge` — cards plus tonight's changes), its cards and its branches, then the
reference sections. The script fails if any master line would be lost.

What the plan reads from the master:

- **Scenes:** `## Scene <N> — …` and `## Beat <N> — …` (N digit-led: `Scene 4L`, `Beat 2`),
  and `## Then: …` (label `then`, slug `scene-then-<words>`). `## Scene order and pacing` and
  every other `##` section are reference.
- **First screen**, in this order: the opening's **Don't pull forward**, **Open alongside**
  and **Lines** entries, as they appear in the master (a `> **Label**` blockquote line, or a
  plain paragraph starting `**Label:**`); then **The Win Condition**, **The Default
  Trajectory** and **The Clever Play**. A section matches when its heading is the name,
  optionally followed by one parenthetical (`## The Win Condition (state plainly to
  yourself)`). The table prints `MISSING:` for a section it did not find, by the same rule.

**Show the GM the table and confirm before going on.**

- A prep link in a scene that is neither a card nor a branch prints as **`confirm`**. Ask the
  GM what each one is; a link is never classified by guess. Record each answer, then re-run
  `plan` and show the table again:

  ```bash
  ~/.venv/bin/python $P classify $M <target> card|branch|plain --campaign-dir $C
  ```

  `<target>` is the campaign-relative path as `plan.json` lists it under `unclassified`
  (e.g. `notes/session_prep/deferred_phandalin_homecoming/scene-08p-the-road-to-leilon.md`).
  `card` appends it to the scene's cards (after the first paragraph's, in master order),
  `branch` brings it in as a branch file, `plain` leaves it a plain link. The ruling goes in
  `view/merges/classify.json` and is part of the scene's fingerprint, so changing it sends a
  merged scene back to drafting.
- A branch file that does not exist prints as **`missing:`**. Report it; it is not an error,
  and it shows as a missing fold on the page.
- Confirm each scene's cards, branches and kind.

### 2. Draft inputs

```bash
~/.venv/bin/python $P draft-inputs $M --campaign-dir $C
```

Writes `view/merges/<slug>.inputs.md` for each merged scene without a current approval: the
drafting rules, tonight's change text and each card's text, links already rewritten for the
scene's place in `view/`. It says how many merged scenes remain to draft. When a scene's
inputs changed, the draft beside them is removed (`removed …: superseded`): it was drafted
from older inputs. Unchanged inputs leave their draft alone.

### 3. Draft each merge

For each `<slug>.inputs.md`, write `view/merges/<slug>.draft.md`, following the rules in the
inputs file. In short:

- Keep the master section's labelled lines (Where, Lines, Run, WHY, WHEN, What it's for,
  Resume state, Ends) verbatim at the top of the draft, under the heading.
- Work each of tonight's changes into the beat it names.
- Keep every ruling tag (`[RULED …]`, `[GM …]`, `[TABLE …]`, `[OVERLAY]`, `[OPEN]`,
  `[MODULE …]`, `[§…]`) exactly as written, where it is.
- Change no other wording. Never drop a beat, a tag or a link.
- From beat N on: the played beats under `### Already played (<session>)`, then
  `### From beat N` before beat N.
- A change that cannot be placed goes in a `**Changes not placed:**` list at the top, under
  the "Rewritten from" line. Never force it into a beat.
- First line `# <scene title>`; second line `Rewritten from <cards> for <master>; changes: …`.
- Copy links as they are; they are already relative to the scene's place in `view/`.

### 4. GM reviews each draft

For each merged scene show the GM, side by side: the **original card(s)**, the **changes**
(tonight's change text) and the **draft**. Include any `Changes not placed`.

More than about a dozen scenes: do not ask them one at a time in chat. Publish one review
page with an Approve / Reject / Discuss card per scene (the workspace rule, root CLAUDE.md
"Long review queues get an artifact"), with a sticky tally of undecided scenes, and export
the record. Read it back: UNDECIDED cards are re-asked, never defaulted; a Discuss note is
talked through before acting. Rejected drafts are redrafted.

### 5. Approve

```bash
~/.venv/bin/python $P approve $M <slug> --campaign-dir $C
```

Per scene the GM approved. It moves the draft to `view/merges/<slug>.md` and records the
scene's current fingerprint and the sha256 of the approved text in
`view/merges/approved.json`. Never run it for a scene the GM did not approve.

`approve` refuses, and changes nothing, when:

- **the inputs are stale**: the master section or a card changed since `draft-inputs`
  ("inputs changed since draft-inputs") — re-run `draft-inputs` and redraft;
- **the draft is older than its inputs file** — it was drafted from older inputs; redraft;
- **the shape is wrong**: no `# ` heading on the first line, or no `Rewritten from …` line;
- **the played-beat headings are missing**: the scene runs from beat N, and the draft lacks
  `### Already played (` or `### From beat `;
- **a tag or link was dropped**: the draft holds fewer of some ruling tag (`[RULED …]`,
  `[GM …]`, `[TABLE …]`, `[OVERLAY]`, `[OPEN]`, `[MODULE …]`, `[§…]`) or some link target
  (compared by where it points, so `late.md` and `./late.md` are one) than the change text and
  cards together. The draft's `# ` heading line and its `Rewritten from …` paragraph (wrapped
  lines included) are not counted: the card links there do not stand in for the master's
  own `**Lines:**` line. It lists each `missing tag:` / `missing link:`; put them back
  (played beats included: they stay, folded) and show the GM the corrected draft.

### 6. Build

```bash
~/.venv/bin/python $P build $M --campaign-dir $C
```

Writes `index.md`, the scene files, branch files, `ref-opening.md` and the `ref-<slug>.md`
files, then renders `index.table.html` through `gm-table-copy` (`view` mode). A link into
tonight's session folder (`<campaign>/notes/session_prep/<master-stem>/`, e.g. the run sheet
the first screen's **Lines** points at) folds the whole file, like a file in `view/`, except
the scenes' cards and branches: those stay plain links (a card is the merged scene's
original; a branch folds through its in-view copy).
A link to an earlier session's master stays a plain link, followed by *(earlier prep)*. Open
`index.table.html`. The report line counts folds, missing, unresolved module ids,
name-only cites, broken links and unreached files; read the `missing:`, `broken link:` (a
plain link whose file does not exist) and `unreached:` (a view file the page never shows)
lines and report them to the GM. Exit 2 means a merged scene is not approved (return to
step 2), or its approved text changed since approval (back to the GM: see the rebuild rule).

## Rebuild rule

After the master or any card changes, run `check` first:

```bash
~/.venv/bin/python $P check $M --campaign-dir $C
```

Exit 0 prints `current`. Exit 1 prints why, and the why decides the step:

- **`not built` or `changed since the last build: …`** (the master, a card, a branch, an
  approved merge, a folded location file or a folded file in tonight's session folder is
  newer than `index.md`/`index.table.html`) — just `build`.
- **`link rulings changed since the last build: …`** (`classify` ran after the build;
  `merges/classify.json` is newer) — just `build`, unless a `merge not approved` line also
  shows (a ruling on a merged scene's link): then that first.
- **`merge not approved for the current inputs: <slug>`** (its cards or changes moved, so
  the fingerprint no longer matches) — `draft-inputs`, redraft, GM review, `approve` for
  **those merges only**; the approved ones stand. Then `build`.
- **`approved text changed since approval: <slug> — back to the GM`** (someone edited
  `view/merges/<slug>.md` after approval) — the edit is unreviewed. Show the GM the change
  (`git diff` on that file). Either restore the approved text (`git checkout` the file), or,
  if the GM wants the edit, run `draft-inputs`, copy the edited text to `<slug>.draft.md`,
  review it with the GM and `approve` it.

Never rebuild by editing a generated file.

## Output

Everything is under `<campaign>/notes/reading_copies/<master-stem>/view/`:

- Committed: `merges/<slug>.md` (the approved drafts), `merges/approved.json` (their
  input fingerprints and text hashes) and `merges/classify.json` (the GM's link rulings).
  They are the GM's rulings.
- Gitignored, regenerated by `build`: `plan.json`, `index.md`, the scene, branch and
  reference `.md` files, `merges/*.inputs.md`, `merges/*.draft.md` and `index.table.html`.

## Files

- `prep_view.py` — the CLI: `plan`, `classify`, `draft-inputs`, `approve`, `build`, `check`.
- `../gm-table-copy/` — renders `index.table.html` (`table_copy.py view`).

Tests: `~/.venv/bin/python -m pytest -q gm-assistant/skills/gm-table-copy/tests gm-assistant/skills/gm-prep-view/tests`.
