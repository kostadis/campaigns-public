---
name: gm-sandbox-diagrams
description: Draw schematic SVG diagrams for a gm-arc sandbox (docs/arcs/sandboxes/<place>.md). Three modes — `map` (schematic location map with distances and travel), `arcs` (the arcs running in the sandbox as nodes, with the affordances that push two arcs drawn on the line between them, plus factions and offstage tools), `antagonists` (one time lane per antagonist from their strategy docs, with numbered collision badges where plans meet). Hand-drawn SVG following a fixed recipe; every label traces to a cited source file. Invoke as /gm-sandbox-diagrams <map|arcs|antagonists|all> <place>, or when the user says "draw the sandbox map", "diagram the arcs for…", "show the antagonists' plans and collisions". Reference set: Phandalin/docs/arcs/sandboxes/leilon-*.svg.
---

# gm-sandbox-diagrams

Turns a sandbox file into pictures the GM can glance at mid-session. The diagrams are **schematic and not canon**: they render what the source files already say. They never decide anything new.

**Reference set. Open the matching one before drawing:** `Phandalin/docs/arcs/sandboxes/leilon-map.svg`, `leilon-arcs.svg`, `leilon-antagonists.svg`. Copy their `<style>` blocks, palette, and layout grammar. Don't invent a new look.

## Scope

Run this from inside a campaign directory. Inputs come from that campaign only:

- `docs/arcs/sandboxes/<place>.md`: the sandbox (Stage, Travel, Arcs running here, faction roster, affordance menu with its "Pushes arcs" column)
- `docs/arcs/<arc>.md`: arc files the sandbox names
- strategy docs for each antagonist (`notes/**/<name>_strategy.md`, `docs/<Name>.md`), used for `antagonists` mode
- `docs/arcs/calendar.md`: the in-fiction date for time columns

Output goes next to the sandbox: `docs/arcs/sandboxes/<place>-map.svg`, `-arcs.svg`, `-antagonists.svg`. Add or refresh a single link line near the top of `<place>.md`:

```
> Diagrams (schematic, drawn from this file and the strategy docs; not canon): [location map](<place>-map.svg) · [arcs and how they connect](<place>-arcs.svg) · [antagonists' plans and collisions](<place>-antagonists.svg).
```

The SVGs are **replicas of the sandbox and strategy docs**. Content fixes go into those source files first, then you redraw. Never hand-patch a fact in an SVG that its source doesn't say.

## Rules for every mode

1. **Every label has a source.** Each mode lists its sources. Put them in the `<desc>` and in an italic footer line `Sources: path · path · …`. If a fact isn't in a source, it doesn't go on the diagram.
2. **Names resolve through the canon chain** (`registry_resolve_name`, or `config/party.yaml` → glossary → `docs/entity_registry.yaml`). The GM is dyslexic, so a misspelled name on a diagram ships unseen. If a name comes back `not_canon` or `ambiguous`, stop and ask.
3. **Mark uncertainty in the picture.** Use dashed outlines for map sites whose distance is known but direction isn't, the tag `(inference)` for any collision no doc states outright, `Draft, not reviewed` under any antagonist whose strategy doc is unreviewed, and `(GM-only)` for things the players don't know.
4. **Shared style.** Georgia serif, parchment background `#f7f2e6` / `#f4ecd8`, ink `#231a12`, GM-note red `#9c2a1a`, and a `@media (prefers-color-scheme: dark)` block that remaps every class (bg `#1c1a16`, ink `#ecdfca`, red `#ff8a6c`). Use a fixed `viewBox` with matching `width`/`height`. Include `<title>` and `<desc>`. Use classes, not inline colours.
5. **Legibility.** Body text is 11–12.5px or larger, and titles 22px. No text overlaps a line or another label. If a column is crowded, wrap to more `<text>` lines. Don't shrink the font.
6. **Validate before you hand it over.** `python3 -c "import sys,xml.dom.minidom as m; m.parse(sys.argv[1])" <file>.svg` (xmllint isn't installed here), then render to PNG (`rsvg-convert` or `inkscape`) in the scratchpad and **look at it** with Read. Check light mode, and dark mode too if you can render it. Fix overlaps before reporting.

## Mode: `map`

**Sources:** the sandbox's Stage and Travel sections, plus any distances in the arc files.

**Grammar** (see `leilon-map.svg`):
- Draw the sandbox's hub as a red dot (`.hub`), other sites as dark dots (`.site`), and sites with unknown direction as dashed circles (`.unk`), placed at the stated distance in an arbitrary direction. Say so in `<desc>`.
- Each site gets a bold name (`.lbl`) and a one-line italic note (`.sub`): what's there and, if relevant, its current state.
- Roads are solid (`.road`), trails dashed (`.trail`), cross-country dotted (`.xc`), sea lanes blue dashed (`.sealane`). Label each with the source's patrol or danger note.
- Put distance labels (`.dist`) on the route, using the source's own wording ("~28 mi, one day").
- Terrain regions are soft ellipses with large italic names. The sea is a path along the correct edge.
- Leave out any compass rose or scale bar, because the map is schematic. Say "Schematic, not to scale" in `<desc>`.

## Mode: `arcs`

**Sources:** the sandbox's "Arcs running here", faction roster, and the affordance menu's "Pushes arcs" column, plus each arc file's one-line question/state.

**Grammar** (see `leilon-arcs.svg`):
- Each arc is a large circle with its own colour class. The title goes in bold, then 1–2 italic lines of current state. An arc with no arc file says so ("no arc file").
- **Affordances that push two arcs** sit in a `.bridge` box **on the line between those two arcs**, headed "Arc A + Arc B" and listing bullet affordances.
- Affordances that push one arc go in a "<Arc> only" box beside it.
- Factions are dashed lines (`.fac`) to the arcs they touch. Offstage tools are dotted lines (`.off`). GM-only notes are in `.gm` red italic.
- Draw the links first, then the nodes, then the bridge boxes, so the boxes cover the lines.
- If an affordance pushes three or more arcs, don't force it onto one line. Put it in a centre box with spokes, and note that in the caption.

## Mode: `antagonists`

**Sources:** one strategy doc per antagonist, plus the sandbox and `calendar.md` for the time columns. When the campaign has `docs/arcs/sandboxes/*-moves.md`, moves are an extra source. With `M=<workspace>/gm-assistant/skills/gm-arc/moves.py`, run `python3 $M at <place> --json` and `python3 $M who <antagonist> --json`. Cite the move files in `<desc>` and the Sources footer.

**Grammar** (see `leilon-antagonists.svg`):
- **Time runs left to right.** The first column is "Before now", then dated columns from `calendar.md`, then named future beats (quest names, the climax). Alternate the column shading (`.colbg`).
- **When moves exist, a lane is the villain's moves ordered by trigger** (from `who --json`), one step box per move, labelled from the move's own text. The strategy doc still supplies the header (faction, flaw, review status).
- **One lane per antagonist.** The left header gives the name (`.h`), the faction, `Flaw: …` (from the doctrine or strategy doc, per the Evil Overlord rule), and the review status (`.st`).
- Each lane has **step boxes** (`.step`, with the stroke in the antagonist's colour). Each box holds one plan step in ≤3 short lines, in the column the doc dates it to, with arrows between consecutive steps.
- **Collisions** are numbered red badges (`.badge` circle + `.bt` number) where a lane's step meets another plan, joined by a red dashed line (`.cf`). A collision that spans several lanes puts a badge at both ends. With moves, draw a collision only where an `after:` or `reacts_to` edge crosses lanes, and cite the move ids on its key line.
- **Key below the lanes:** a "Collisions" heading, then one line per number. Each line gives the place and date, who does what, and `(inference: …)` when no doc states it outright. End with an "Offstage:" line and any open GM questions.
- Allies and dated beats that aren't antagonists go in a footer line, not in lanes.
- Every antagonist plan here must already pass the Evil Overlord rules in its strategy doc. **Don't add steps** (a move edge that isn't in a move file doesn't get drawn). If a doc's plan looks like it breaks a rule, flag it to the GM. Don't fix it in the picture.

### Optional review gate

Collisions are an ordering and attribution call, so offer one checkpoint before you draw. **Ask once:** "Want to see the lanes and collision list first?" If the GM says yes, show a plain table of each lane's steps by column, then the numbered collisions with their source and every `(inference)` flagged, and wait for their changes. If no, draw it, and the `(inference)` tags in the key are the review surface. Don't take silence as a yes: if the question goes unanswered, ask again.

## Workflow

1. Confirm the mode(s) and the `<place>`. Read the sandbox file, and for `antagonists` read each strategy doc.
2. Open the matching reference SVG and copy its `<style>` block.
3. Collect the facts with their sources. Resolve every proper noun.
4. (`antagonists`) Run the optional review gate.
5. Hand-write the SVG: background, regions or columns, links, nodes or steps, labels, key, sources footer.
6. Validate: parse the XML, render a PNG, look at it, and fix any problems.
7. Write the file and update the link line in `<place>.md`.
8. Report: the files written, the sources used, the count of `(inference)` tags, and any names or plan issues that need the GM. Don't commit unless asked. If you commit, it's one campaign per commit.
