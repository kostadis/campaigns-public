---
name: gm-treasure
description: Keep a campaign's running treasure tally. Use when the GM says "party gets …", "loot:", "they found …", "add to the treasure", "they spent / sold / split …", "what's in the purse", or /gm-treasure — e.g. "party gets 1,100 cp, 160 sp, 100 ep, five malachites each worth 10 gp, and a wooden pipe adorned with platinum filigree worth 150 gp". Parses the drop into ledger rows, records it with a deterministic script, and prints the new purse.
---

# gm-treasure

A running ledger of everything the party gains and spends. One line from the GM in, one
recorded entry and the new totals out.

## What decision this removes from the GM

None that matters. The model turns the GM's sentence into rows (quantity, coin
denomination, item name, value each). The script does all arithmetic and totals. Every
recorded entry is echoed back row by row, so a misread ("five malachites" as 1) is seen at
once and fixed with an `out` correction entry. Nothing downstream consumes the ledger
automatically.

## Files

`S=<workspace>/gm-assistant/skills/gm-treasure`

- `<campaign>/docs/treasure/ledger.json` — **origin**. Append-only list of entries.
- `<campaign>/docs/treasure/ledger.md` — **replica**, rebuilt by the script on every add. Never hand-edit.

## Workflow

1. **Campaign.** The campaign directory you are in (the one with `config.yaml`). Ask only if unclear.
2. **Chapter.** The latest chapter in `<campaign>/summaries/` unless the GM names one or says
   it's happening now (then the next chapter number). Put it in `chapter`.
3. **Parse the drop into an entry** (shape in `treasure.py`'s docstring):
   - Coins → `{"kind":"coin","denom":"cp|sp|ep|gp|pp","qty":N}`. Words to numbers ("five" → 5,
     "1,100" → 1100).
   - Gems → `gem`; art objects, jewellery, fine goods with a gp value → `art`; mundane goods
     → `item`; magic items → `magic` (add `holder` if the GM says who took it).
   - "five malachites each worth 10 gp" → qty 5, each_gp 10. "a necklace worth 150 gp" → qty 1,
     each_gp 150. "three gems worth 30 gp total" → qty 3, each_gp 10 — say you divided.
   - No value given → leave `each_gp` out. **Never invent a value.** Don't pull values from the
     module either, unless the GM asks you to look one up; then cite it.
   - `source`: where it came from, if the GM said or the current scene makes it obvious
     ("Mormesk's chest, W12"); otherwise "loot". Don't guess a room.
   - Spending, selling, splitting, losing → `"direction":"out"`. A sale is two entries: the item
     out, the coin in.
   - Named items and NPCs follow the root CLAUDE.md canon rule: resolve the name; if it's not canon,
     use the GM's words as the item's name and don't "correct" them.
4. **Record:** write the entry to a scratch file and run
   `python3 $S/treasure.py add <campaign> <entry.json>`. If it refuses, fix the entry and rerun.
5. **Reply** with the script's echo: the rows recorded and the purse now. Keep it short; quote
   any assumption (divided a total, chose a kind) in one line so the GM can overrule it.

**Fixing a wrong label** (source, chapter, note): fix the entry itself with
`python3 $S/treasure.py amend <campaign> <N> source="Mormesk's chest"` (GM ruling 2026-12-21:
a label fix should not leave correction rows in the ledger).

**Fixing a wrong amount or item:** add a correcting entry (`out` the wrong rows with source
"correction to #N", then `in` the right ones), so the purse's history stays traceable.

**Asking about the purse:** `python3 $S/treasure.py show <campaign>`.

**Splits:** when the GM splits the treasure among the party, record the coin that leaves the
shared purse as one `out` entry (source "split among N: …"). Individual characters' coin
lives on their sheets, not here.

Commit only when the GM asks: the ledger is campaign content, so one campaign per commit.
