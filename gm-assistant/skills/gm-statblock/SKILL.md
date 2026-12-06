---
name: gm-statblock
description: Generate or convert a 5e stat block, with optional re-flavoring (theme / cult / element / faction) that PRESERVES the underlying math. Three modes — (a) convert a legacy-edition block (1e/2e/3.x/4e) to 5e using published 5e creatures as the math chassis; (b) re-flavor an existing 5e block to a new theme (e.g. cleric → water cleric, where spells are renamed and re-described but mechanically unchanged); (c) build from scratch at a target CR. Also supports a quick mode (essentials only, mid-session) and a full mode (with lair actions, treasure, tactical notes). Invoke when the user says "give me a stat block for X", "convert X to 5e", "reflavor Y as a Z", "I need a CR-N statblock for X", "/gm-statblock". Unlike the other gm- skills, this one IS lit-RPG mechanical — real numbers, real action economy.
---

# gm-statblock

The mechanics-bearing sibling of the prose-prep skills. The other gm-* skills deliberately omit stat blocks; this one is where they live. Use this skill when the user needs a *playable* creature at the table — accurate 5e math, dressed in the right flavor.

## When to invoke

Trigger phrases:
- "give me a stat block for {NPC}"
- "convert {NPC / module monster} to 5e"
- "reflavor {existing block} as a {water/fire/fey/undead/etc} {role}"
- "I need a CR-{N} statblock for {role}"
- "what's {NPC}'s stat block"
- "/gm-statblock"

If the user wants the NPC's *personality, plan, voice* — that's `gm-strategy-doc` or `gm-npc-build`. This skill is mechanics only.

## Inputs to confirm (one at a time, via AskUserQuestion)

Skip any input the user already supplied in the invocation.

1. **Mode.** One of:
   - **Convert** — there's an existing block in a legacy edition (1e/2e/3.x/4e). User points to the source.
   - **Reflavor** — there's an existing 5e block. User says what theme to re-skin it as.
   - **Build** — no source; build from scratch at a target CR for a specific role.
2. **The source / target.**
   - Convert mode: which legacy block? (e.g. "Belsornig from 1e ToEE", "the canon Mordrammo block")
   - Reflavor mode: which 5e block? (e.g. "Priest", "Cult Fanatic", "Acolyte", "Cleric of the Tempest Domain") — and what theme? ("Water cleric of Imix", "Lolth-touched drow priestess", "Fey emissary")
   - Build mode: what role? ("Town watch sergeant", "river-bandit captain") and what CR target?
3. **CR target.** The party's level matters more than the block's "canonical" CR — a 1e Belsornig was challenging in 1e math but trivial at 5e level 15. Ask the user what CR they need for *their* party. Default: derive from `docs/party_state.md` and pick a CR that makes this a single-creature credible threat or a mook depending on role.
4. **Quick mode or full mode?**
   - **Quick** — just AC, HP, speed, ability scores, attacks, key traits. ~30 second read. For mid-session use.
   - **Full** — quick mode PLUS reactions, lair actions if a leader, tactical notes, treasure, "how they actually fight."
5. **Solo encounter or part of a group?** Affects HP target (solo creatures need ~3× HP) and whether to give them legendary resistances or escape mechanics.

## Required context (read in this order)

1. The NPC's existing dossier under `docs/npcs/` if any
2. Any sibling strategy doc `notes/{npc}_strategy.md` — affects tactical notes
3. `docs/party_state.md` — to size the CR correctly
4. `docs/background/` and any published-module source — for the legacy block if Convert mode
5. **5etools MCP if configured** — use `get_section` or `search` to pull canonical 5e base stat blocks to use as the math chassis. Don't paraphrase from memory; look up the actual block.
6. Existing reflavored blocks under `notes/` for naming conventions specific to this campaign

If 5etools MCP isn't available, fall back to: use the canonical 5e block from the SRD or Monster Manual that best matches the role + CR target, and note the source in a comment.

## The cardinal rule: preserve the math, change the flavor

When **re-flavoring**, every mechanical effect must come from a real 5e ability (spell, attack, trait). Do not invent. The re-flavor changes:

- **The ability's *name*** (e.g., *Cure Wounds* → *Tidal Mercy*).
- **The ability's *description*** in the stat block (replace fire imagery with water imagery, replace "divine light" with "cold currents," etc.).
- **The damage *type*** ONLY if you swap one type for another of equivalent rules-impact (fire ↔ cold is usually fine; fire → necrotic is not — necrotic is far less commonly resisted than fire, so this would change power).
- **The save / attack** stays the same. DCs unchanged. Save type unchanged unless you're explicitly tuning.

When **converting** legacy → 5e, the math is *built fresh from 5e canon*, not arithmetically translated. A 1e block does not have a 5e math equivalent — pick the closest 5e canonical block, re-skin it, adjust HP/AC ±10% if needed for tone.

**Mark every reflavored ability with its underlying 5e source** in the stat block, so the GM can adjudicate edge cases at the table:

```
- ***Tidal Mercy*** *(reflavored Cure Wounds, 1st level)*. The priest gestures, and
  a coil of cold seawater envelops the target, knitting their wounds.
  One creature the priest can touch regains hit points = 1d8 + 3.
```

The italic parenthetical line is the GM's reference. Don't omit it.

## Damage-type swaps that are safe vs unsafe

Use this table when re-flavoring elemental abilities.

| Original | Safe swap | Risky swap | Why |
|---|---|---|---|
| Fire | Cold, lightning, thunder | Necrotic, radiant, psychic | Necrotic/radiant/psychic are far less commonly resisted; you'd be buffing the creature. |
| Cold | Fire, lightning, thunder | Necrotic | Same. |
| Acid | Poison, force | — | Acid and poison are similarly common; force is rare-resist (slight buff, often acceptable). |
| Slashing/Piercing/Bludgeoning | Each other | Don't swap to non-physical without recalibration | Resistance to non-magical physical is common; abilities that bypass that change in value. |

When in doubt, *keep the damage type* and only change the *description*. ("The Tidal Mace is treated as a magical bludgeoning weapon that strikes with the weight of compressed water" — still bludgeoning, no math impact.)

## Style notes specific to this skill

- **5e formatting conventions.** Use the standard 5e stat block format. Italicized trait names, bolded action names, parenthetical roll formulas (e.g., `(1d8 + 4)`), `DC N {Stat} saving throw`, `+N to hit, reach 5 ft., one target`, etc.
- **Flavor in the descriptions, not in the stat line.** AC 18, HP 102, Speed 30 ft. — these are the same regardless of theme. The flavor lives in the trait/action *text*.
- **Tactical notes belong at the bottom in full mode.** A short "How this creature fights" paragraph. Belsornig should fight differently from a generic priest — he's a tired administrator who breaks for the door if the fight goes wrong, not a fanatic who dies in place. *That* is the GM's at-the-table currency.
- **Lair actions only for tier-4 leaders or boss creatures.** Don't proliferate them.
- **Spell lists go in a single paragraph block**, not in a table. Group by level. Mark reflavored names with the underlying spell in italics.
- **CR sanity-check at the end.** State: "intended CR {N}, calibrated for a party of {level}, {composition}. Expected outcome: {tough fight / mook / boss with retreat option}."

## Output shape

**Filed blocks use the Fantasy Statblocks format** (GM 2026-11-24). The campaign's `notes/` folder is an Obsidian vault with the *Fantasy Statblocks* plugin, and auto-parse is on. Every file in `notes/statblocks/` holds its numbers in a fenced `statblock` YAML block, and its frontmatter is `statblock: inline`, so the plugin adds the creature to its bestiary (`monster: {Name}` in any note pulls it in). Prose (header notes, How to play, How they fight, Tactics, Tells, Treasure, CR calibration, Source) stays plain markdown around the block. Model: `Phandalin/notes/statblocks/lim.md`.

Rules for the block:
- **The plugin registers only the first `statblock` block in a file.** When a file has several creatures, put the one the GM will look up first, and give the others their own blocks under `###` headings.
- **Don't write modifiers or XP.** The plugin works out ability modifiers from `stats` and XP from `cr`.
- `saves` and `skillsaves` take numbers only (`- dexterity: 6`). When a skill line carries a note (expertise marked in bold, a `[RULED]` tag, "(he won't use it)"), keep the whole line as markdown directly under the block instead of losing the note.
- Trait and action `desc` fields render markdown, so ruling tags, *italics* and the reflavored-from parenthetical go in them unchanged. Put the reflavored parenthetical in `name` (`name: "Tidal Mercy *(reflavored Cure Wounds)*"`).
- Quote any value that contains `:` `#` `` ` `` `[` `*` or a leading `+`, and use `|` block style for a multi-line `desc` (for example spell lists).
- Quick mode printed to chat mid-session may stay as plain markdown, which reads better in a terminal. Anything filed uses the block.

For **quick mode**:

````
---
statblock: inline
---
# {Name}: stat block

*{Provenance line: mode, date, the prep it was built for, chassis, GM rulings.}*

**{Name}**: {one-line concept: "Tired water-cult administrator, level-7 cleric chassis"}

```statblock
layout: Basic 5e Layout
name: {Name}
size: {Medium}
type: {humanoid}
subtype: {human}
alignment: {lawful evil}
ac: {N}
ac_class: {source}
hp: {N}
hit_dice: {XdY + Z}
speed: {N} ft.
stats: [{STR}, {DEX}, {CON}, {INT}, {WIS}, {CHA}]
saves:
  - {dexterity}: {N}
skillsaves:
  - {perception}: {N}
damage_resistances: {as relevant}
damage_immunities: {as relevant}
condition_immunities: {as relevant}
senses: {darkvision 60 ft., passive Perception N}
languages: {as relevant}
cr: "{N}"
traits:
  - name: "{Trait name} *(reflavored {underlying}, if applicable)*"
    desc: "{Short description.}"
actions:
  - name: Multiattack
    desc: "{Description.}"
  - name: "{Attack name}"
    desc: "*Melee Weapon Attack:* +{N} to hit, reach {N} ft., one target. *Hit:* {N} ({dice}) {damage type} damage."
  - name: "{Spell-like ability} *(reflavored {underlying spell}, {level} level slot)*"
    desc: "{Short description.} {Effect line.}"
```

**How they fight:** {2-3 sentences. Their tactical preference. When they break and run.}
````

For **full mode**, the file **opens with How to play them**, above the quick block. The GM reads this first at the table; the numbers are for lookup. (GM 2026-10-27: mechanics bury structure, so the playing guide comes before the math. Model: `Phandalin/notes/statblocks/aletra-sotorra.md`.)

```
## How to play them (read this first)

**One idea:** {one sentence the GM can hold in their head: "a busy executive at a meeting she has already decided".}

**Their body.** {How they stand, move and react when hit.}

**Their voice.** {Register and two or three words they use. Link the voice file or strategy doc's voice samples; don't copy them.}

**Round by round:**
1. {Opening: what the party notices first.}
2. {Their first real move.}
3. {The pivot: what changes mid-fight.}
4. {The end: death, retreat, surrender or capture, and the line they say.}

**Lines you can use or cut** (mark any you wrote as not canon):
- {Trigger}: *"{line}"*

**Never:** {what they would never say or do, from the strategy doc.}

**If a player works it out:** {what the GM does when a player names the tell or the plan.}
```

Then add the full-mode mechanics **inside the same `statblock` block**:

```
reactions:
  - name: "{Reaction name} *(reflavored {underlying}, if applicable)*"
    desc: "{Trigger.} {Effect.}"
legendary_description: "{N} per round"        # bosses only
legendary_actions:
  - name: "{Action}"
    desc: "{Effect.}"
lair_actions:                                  # only if leader / boss / has a defended area
  - name: Lair Actions
    desc: |
      On initiative count 20, the {creature} can take one of the following lair actions; it cannot use the same lair action two rounds in a row.
      - {Action 1.}
      - {Action 2.}
      - {Action 3.}
```

Spellcasting goes in `traits`, as one entry with a `|` block `desc`:

```
  - name: "Spellcasting"
    desc: |
      The {creature} is a {level} caster. Spellcasting ability is {Stat} (spell save DC {N}, +{N} to hit with spell attacks). Spell slots: {1st-1 2nd-2 3rd-3 ...}.
      - **Cantrips:** *{Spellname 1}* (reflavored *X*), *{Spellname 2}* (reflavored *Y*), ...
      - **1st level ({N} slots):** *...*
      - **{etc}**
```

After the block, as markdown:

```
**Tactics**

{1-2 paragraphs. How this creature actually plays the fight. Opening move, mid-fight pivot, escape condition. The "when they break and run" line is load-bearing.}

**Tells**

{What the players can see that reveals the plan or the weakness. A player who reads them has earned something.}

**Flaw and blind spot** *(villains only)*

{The flaw the GM recorded in the strategy doc or doctrine, and the blind spot it opens in this fight. The villain thinks the flaw is correct, so write the tactic as they would defend it; the flaw should be the only weakness in how they fight. Never invent the flaw; if none is recorded, ask the GM.}

**Treasure**

{What's on the body if they die. Tied to the campaign — Kelno-style "the dagger of venom he was saving for one of his rivals" is the kind of specificity that matters.}

**CR calibration**

Intended CR {N}, sized for a party of {level} ({N} PCs of {classes}). Expected outcome: {brief}.

**Source / chassis**

This block uses {published 5e block, e.g., "Priest (MM p348)"} as its mathematical chassis, reflavored as {theme}. Spell list adjusted: {what changed}.
```

## Steps

1. Resolve mode + source + target via AskUserQuestion 1x1.
2. Read the NPC's dossier + party_state.md + 5etools chassis (via MCP if available).
3. Pick the underlying 5e canonical block and state it explicitly to the user before producing the block — give them a chance to redirect. ("I'm going to use *Priest (MM p348)* as the chassis for Belsornig, reflavored as a water cleric of Imix. Sound right, or would you prefer *Cleric of the Tempest Domain* or a custom build?")
4. Once chassis is confirmed, produce the stat block in the requested mode.
5. Save the result depending on context:
   - Quick mode mid-session: just print to chat; do not file.
   - Anything built before the session, quick or full: save to `notes/statblocks/{npc-slug}.md` (create the dir if needed), in the Fantasy Statblocks format above (`statblock: inline` frontmatter plus a `statblock` block). A full-mode file opens with **How to play them**. **Link it from the prep it was built for** ("Open alongside", and the scene it appears in) in the same step, or ask the GM which prep. A session prep never copies the numbers into the scene (`gm-session-prep`, step 10). *Failure this fixes: at the machine-room session (Phandalin, played 2026-10-28), Bimble's quick block had been filed but was linked from nothing. The GM said "I thought I had created a stat block" and had to hunt for the numbers mid-combat.*
6. End with the CR calibration line and source/chassis line, so the user can re-derive at the table if something feels off.

## Common pitfalls to avoid

- **Don't reflavor by inventing.** If you can't find a 5e ability that does what the legacy block did, name a *close* 5e ability and note the gap explicitly. Tell the user: "the 1e block had X, the closest 5e equivalent is Y, here's the difference."
- **Don't scale by arithmetic.** A 1e CR-6 is not a 5e CR-6. Pick the right *5e* CR for the party, not the legacy CR.
- **Don't pad with flavor in the stat line.** *"Tidal Mace (cool-looking, glows with seawater) — +7 to hit, …"* is wrong. Flavor lives in trait/action descriptions, not action headers.
- **Don't omit the underlying-mechanic parenthetical.** The GM will adjudicate edge cases at the table and needs to know what spell/ability they're really calling.
- **Don't add lair actions or legendary actions to a non-boss.** Inflation kills the framework.

## What this skill is NOT for

- The NPC's motivations, voice, or strategic plan (use `gm-strategy-doc` or `gm-npc-build`)
- A faction overview (use `gm-faction-network`)
- A handout the NPC wrote (use `gm-handout`)
- Pre-session prep at the scene-design level (use `gm-session-prep`)
- Mid-session voice grab (use `gm-npc-voice`)
- Mid-session "what should happen next" (use `gm-improv`)
- Formatting a finished block as an Obsidian Fantasy Statblocks note with Dice Roller rolls (use `gm-fantasy-statblock` on this skill's output)
