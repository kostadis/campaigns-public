---
name: gm-fantasy-statblock
description: Write a 5e stat block as an Obsidian note for the Fantasy Statblocks plugin, with Dice Roller inline rolls for attacks and damage. Use when the user wants a creature, monster, or NPC to render in Obsidian preview, mentions Fantasy Statblocks, a "statblock code block", or Dice Roller formulas in a stat block, or wants an existing markdown stat block converted to the plugin format. For the 5e math itself (convert, reflavor, build at CR), it hands off to gm-statblock.
---

# gm-fantasy-statblock

Renders a 5e stat block as a fenced ```statblock YAML block in an Obsidian note. Attack and damage rolls are Dice Roller inline code (`` `dice: 1d20+4` ``), so they can be clicked in preview.

This skill is the **output format**. The numbers come from [gm-statblock](../gm-statblock/SKILL.md). If the user needs a converted, reflavored, or CR-built creature, run gm-statblock first, then format its result here. Don't redo the math in this skill.

## Where files go

- The campaign's `notes/statblocks/` folder, one file per creature or encounter, named with a lowercase hyphenated slug (`peebles.md`).
- **Converting an existing markdown stat block happens in place** (GM 2026-11-24 for Phandalin, 2026-11-25 for Hillsfar). Edit the file itself; don't write a `-fantasy-statblock.md` sibling. Git keeps the old text. This is the same convention as `gm-statblock`'s "Output shape" (model: `Phandalin/notes/statblocks/lim.md`).
- Don't edit canon (`docs/`, `summaries/`, the entity registry) from this skill. Notes are staging.

## Note skeleton

The frontmatter `statblock: inline` makes the plugin add the creature to its bestiary, so `monster: <Name>` in any note pulls it in. When converting, the file's prose (headings, How to play, tactics, ruling tags, links) stays verbatim and in its original order; the block replaces the old stat lines where they stood.

````markdown
---
statblock: inline
---
# <Name>: stat block

<Existing prose, unchanged. For a new note: a provenance line saying which numbers came from 5etools or gm-statblock, and which are [INVENTED].>

```statblock
layout: Basic 5e Layout
name: <Name>
size: <Small|Medium|Large|Gargantuan ...>
type: <humanoid|dragon|...>
subtype: <optional, e.g. gnome>
alignment: <e.g. chaotic evil>
ac: <number>
ac_class: <optional, e.g. natural armor>
hp: <number>
hit_dice: <e.g. 3d6 + 6>
speed: "<e.g. 40 ft., fly 80 ft.>"
stats: [STR, DEX, CON, INT, WIS, CHA]
saves:              # optional, full ability names
  - dexterity: 9
skillsaves:         # optional, skills and skill-based saves as bonuses
  - perception: 16
senses: "<e.g. darkvision 120 ft., passive Perception 12>"
languages: "<comma-separated>"
damage_resistances: "<text>"     # optional
damage_immunities: "<text>"      # optional
condition_immunities: "<text>"   # optional
cr: <e.g. 1/2 or 21>
spells:             # optional, list of strings
  - "<spell text>"
traits:
  - name: <Trait>
    desc: "<text>"
actions:
  - name: <Action>
    desc: "<text with dice roller inline code>"
legendary_actions:  # optional
  - name: <Name>
    desc: "<text>"
bonus_actions:      # optional
  - name: <Name>
    desc: "<text>"
reactions:          # optional
  - name: <Name>
    desc: "<text>"
```
````

## Rules

- **Use the field names exactly as the skeleton shows.** The keys are `hit_dice`, `ac_class`, `skillsaves`, `legendary_actions`, `bonus_actions`, `damage_resistances`, `damage_immunities`, `condition_immunities`, `damage_vulnerabilities`. Don't invent keys. The `layout` line is always `Basic 5e Layout`.
- **`stats` is one flow list of six ability scores** in STR, DEX, CON, INT, WIS, CHA order. Scores, not modifiers. No modifiers or XP anywhere in the block: the plugin works them out.
- **Quote any value containing `:` `#` `` ` `` `[` `*` a comma, or a leading `+`/`-`** (`speed`, `senses`, `languages`, every `desc` with a dice span). Use `|` block style for multi-line text such as spell lists.
- **The plugin registers only the first `statblock` block in a file.** In a file with several creatures (an encounter wave, a guard post), the one the GM looks up first gets the first block; each other creature gets its own `###` heading and its own block.
- **A line the block can't hold stays as markdown directly under it, verbatim**: a skill line with expertise in bold or a ruling tag, an initiative footnote, proficiency and level.
- **Quick-reference notes** (a one-line chassis summary, "for reference only"): build the block from only the fields the note states. Never fill a missing number from memory or a book; leave it out.
- **Skills go in `skillsaves` as `skill: bonus`.** Saving throws go in `saves` with full names.
- **Every to-hit and damage roll is a Dice Roller span**, with the average in parentheses: `` To hit: `dice: 1d20+4` (+4), reach 5 ft. Hit: `dice: 1d4+2` (3) bludgeoning. ``. Recharge text stays plain unless the user asks for a roller.
- **Keep the source wording.** When gm-statblock or an existing block gives the text, copy it. Change only the format.
- **Mark unverified values `[INVENTED]`** in the provenance line and say what they are.
- **Innate or spell-like abilities** go in `spells` as strings, or in a trait if they don't fit.

## Checking the result

- The YAML must parse: extract every ```statblock fence and `yaml.safe_load` it; each must be a mapping with `layout` and `name`. The frontmatter must be `statblock: inline`.
- Each number in the source should appear once, as a roller where it's a roll. When converting in place, diff against git: nothing may be lost from the prose, and no number may appear that the old file didn't have.
- Ask the user to open the note in Obsidian preview. Don't claim it renders until they confirm.

## Known gaps

- The plugin's reference pages weren't reachable when this skill was written. The field list comes from a blank template and a working dragon block, so keys outside that list are unverified.
- The `stats` and `saves` formats match the dragon block. If the plugin renders them differently, update this skill.
