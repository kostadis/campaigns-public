---
name: gm-table-copy
description: Render Markdown into one standalone, offline HTML page where cited module text and linked material fold open in place — Open all / Close all, a contents strip, fold state remembered across reloads, print keeps only the open folds. Two modes. `chapter` builds the table copy of a module chapter's playbooks (gm-module-playbook step 7b), with a closed "From the book" fold under every line that cites the module. `view` renders a gm-prep-view reading version. The page is a replica: rebuild it, never edit it. Use when the GM says "table copy of chapter N", "one page I can run the chapter from", "rebuild the table copy", or from gm-module-playbook step 7b. Invoke as /gm-table-copy chapter --title T <playbook.md …> -o OUT.
---

# gm-table-copy

The shared renderer behind the GM's folding pages: Markdown in, one HTML file out, that
opens from disk in any browser with no server and no network (web fonts are optional).
Things fold open **in place** and close again; nothing navigates away.

## Requirement

The scripts parse Markdown with **markdown-it-py**, installed into `~/.venv`. On a host
that lacks it:

```bash
~/.venv/bin/python -m pip install markdown-it-py
```

Without it, `table_copy.py` stops with that one-line hint.

## The page

- A contents strip (one entry per section, its `##` headings under it).
- **Open all** / **Close all**.
- Fold state is remembered in the browser's `localStorage`, keyed by the page title. Every
  fold has a stable id (`<section id>-<n>`, in document order), so a rebuild that does not
  move folds keeps the GM's open folds open.
- Printing prints only the folds left open.

## Mode `chapter` — a chapter's module playbooks

```bash
T=<workspace>/gm-assistant/skills/gm-table-copy/table_copy.py
~/.venv/bin/python $T chapter --title "Chapter 7: Rifts in Reality" \
    $PB/<pb1>.md $PB/<pb2>.md … -o $PB/<SOURCE>-ch<N>-<slug>.table.html
```

- Playbooks in the order given (table order). `--module` names the module in the page title;
  the default is the playbooks' folder name.
- Units come from every `*.source.json` and `*.context.json` beside the playbooks; a folder
  with neither is an error.
- Under every block that cites the module (`[§31a.3]`, `§324.9–11`, `[MODULE PaBTSO §…]`),
  one closed **From the book** fold holds the cited units, word for word. A unit the block
  already prints in a read-aloud quote box (after it, or nested in the list item) is not
  repeated.
- A cited unit that is not found is listed as a warning on stderr; the summary line counts
  folds, unresolved units and name-only cites (`§Aftermath`), which stay plain tags.

## Mode `view` — a reading version

Renders a `gm-prep-view` reading version (`view/index.md` and its files) into
`index.table.html`: tonight's scene and reference files, the files in tonight's session
folder, location sections and cited module units fold in place; stat blocks, maps, handouts and everything else stay plain links.

```bash
~/.venv/bin/python gm-assistant/skills/gm-table-copy/table_copy.py view \
    <campaign>/notes/reading_copies/<stem>/view --campaign-dir <campaign> [-o OUT]
```

- Each link resolves relative to the file that holds it. A `.md` file in `view/`, or in
  tonight's session folder (`<campaign>/notes/session_prep/<stem>/`, where `<stem>` is the
  view folder's parent's name), folds whole, recursively, except the scenes' cards and branches
  listed in `<view>/plan.json` (and any passed as `build_view(..., no_fold=…)`), which stay
  plain links, so this command and `prep_view.py build` give the same page; a `notes/locations/<file>.md#<anchor>` link folds that section (GitHub-style
  anchor, through the next heading of the same or higher level), or the whole file without an
  anchor. Only `.md` files fold; anything else stays a link. Every file link on the page is
  rewritten relative to the output folder, so links inside folded files still open.
- A missing file or anchor shows in place as a **missing: …** fold and is listed in the
  report; a file already open above shows **already open above** with a jump link. The exit
  code is 0 either way: read the report. A plain file link (stat block, map, …) whose target
  does not exist stays a link and is listed as **broken link: <href> (in <file>)**.
- A heading starting `Already played` folds shut with its content.
- Module units come from the campaign's `config/refs.yaml` `playbooks:`. With more than one
  module loaded, units are named `<MODULE> §<id>`. A bare id held by more than one module stays
  a tag and is reported as unresolved. A reversed range (`§041.13–12`) or a range across
  sections (`§041.30–042.2`) is never guessed: the whole cite is reported as unresolved.
- Default output: `<view>/index.table.html`. The report prints folds, missing, unresolved,
  name-only cites, page size and broken links.

## Replica: rebuild, never edit

Every page this skill writes is a replica of its Markdown. After a playbook or the reading
version changes, rebuild the page; never hand-edit it.

## Files

- `render.py` — Markdown → HTML with fold hooks (`render_blocks`, `Fold`).
- `units.py` — module citation resolver (`ModuleUnits`).
- `page.py` — the page shell (`page`, `Section`, `module_fold`, `BookFolds`) and its CSS.
- `view.py` — view mode (`build_view`, `section_of`, `Report`).
- `table_copy.py` — the CLI.

Tests: `~/.venv/bin/python -m pytest -q gm-assistant/skills/gm-table-copy/tests`.
