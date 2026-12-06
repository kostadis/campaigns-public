# Monster name sources by species (workspace standard)

**Ruled by the GM on 2026-11-23** during the Out of the Abyss run. These are the defaults for every campaign, so the same species sounds the same everywhere. A campaign may override a row, but only by a GM ruling recorded in that campaign's `docs/background/monsters_name_sources.md`.

## Methods

- **Book color first.** Use a species book (Raging Swan TRIBES, *D100 NPC Lists*, *Monstrous Lair*, a setting book) when it has names. Cite it as `[Book, p. N]`.
- **Direct.** Take names straight from one list and cite it as `[Book, p. N]`.
- **Blend.** A script (not the model) joins the start of a name from list A to the end of a name from list B, and every result cites both. A blend hides a real-world culture, so never use a real-world list unblended for a non-human species.
- **Epithet.** A descriptive one-word name (Ashback, Hollowsilk, Cinderjaw), tagged `[INVENTED]`. Use it for animals, mounts, vermin and constructs.
- **Module pattern.** Copy the module's own naming pattern when it has one, as with the OotA troglodytes (H'slaat, S'slaar).
- **No names.** Ambient creatures go unnamed. They are Phase 3's "NO BOSS — ambient" cases.
- **Accents.** Blends keep the source letters (ž, ī, õ) [GM 2026-11-23]. Redraw a hard-to-say name on the review page; never respell it by hand.
- **Partial lists.** Never draw from a `*.partial.txt` list. If the only complete list is the other gender's, ask the GM.
- **Running short.** If a direct list runs short, stop and ask the GM, who will supply more. Never invent names to fill the gap. Save any list the GM pastes, such as a fantasynamegenerators.com batch, to `monsters_work/` and cite that file.

Every name, whatever its source, goes through the canon clash check (exact matches and one-letter near-misses against the canon chain) and the GM review page.

## Books

All are in rpg-library; find them with `search_books(title_query=...)`.

- **Ennead Games "100 … Names" series:** real-world cultures and fantasy races, each list with a female and a male volume, 3 pp. each.
- *Quick Generator: Goblin Names*, covering goblins and orcs.
- *Demonic True Names, Use Names & Titles*.
- *100 Demon Names*.
- *100 Dark Speech Names*.
- *100 Dark Elf Names*.
- *100 Tinker Gnome Names*.
- *100 Dwarf Location Names*.
- *Quick Generator: Treefolk Names*.
- *Extraordinary Book of Names* (Chenault, 199 pp.), with real-world names by region.
- **Duergar:** *Gracklstugh Revised* (library, DMsGuild) for clans; *TRIBES Anthology III* (Obsidian Citadel lists) for given names.

## Species table

| Species | Source | Method |
|---|---|---|
| Drow | 100 Dark Elf Names (female and male volumes) | Direct. When the list runs short, ask the GM |
| Duergar | Clans from *Gracklstugh Revised*; given names from *TRIBES Anthology III* | Direct. Never invent a clan |
| Deep gnomes (svirfneblin) | Tinker Gnome + Estonian | Blend |
| Bugbears, goblins | Quick Generator: Goblin Names | Generator: `draw_names.py --parts P1 P2 --formats "1-10:12,11-16:21,17-18:11,19-20:22"` (the book's d20 format table) [GM 2026-11-23] |
| Orcs, orogs | Quick Generator: Goblin Names (the book has no separate orc tables; it "can also be used for Orcs") | Generator, as for goblins |
| Gnolls | Dark Speech + Croatian | Blend |
| Minotaurs | Greek + Armenian | Blend |
| Myconids | Quick Generator: Treefolk Names, blended with Finnish | Generator (`--parts T1 T2 --formats "1-15:12,16-18:21,19:112,20:122"`) plus `--b finnish_*` [GM 2026-11-23] |
| Awakened plants (e.g. zurkhwood) | — | Epithet [GM 2026-11-23] |
| Quaggoths | Latvian + Scottish | Blend |
| Galeb duhr | 100 Dwarf Location Names + Welsh | Blend |
| Gargoyles | Dark Speech + Welsh, as a true name; an epithet is also allowed | Blend or epithet |
| Ghouls and other undead of darkness | 100 Dark Speech Names | Direct |
| Demons | Demonic True Names, Use Names & Titles; 100 Demon Names | Direct. The true name stays secret and the use name is used in play |
| Troglodytes | The module's pattern if it has one; otherwise ask the GM | Module pattern |
| Surface humans (cultists, merchants, mercenaries) | Any **European** list (Cornish, Croatian, Danish, Estonian, Finnish, Greek, Irish, Italian, Latvian, Nordic, Old English, Russian, Scottish, Spanish, Swedish, Welsh), pooled; American lists also allowed. The North is European-based, and pooling avoids an English bias [GM 2026-11-23]. A campaign set in another region overrides this row | Direct, unblended, full name |
| Other PC-type races (dwarf, elf, halfling, gnome) | The matching Ennead race list | Direct |
| Driders | 100 Dark Elf Names | Direct [GM 2026-11-23] |
| Ogres | Quick Generator: Goblin Names | Generator, as for goblins [GM 2026-11-23] |
| Beholders, mind flayers | 100 Dark Speech Names | Direct [GM 2026-11-23] |
| Mindless fodder: dretches, manes, violet fungi, gas spores, intellect devourers, fungal otyughs, Zuggtmoy's bridesmaids | — | No names [GM 2026-11-23] |
| Modrons | Designations ("Monodrone 7", "the tridrone") | No names |
| Animals, mounts, vermin | — | Epithet |
| Constructs (animated armor, golems) | — | Epithet, only if a handler would name it; otherwise no names |
| Oozes, ropers, piercers, mephits | — | No names |
| Lizardfolk | *TRIBES Anthology II* (Raging Swan), lizardfolk chapter | Direct. When the list runs short, ask the GM [GM 2026-11-23, Phandalin] |
| Kobolds | Quick Generator: Goblin Names (*Tribes Most Foul* turned out to have no kobold list, only named NPCs) | Generator, as for goblins [GM 2026-11-23, Phandalin] |
| Half-dragons (e.g. half-blue dragon gladiators) | Dark Speech + pooled European lists | Blend [GM 2026-11-23, Phandalin] |
| Assassin vines and other hostile plants | — | No names [GM 2026-11-23, Phandalin] |
| Lycanthropes (wererats, wereboars) | The surface-human row (they are cursed humans) | Direct, unblended, full name [GM 2026-11-23, Phandalin] |
| Sahuagin | Dark Speech + Finnish | Blend [GM 2026-11-23, Phandalin] |
| Yuan-ti | Dark Speech + Spanish | Blend [GM 2026-11-23, Phandalin] |
| Hags | — | Epithet, folk-tale style (Granny Brine) [GM 2026-11-23, Phandalin] |
| Mindless undead (zombies, skeletons of every size, skeletal swarms) | — | No names [GM 2026-11-23, Phandalin] |
| Thinking undead (wights, wraiths, specters, ghasts, sword wraiths, boneclaws) | 100 Dark Speech Names (the ghoul row extended) | Direct [GM 2026-11-23, Phandalin] |
| Elementals and summons (elementals, myrmidons, water weirds, invisible stalkers) | — | No names. **Exception: genies (marid)** take a surface-human (European) name plus a title [GM 2026-11-23, Phandalin] |
| Devils | Demonic True Names, Use Names & Titles | Direct, as demons: true name secret, use name in play [GM 2026-11-23, Phandalin] |
| Star spawn and other aberrations | 100 Dark Speech Names | Direct [GM 2026-11-23, Phandalin] |
| Aarakocra | Nordic + Welsh | Blend [GM 2026-11-23, Phandalin] |
| Harpies | Greek (Ennead) | Direct [GM 2026-11-23, Phandalin] |
| Trolls, rot trolls | Quick Generator: Goblin Names | Generator, as for goblins and ogres [GM 2026-11-23, Phandalin] |
| Wood woads | — | Epithet (the awakened-plant rule) [GM 2026-11-23, Phandalin] |
| Monstrosities (owlbear, manticore, hydra, wyvern, roc, phase spider, carrion crawler, flail snail) and skull fliers | — | Epithet, as animals [GM 2026-11-23, Phandalin] |
| Swarms, will-o'-wisps | — | No names (ambient) [GM 2026-11-23, Phandalin] |

A species not in this table gets a proposed row, and the GM rules on it before any names are drawn. Add the ruled row here.
