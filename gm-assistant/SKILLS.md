# gm-assistant skills — canonical index

Workspace-scoped GM skills. **Canonical files** live at `gm-assistant/skills/gm-*/SKILL.md`. **Runtime symlinks** at `.claude/skills/gm-*` (Claude Code) and `.agents/skills` (Antigravity) point back to those — both harnesses auto-discover them when you open any project inside the campaigns repo.

Edit the files in `gm-assistant/skills/`. The symlinks update transparently.

The skills share a design recipe — *minimal role-frame + rich context loadout from existing campaign docs* — derived from the toee/notes v1-vs-v2 A/B test (see [README.md](README.md)).

---

## The roster

### Pre-session prep cluster

#### `gm-session-prep` — the foundational prep skill

Generates a co-GM session prep document. Output mirrors `toee/notes/phase3_endgame.md`: win condition, default trajectory, the clever play, scene staging with branches, anticipated player questions, stage directions, open decisions.

**Triggers:** "prep the next session" • "co-gm me" • "help me run the next session" • `/gm-session-prep`

**Use when:** You need the whole prep doc, not just one piece of it.

---

#### `gm-faction-network` — operational map of a place

Output mirrors `toee/notes/nulb_network.md`: real-vs-cover identities, supply chains, what-the-party-knows-vs-what-the-GM-knows, ASCII flowcharts, quote canon for each NPC.

**Triggers:** "map the factions in {place}" • "give me the network for {town}" • "who's really running {place}" • `/gm-faction-network`

**Use when:** A single location has multiple competing intrigues you need to keep straight.

---

#### `gm-strategy-doc` — per-antagonist dossier

Output mirrors `toee/notes/hedrack_strategy.md` and `falrinth_strategy.md`: the NPC from inside their own head — their frame, their secret, the optimal play *for* them, the optimal play *against* them, contingencies, voice samples, what they'd never say.

**Triggers:** "give me strategy for {NPC}" • "how would {NPC} actually play this" • "I need a dossier for {antagonist}" • `/gm-strategy-doc`

**Use when:** A specific named antagonist needs deep strategic thinking before the session.

---

#### `gm-handout` — in-world artifact + GM wrapper

Output mirrors `toee/notes/handouts/04_kelno_unsent_letter.md`: precision-tooled in-world text (letter / ledger / dispatch / map / journal page / posted notice) plus a GM wrapper covering where/when found, player-side reveals, GM-side reveals, theatrical timing notes, the late-callback line.

**Triggers:** "I need a handout for {beat}" • "write {NPC}'s letter to {recipient}" • "draft a {ledger/map/dispatch}" • `/gm-handout`

**Use when:** You need a physical artifact the party can find on a body, behind a book, or pinned to a notice board.

---

#### `gm-npc-build` — single NPC dossier

Output is the Kostadis name+tic+anchor pattern (Eden "Gleeful" Gleeson + manservant with eyepatch and teddy bear). Smaller scope than `gm-strategy-doc` — for NPCs who need to exist now but may or may not graduate to recurring importance.

**Triggers:** "I need an NPC for {role/place}" • "build me an innkeeper" • "give me a {merchant/captain/fence}" • `/gm-npc-build`

**Use when:** A new NPC needs to be in the world. If they later prove plot-relevant, promote them to a strategy doc.

---

#### `gm-map-art` — photoreal mood art from a battle map

Turns a campaign's player battle map (PNG) into photorealistic overhead mood art with codex-cli image generation. Mood art only: no grid, layout approximate, never for tactical play.

**Triggers:** "photoreal version of the map" • "make map art" • "render the {location} map" • `/gm-map-art [map-png ...]`

**Use when:** You want an evocative picture of a place to show the players, not a map to fight on.

---

#### `gm-token-art` — Roll20 circular VTT tokens and `notes/art/` layout

Creates circular `1254 × 1254` RGBA Roll20 VTT tokens (via Antigravity `image-generator` / Nano Banana or Codex `image_generation` + bundled `scripts/stamp_token.py`) and enforces the single-location `notes/art/` layout across every campaign (`notes/art/tokens/<slug>.png` flat — never split by chapter; `notes/art/prompts/` for prompts/briefs; `notes/art/cards/` for cards; `notes/location_maps/` untouched for maps). Always checks `notes/art/tokens/` before generating or marking `*needs art*`.

**Triggers:** "create the missing tokens" • "generate token art" • "make tokens for the prep" • `/gm-token-art`

**Use when:** A session prep has `*needs art*` rows in its Table Setup checklist, or you want new/refreshed circular VTT tokens.

---

### At-the-table cluster

#### `gm-improv` — mid-session escape hatch

Three options for *what happens next* when the party goes off-script. Each honors the swerve (no railroading back), has one comedic-and-material consequence baked in, leaves a hook the GM can follow. Total output under 200 words, no doc written.

**Triggers:** "the party just did X, what now" • "they went off-rails" • "I didn't prep for this" • `/gm-improv`

**Use when:** The session is going somewhere you didn't prepare for and you need three options in the next 30 seconds.

---

#### `gm-npc-voice` — mid-session voice grab

Three verbatim lines + one tic + one thing the NPC would never say + one physical accompaniment. Total output under 150 words.

**Triggers:** "voice {NPC} for me" • "I'm about to play {NPC}" • "what does {NPC} sound like" • `/gm-npc-voice`

**Use when:** You're about to play an NPC in 30 seconds and need their voice in your ear.

---

#### `gm-roll-gates` — no single-roll gates

Finds places where one failed die roll the players can't work around blocks a lead, door, exit or reveal, or springs a heavy cost they couldn't see coming, and proposes a way around each. Live mode gives three ways forward in 20 seconds of reading; prep mode scans a document and lists every gate for the GM to rule. Carries the GM's precedents (a way to learn is enough; every dangerous creature needs an echo; failure is real, character death is not).

**Triggers:** "they failed the roll" • "we're stuck on a check" • "is anything here hanging on one roll" • "check this for roll gates" • `/gm-roll-gates`

**Use when:** A check just failed at the table and the story can't stall on it, or before a session to clear the prep of rolls that decide too much.

---

#### `gm-treasure` — running treasure tally

Turns one line from the GM ("party gets 1,100 cp, 160 sp, five malachites each worth 10 gp…") into a ledger entry and prints the party purse. A deterministic script (`treasure.py`) does all the arithmetic; the origin is `<campaign>/docs/treasure/ledger.json`, rendered to `ledger.md`. Spending, sales and splits are `out` entries; mistakes are fixed with correcting entries, never edits.

**Triggers:** "party gets …" • "loot: …" • "they spent / sold / split …" • "what's in the purse" • `/gm-treasure`

**Use when:** Treasure changes hands at or after the table.

---

### Mechanics & social-encounter cluster

#### `gm-statblock` — 5e stat blocks (the only lit-RPG skill)

Three modes: **convert** legacy edition (1e/2e/3.x/4e) to 5e via a 5e canonical chassis; **reflavor** an existing 5e block to a new theme (e.g. cleric → water cleric of Imix) preserving math; **build** from scratch at a target CR. Two output sizes: **quick** (essentials for mid-session) and **full** (with lair actions, treasure, tactics, CR calibration).

**The cardinal rule:** preserve the math, change the flavor. Every reflavored ability is annotated with its underlying 5e source (e.g., *"Tidal Mercy (reflavored Cure Wounds, 1st level)"*) so edge cases can be adjudicated at the table.

**Triggers:** "give me a stat block for {NPC}" • "convert {NPC} to 5e" • "reflavor {block} as a {theme}" • "I need a CR-N statblock" • `/gm-statblock`

**Use when:** You need a *playable* creature. Unlike the prose-prep skills which deliberately suppress mechanics, this one is mechanical by design.

#### `gm-fantasy-statblock` — Obsidian Fantasy Statblocks format

Takes a finished 5e block and writes it as a ```statblock note for the Fantasy Statblocks Obsidian plugin, with Dice Roller inline rolls (`` `dice: 1d20+4` ``) on every to-hit and damage. It owns the **format only**; for the numbers, it defers to `gm-statblock`.

**Triggers:** "make a statblock I can render in Obsidian" • "convert {block} to Fantasy Statblocks" • "add dice roller rolls to {block}" • `/gm-fantasy-statblock`

**Use when:** The creature is going into the Obsidian vault and needs to render in preview.

---

#### `gm-social-encounter` — wraps the flexai-social tool

Bridges the local `flexai-social` Flask app (`~/src/mytools/flexai-social/`, port 5105) to in-character narration. Auto-picks Social Role × Role Size × Social Context from campaign state, calls the API for NPC-turn rolls and result resolution, translates raw mechanical results ("Answers Grudgingly d100=47") into in-character behavior in the NPC's voice. Multi-turn — maintains continuity across the conversational volley.

**Solves:** "the party captured Orc #3 and wants to interrogate him" and "the party wants to question the rescued prisoners."

**Triggers:** "the party wants to interrogate {captive}" • "they're questioning the prisoners" • "make this conversation not boring" • `/gm-social-encounter`

**Two modes:**
- **Tool running** — calls `localhost:5105` for authoritative DCs and result tables (requires commercial FlexAI xlsx data files at the configured path).
- **Tool cold** — uses the rules framework from `RULES.md` and simulates rolls with `$RANDOM`. Less authoritative but produces the right *shape* of varied results.

**Known data gap:** the FlexAI DC workbook ships without Acquaintance DCs — skill falls back to Opponent/Bystander DCs and warns.

---

### Canon & campaign-record cluster

#### `gm-module-inventory` — canonical proper-noun registry for a module

Builds `docs/background/<module-name>-inventory.md`: every NPC, deity, location, plane, item/spell, faction/title, and event/concept in a published module, with canonical spelling. Sources from a 5etools source ID (preferred) or a module markdown file; per-chapter extraction agents, then a deterministic merge/dedup. Format matches the bundled `example-module-inventory.md`.

**Triggers:** "build an inventory for {module}" • "create a proper-noun list for {module}" • "canonical name list for {module}" • `/gm-module-inventory <module-name> [source]`

**Use when:** You want ground truth for names and spelling to hand to any LLM or tool, so hallucinated variants don't propagate.

---

#### `gm-quest-log` — player-facing quest log

Every open promise, contract, errand, and personal thread the *party* knows about, written in the voice of a party member who keeps notes. Rebuilt from session summaries, oldest to newest — the grounding docs are a cross-check only, because they run stale. Player knowledge only: never module trackers, dossiers, or GM secrets. Written next to the campaign's existing player handouts as a new `{session}-{author}-log.md`.

**Triggers:** "what quests do the players have open" • "make a quest list" • "player-facing quest log" • "what are the party's open threads" • `/gm-quest-log`

**Use when:** You want something you can hand straight to the players.

---

#### `gm-arc` — arcs and sandboxes across sessions

Tracks each campaign's arcs (storylines with a question, possible beats, rulings, and what the party has seen) and sandboxes (places the party lives in for several sessions, with factions and an affordance menu), kept in `clocks.md` and `junctions.md` under `docs/arcs/`. Five verbs: `new` drafts an arc or sandbox for GM confirmation, `import` drafts actor moves from a module playbook, `record` writes a played session's summary into the arcs as a GM-approved delta, `mine` searches the thread pool for plot ideas the players already planted, and `note` stages the GM's post-session thinking in `notes/session_prep/<date>_post_session.md` (leads for `record`, drafts that prep pulls in). Design rulings are in `working/arc-tracking/DESIGN.md` and `DECISIONS.md`.

**Triggers:** "make an arc for…" • "set up the sandbox for…" • "record last session into the arcs" • "what threads touch…" • "note this for prep" • `/gm-arc new|import|record|mine|note`

**Use when:** A storyline or place needs to carry the GM's intent across several sessions, so session prep stops rediscovering it.

---

#### `gm-sandbox-diagrams` — schematic SVGs for a sandbox

Three modes drawn by hand from a fixed recipe: `map` (a schematic location map with distances and travel), `arcs` (arcs as nodes, with the affordances that push two arcs drawn on the line between them), and `antagonists` (one time lane per antagonist from their strategy docs, with numbered collision badges and `(inference)` tags). Every label cites its source. It offers an optional review gate before drawing the collisions. Reference set: `Phandalin/docs/arcs/sandboxes/leilon-*.svg`.

**Triggers:** "draw the sandbox map" • "diagram the arcs for…" • "show the antagonists' plans and collisions" • `/gm-sandbox-diagrams map|arcs|antagonists|all <place>`

**Use when:** A `gm-arc` sandbox is set up and you want a glanceable picture of it for prep or the table.

---

#### `gm-module-monsters` — name the module's generic monsters, build the boss hierarchy

Four phases: **CR table** (script lookup from the 5etools bestiary, never typed) → **scan** (faithful inventory of unnamed monsters by tribe, with line citations) → **names** (tribe names, 3–8 named individuals per group with a distinguishing feature) → **hierarchy** (each tribe's boss by CR gap: Δ < 4 NOMINAL, Δ > 4 HARD, Δ = 4 NOMINAL+). The GM rules between every phase; every invented name is a canon ruling. Ported from the Hermes `name-module-monsters` skill; reference run in `obelisk/docs/background/monsters_*.md`.

**Triggers:** "name the monsters in this module" • "give the goblins a tribe" • "who's the bigger bad over…" • "monster hierarchy" • `/gm-module-monsters`

**Use when:** A module's stat-block monsters should be people with names, tribes and a chain of command.

---

#### `gm-module-playbook` — the published module, played straight

Turns a published-module section into a table playbook: what to say and when, in the module's own order and wording, with read-aloud text verbatim, triggers, NPC behaviour as written, checks with the printed DCs, branches, how the scene ends, an "easy to miss" list, and what the module leaves unsaid. A deterministic script numbers every paragraph, box, sidebar, list item and table, then checks the playbook cites all of them, quotes read-aloud verbatim, and prints no DC the module doesn't.

**Triggers:** "how does the module run this" • "what does the book say to do here" • "play it straight" • "no overlays" • `/gm-module-playbook [source] [section]`

**Use when:** Before a session that touches a module section, and you want the book's version with no campaign overlays.

---

#### `gm-table-copy` — one folding page to run from

Renders Markdown into a standalone, offline HTML page where cited module text and linked material fold open in place: Open all / Close all, a contents strip, fold state remembered across reloads, print keeps only the open folds. Mode `chapter` builds a module chapter's table copy from its playbooks (`gm-module-playbook` step 7b); mode `view` renders a `gm-prep-view` reading version. Needs markdown-it-py in `~/.venv`. The page is a replica: rebuild it, never edit it.

**Triggers:** "table copy of chapter N" • "one page I can run the chapter from" • "rebuild the table copy" • `/gm-table-copy chapter --title T <playbook.md …> -o OUT`

**Use when:** The GM wants to run a chapter (or a session's reading version) from one page, with the book text a click away.

---

#### `gm-prep-view` — a reading copy of tonight's prep

Reads the session's master prep and builds a reading version to run the table from: the first screen, one file per scene with tonight's changes worked into the cards' beats, earlier sessions' already-played beats folded shut, and the reference sections. Merged scenes are drafted by the model and replace nothing until the GM approves each one. Rendered through `gm-table-copy` into one offline page, `index.table.html`. Separate from `/gm-session-prep`, which writes the master and is untouched. The reading version is a replica: fix the master, then rebuild. Needs markdown-it-py in `~/.venv`.

**Triggers:** "reading copy of tonight's prep" • "prep view" • "make the prep easier to run" • `/gm-prep-view <master.md>`

**Use when:** The master prep is written and the GM wants a version that is easy to read and run at the table.

---

#### `gm-npc-dossier-cleanup` — taking NPC dossiers to GM-signed and published

Drives a campaign's summary-native NPC dossiers from "registered but undrafted or failing verify" to "GM-signed and published": assess, identity checks, re-link, draft, verify, one GM corrections page, apply, freeze, flag review, sign-off, publish, commit. Wraps CampaignGenerator's `summary_native` CLI and never reimplements it. Every wording change, sign-off and identity ruling goes to the GM. The procedure and its history are in `working/summary-native-npc-dossiers/WORKFLOW.md`.

**Triggers:** "clean up the NPC dossiers" • "draft the remaining NPCs" • "run the NPC workflow" • `/gm-npc-dossier-cleanup [campaign-dir]`

**Use when:** Summary-native NPC dossiers are registered but undrafted, or failing verify, and need to reach the published state.

---

#### `gm-player-calendar` — "The Road So Far" for the players

Builds or updates a player-facing Calendar of Harptos page showing the major events the party has lived through, day by day, from the campaign's GM-ruled `docs/arcs/calendar.md`. Claude drafts the event wording; every proper noun is checked against canon; the GM reviews the event list before anything is published. A deterministic script then builds the page from the reviewed JSON, republished to the same link.

**Triggers:** "show the players a calendar" • "update the players' calendar" • `/gm-player-calendar` • from `gm-session-prep`'s calendar step

**Use when:** The players should see the party's timeline, and the GM has ruled the dates.

---

#### `gm-bible-backfill` — a hand-written bible into ruled summaries

A staged runbook that turns a campaign's hand-written bible (one long markdown of chapters, no recordings) into `docs/chapters/`, per-chapter `session-summary.md` files, a GM-ruled Harptos calendar (`docs/arcs/calendar.md`), published `docs/summaries/`, and a players' calendar page. Each stage ends at a GM checkpoint and in its own PR; the skill works out which stages are already done and resumes there. Claude finds, counts, drafts and applies under count guards; every spelling, identity, date and wording is the GM's ruling. First run: stormgiants, 2026-11-06 (PRs #629–#633).

**Triggers:** "do the stormgiants process for {campaign}" • "backfill summaries from the bible" • "start {campaign}'s bible from the top" • `/gm-bible-backfill <campaign-dir> [stage]`

**Use when:** A campaign has a bible but no session recordings behind it, and needs summaries, a calendar and player-facing pages.

---

### Post-session cluster

#### `gm-voice-reconstruction` — PC dialogue against voice files

Rewrites each PC's verbatim quote blocks in a session's `scene_extractions_new/` toward their `voice/<character>_voice.md` register: strips filler, collapses false starts, invents nothing. A renderer, not an architect — no re-scoping, re-attribution, or re-ordering. Produces a human review table first; files are replaced in place only after explicit approval. Run `/session-summary-consistency` before it.

**Triggers:** "voice reconstruct the scenes" • "clean up the dialogue against the voice files" • "apply voice files to scene extractions" • `/gm-voice-reconstruction`

**Use when:** A session's scene extractions are VTT-clean but the PCs don't yet sound like themselves. One session directory at a time.

---

#### `gm-wiki-sync` — publish updates to `campaigns-public`, Kanka, and World Anvil

Mirrors new/updated session summaries and NPC dossiers from `kostadis/campaigns` to `kostadis/campaigns-public` via `sync-from-campaigns.sh`, then runs idempotent syncs to World Anvil (`Interconnected Realms`) and Kanka (`Interconnected Realms`, `Temple of Elemental Evil`, `Hillsfar`), honoring `disambiguate:` and `merge_into:` rules in `kanka/kanka-world.yaml`, and opens/merges the `campaigns-public` PR.

**Triggers:** "push new content to kanka and worldanvil" • "sync to kanka and world anvil" • "publish updates to wikis" • `/gm-wiki-sync`

**Use when:** You've merged new chapters, NPC dossiers, or calendar updates into `kostadis/campaigns` and want Kanka and World Anvil updated to match.

---

## Design notes shared across all skills

- **Campaign isolation.** Every skill refuses to operate outside one of the campaign subdirs (`Phandalin/`, `out-of-the-abyss/`, `Hillsfar/`, `toee/`, or a future sibling) — see the repo-root `CLAUDE.md` for the isolation rule.
- **Fanfic-not-lit-RPG by default.** Prose-prep skills suppress mechanical stat blocks unless asked. `gm-statblock` is the explicit exception.
- **1x1 questioning.** Each skill uses `AskUserQuestion` one question at a time, not in batches.
- **Output shape pinned to v2 ToEE examples.** Every prep skill points at a specific file under `toee/notes/` as its template. The skills are calibrated against *known-good* outputs, not against abstract style guidance.
- **Inline style notes per skill, not a separate style sheet.** The `finished-gm.md` profile is reference, not auto-loaded. Each skill inlines the 3-5 style bullets it needs.

---

## Extending the family

If a new GM workflow recurs enough to write down, write it as a skill. The prep and at-the-table skills share this pattern; the newer clusters follow it loosely:

```yaml
---
name: gm-<name>
description: <when to invoke + what it produces — this doubles as the trigger doc>
---

# gm-<name>

## When to invoke
- trigger phrases

## Inputs to confirm (one at a time, via AskUserQuestion)
1. ...

## Required context (read in this order)
1. ...

## Style notes for this output
- 3-5 inline bullets

## Output shape
{template}

## Steps
1. ...

## What this skill is NOT for
- (cross-reference to sibling skills)
```

Add the new skill to this index so the roster stays canonical.

---

#### `prep-reading-copy` — one Markdown reading copy of a session's prep

Picks the prep files for a named session, puts them in order in a `selection.json` manifest, and compiles them into a single reading copy with the bundled `scripts/compile_prep.py`, keeping source prose and status labels intact. It writes no new prep and changes no canon. Output goes to `<campaign>/notes/reading_copies/<session>/`. Only `selection.json` is committed, because the compiled `.md` can be rebuilt from it.

**Triggers:** "give me all the prep in one doc" • "reading copy of the prep" • "regenerate the prep compilation" • `/prep-reading-copy`

**Use when:** You want to read a session's prep straight through before running it.
