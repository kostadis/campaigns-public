---
name: gm-module-monsters
description: Name and tribalize every unnamed or generic monster in a D&D 5e module, then build each tribe's boss hierarchy by CR gap (Δ < 4 NOMINAL, Δ > 4 HARD, exactly 4 NOMINAL+). Use when the GM wants a module's stat-block monsters turned from "orcs" into "orcs of tribe X" with names and distinguishing features, asks who the bigger bad over a tribe is, wants a monster chain of command, or says "name the module monsters" / "monster hierarchy" / `/gm-module-monsters` — for any module (Out of the Abyss, Phandelver and Below, Curse of Strahd, homebrew 5etools JSON).
---

# gm-module-monsters

Four phases turn a module's generic monsters into named, tribed creatures with a boss hierarchy:

0. **CR table.** A script reads CRs from 5etools.
1. **Scan.** A faithful inventory of the unnamed monsters, grouped by tribe.
2. **Names.** Tribe names, plus named individuals with distinguishing features.
3. **Hierarchy.** Each tribe's boss, classed NOMINAL or HARD by CR gap.

Ported from the Hermes `name-module-monsters` skill, with the obelisk run's lessons added. The reference output is `~/obelisk/obelisk/docs/background/monsters_*.md`. Read those files as a format template before starting a new module.

## Who decides what (human checkpoints)

The model drafts every phase. The GM rules on these points before the next phase starts:

| After | The GM rules on | Why it's a precision decision |
|---|---|---|
| Phase 0 | Every AMBIGUOUS or NOT FOUND row, and any module-variant vs. MM choice | Every Δ in Phase 3 depends on these numbers |
| Phase 1 | Which monster belongs to which tribe, and which ones are named NPCs left out | Scope. A wrong grouping puts the wrong boss over the wrong tribe |
| Phase 2 | **Every invented name** | A new name becomes canon. Show each name spelled out. The GM is dyslexic, so never let a name slip through in a long list |
| Phase 3 | Nominated bosses for leaderless tribes, and every NOMINAL+ (Δ = 4) | The rule leaves these open on purpose |

If a checkpoint has more than about a dozen rulings, publish one Approve / Reject / Discuss artifact rather than asking them one at a time in chat (repo CLAUDE.md). UNDECIDED is not a verdict: ask again.

## Inputs

- **Module text.** Markdown or plain text, for example `docs/background/<module>.md`. For a 5etools adventure JSON, flatten it first: `python scripts/flatten_5etools.py <module.json>`. That writes one line per text leaf, prefixed with its `[Section > Subsection]` breadcrumb, so the scan can cite locations. The 5etools MCP `get_section` also works for published modules.
- **Name sources, loaded first.** The campaign's canon chain: `config/party.yaml`, the spell-pass glossary, `docs/entity_registry.yaml`, then any `name_glossary.md` or module inventory (`gm-module-inventory`). These say which "monsters" are named NPCs. Named NPCs are left out of the unnamed pool and never renamed.
- **Output folder:** `<campaign>/docs/background/`, next to the module text.

## Phase 0 — CR table (`monsters_cr_reference.md`)

**CRs are looked up, never typed.** The obelisk hand-built table had 28 of 95 rows wrong, and Phase 3 inherited every one.

1. List each monster type the module uses, one per line as `Name | SOURCE`. Pin the module's own appendix source when it has variants (`PaBTSO`, `OotA`).
2. Run `python scripts/cr_lookup.py monsters.txt --out <dir>/monsters_cr_table.md`. It reads `~/src/5e-tools-kostadis/data/bestiary/`, and `--data-dir` overrides that. It follows `_copy` stat blocks to the source of their CR, marks name collisions **AMBIGUOUS**, and marks misses **NOT FOUND**.
3. If the data folder isn't present, use the 5etools MCP `get_monster(name, source)` for each row instead, and record the source.
4. Write `monsters_cr_reference.md`: put the boss-tier rule at the top, then the table. Add a header saying it was generated, and to fix the lookup and regenerate rather than hand-edit. Note the edition: XMM (2024) rows are not drop-in for a 2014 table without a GM ruling.

→ **Checkpoint 0.**

## Phase 1 — Scan (`monsters_phase1_scan.md`)

A faithful inventory, with citations. Don't invent, rename, or recount anything.

For large modules (3,000+ lines), give each chapter chunk its own subagent, writing `_scan_A.md`, `_scan_B.md` and so on, then merge. Each scan records:
- the monster type
- the tribe or faction, using the module's own labels
- the chapter
- the area and line number
- the count, copied verbatim (`1d4`, `2d4`, "about fifteen")

Leave out named individuals, checked against the name sources.

The merged file has:
- one `## TRIBE N — <label>` section per tribe, with numbered groups (`1.1 Goblins`)
- for each group: **Chapters**; **Areas & counts** with line citations; **Total**, with dice kept as written; **Module descriptors**, quoted; and a **Named-leader flag** (who, or NONE)
- a **MASTER SUMMARY TABLE** and a group count
- an **EXCLUDED NAMED INDIVIDUALS** list

When merging chunks, combine duplicates across chapters: a goblin group in ch1 and ch5 is one entry with both areas. Don't let the merge recount.

→ **Checkpoint 1.**

## Phase 2 — Names (`monsters_phase2_descriptions.md`)

### Source the color from the GM's books first

Tribe customs, naming conventions, individual quirks and lairs come from the GM's library where it has them. The model fills only the gaps, and marks them. The books are a better source of color than the model, and every borrowed detail stays traceable.

1. **Library passage search (DMsGuild books).** Run `library search "<monster> <tribe|names|lair|personalities>" --limit 5 --json` (CampaignGenerator's RLM library, `~/.venvs/main/bin/library`), or use the `library_search` MCP tool. Results are whole sections and can be noisy, so keep only the ones about this creature. Before quoting, check each quote with `library verify-citation`.
2. **rpg-library PDFs for other publishers.** Use the `rpg-library` MCP (`search_books`, `find_books_by_tag`, `get_book` for bookmarks and page numbers) to find a book, then `pdftotext -f <p> -l <p>` to read the pages. Strong sources:
   - Raging Swan's *GM's Miscellany: Tribes Most Foul* and *TRIBES Anthology I–III*: kobolds, troglodytes, lizardfolk, bugbears, duergar, orcs, gnolls, hobgoblins and more.
   - *D100 NPC Lists: Underdark*.
   - *Monstrous Lair* (for example #94 Myconids' Grove).
3. **Systems:** many sources are Pathfinder or 3.5. Take **color only** (names, customs, appearance, tactics, lair dressing), never numbers. CR always comes from Phase 0.
4. **Cite every borrowed item** inline as `[Book, p. N]`. Anything the model writes without a source is tagged `[INVENTED]`. The GM can then see, line by line, which color came from a book and which came from the model.
5. **Adapt, don't transplant.** A Pathfinder tribe's name or deity may clash with the setting. Use its naming pattern and customs, and flag any proper noun taken whole (a god, a place) for the GM to rule on.

### Names: follow the species table

**Read `references/name_sources.md` before drawing any names.** It is the GM-ruled source for each species: which book to use, whether to take names directly or blend two lists by script, when to use an epithet, and which creatures go unnamed. Following it keeps a species sounding the same in every campaign. A campaign override needs a GM ruling, recorded in its `docs/background/monsters_name_sources.md`. If a direct list runs short, stop and ask the GM; never invent names to fill it. If a species has no row, propose one and get the GM's ruling first.

**Draw names by script, never by hand:**
- `scripts/extract_name_list.py BOOK.pdf --title "..." --pages 2,3 --out list.txt` turns a d100 list into cited lines. It fails loudly on missing rows: a partial list is set aside, not used.
- `scripts/draw_names.py --a LISTS [--b LISTS] [--full] --seed N --count 3 --canon <canon chain files>` makes direct or blended candidates from a recorded seed and drops clashes with canon. It prints `RUNNING SHORT` when a list runs out.

The GM picks one candidate per individual. Extracted lists live in `~/src/homebrew-private/book/ennead-name-lists/` (private repo), so every campaign can reuse them. Copy or point at them from `<campaign>/docs/background/monsters_work/name_lists/` (gitignored). Purchased text never goes in the campaigns repo.

### Then write each group

For each approved Phase 1 group, write:
- **Full tribe name.** Keep the module label and add a name, for example "Cragmaw band — the Jagged-Tooth Tribe". Invent a D&D-style warren, lair or pack name only for monsters the module leaves untribed.
- **CR**, from the Phase 0 table only.
- **Named module leaders**, kept exactly as written, each marked "not renamed".
- **3–8 named individuals.** Use 1–2 word names, each with one concrete feature (a scar, a missing ear, a pet, a tic) and a line on what they do in their area. Name a representative sample, not all 31 goblins.
- **Group flavor.** A paragraph tied to the module's own quoted descriptors.

End with a **COVERAGE NOTE** confirming every Phase 1 group was named.

Before the GM sees it, check every invented name against the canon chain. Flag any name that collides with an existing NPC, PC or place, or is one transposed letter away from one. The module's "Pip" colliding with the campaign's Pip Thistlewick is the obelisk example.

→ **Checkpoint 2.** Nothing is canon until the GM approves it.

## Phase 3 — Hierarchy (`monsters_phase3_hierarchy.md`)

The rule goes at the top of the file:
- **Δ = CR(boss) − CR(rank-and-file).** When a tribe has several tiers, use the **highest** rank-and-file CR. That gives the smallest, most conservative gap; note the range.
- **Δ < 4 → NOMINAL** (a leader in name only). **Δ > 4 → HARD.** **Δ = 4 → NOMINAL+ (borderline hard)**, flagged for review and never quietly called hard.

Cases:
- **Named module boss:** keep the name and compute Δ. Note meta-chains, for example Sawplees → Ruxithid (NOMINAL) → fanatics (HARD).
- **Boss weaker than its elite:** report the negative Δ. It's a real finding, not an error.
- **Leaderless tribe:** *propose* a boss from the Phase 2 names, or mark it **NO BOSS — ambient**. Stirges, oozes and solo predators usually go here.
- **Apex creature with no tribe** (an elder brain, a kraken): mark it as an apex threat, not a tribe boss.

End with an ASCII **hierarchy tree** (boss → tribe, with its class), a **summary table** (Tribe | Boss | Rank CR | Boss CR | Δ | Class), and a **bottom line** counting HARD, NOMINAL+ and NOMINAL.

→ **Checkpoint 3.**

## Verification

- Phase 1: every generic monster is covered, with counts and citations copied word for word, and no named NPCs included.
- Phase 2: every group is named, the coverage note is present, no module NPC was renamed, and the GM has approved every invented name.
- Phase 3: every tribe is classified, Δ = 4 is marked NOMINAL+, tribes with several tiers use the highest CR, and every CR traces to the Phase 0 table.
- Commit scope: one campaign per commit (repo CLAUDE.md).

## What this skill is NOT for

- A full proper-noun inventory of the module: use `gm-module-inventory`.
- Stat blocks for the named creatures: use `gm-statblock`, then `gm-fantasy-statblock` for Obsidian.
- A faction's goals, network or strategy: use `gm-faction-network` or `gm-strategy-doc`.
- A villain's moves: those go through `gm-strategy-doc` and the Evil Overlord check.
