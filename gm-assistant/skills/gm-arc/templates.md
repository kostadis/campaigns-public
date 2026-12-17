# gm-arc templates

Formats for the files under `<campaign>/docs/arcs/`. Tags and states are defined in `SKILL.md`.

## Arc — `docs/arcs/<slug>.md`

```markdown
---
arc: <slug>
title: <Title>
kind: conflict                      # conflict | mystery
driver: gm                          # gm | players
status: active                      # active | dormant | resolved | abandoned
sandboxes: [<place-slug>]           # several if the arc travels
links: [<other-arc-slug>]
as_of: <N>                          # last Ch. reconciled
villains: [<npc-slug>]              # → notes/<npc>_strategy.md (owns the ledger)
pc_scores: []                       # → docs/tracking/
---

# <Title>

> GM-owned origin file. Hopes, not outcomes; never copied into grounding docs.
> Last GM-approved delta: <yyyy-mm-dd> (<new | record Ch. N | prep>)

## Question and win condition
<one question> [tag]

## If nobody intervenes
- <default trajectory> [OVERLAY | GM date]

## Seen by the party
- <what the table witnessed> [TABLE Ch. N / scene]
<!-- empty = payoff flag -->

## Possible beats
| Beat | Gate (depends_on / not-before) | State | Tag |
|---|---|---|---|
| <beat> | <gate> | pending | [GM date] |

## Clocks
| Clock | State | Last touched | Tag |
|---|---|---|---|

## Mystery ledger            <!-- mysteries only -->
| GM truth | Evidence held | Evidence available | SPENT |
|---|---|---|---|

## Rulings
| Date | Ruling | Reveal state | Source |
|---|---|---|---|

## Deferred decisions
| Decision | Decide by | Raised |
|---|---|---|

## Beats played
- Ch. N / scene — <beat>

## Threads pulled in
- <thread title> — [ch NNN / scene] — pulled by GM <date>
```

## Sandbox — `docs/arcs/sandboxes/<place-slug>.md`

```markdown
---
sandbox: <place-slug>
title: <Place>
status: active                      # active | left | closed
as_of: <N>
arcs: [<arc-slug>]
---

# <Place>

> GM-owned origin file. The players' side: what they can do here.
> Roadside tables: [<Place> tables](<place-slug>-tables.md).

## The stage
<geography, key rooms> [MODULE §x]

## Faction roster
| Faction | Current state | Want | Clock | Tag |
|---|---|---|---|---|

## Standing rules of the place
- <alarm protocol, price ladder, …> [tag]

## Party goals
- "<players' own words>" — <PC> [TABLE Ch. N / scene]

## Affordance menu (not exhaustive — unlisted player actions are expected and get appended)
| Affordance | Pushes arcs | State | Tag |
|---|---|---|---|

## Arcs running here
- [<Title>](../<arc-slug>.md) — <one-line status>
```

## Sandbox moves — `docs/arcs/sandboxes/<place-slug>-moves.md`

One GM-owned origin file per sandbox. `moves.py` reads it and never writes it. Design: `gm-assistant/working/arc-tracking/MOVES-DESIGN.md`.

```markdown
# <Place> — actor moves

## Places

| slug | place | stage |
|---|---|---|
| <place-slug> | <Place name> | <stage row it belongs to> |

## Party choices

| slug | choice | status | source |
|---|---|---|---|
| rescue-solom | The party goes for Solom | open | — |

## Moves

| id | actor | move | aim | where | trigger | default | present | elsewhere | reacts_to | outcomes | knows | commit | state | tag |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| maerimydra.mother.1 | Mother | Mother's force storms the breach | Break the coalition from behind | <place-slug> | day:3 & after:maerimydra.elanil.1=rally | DDEX316A-208-surprise-visit-from-mother §208.1, §208.30 | As the playbook | — | maerimydra.elanil.1 | derro-beaten · rested | grazzt_strategy#L4 | ask | pending | [OVERLAY import DDEX316A-208-surprise-visit-from-mother] |
```

- **id**: `<sandbox>.<actor-slug>.<n>`, unique across the campaign and never reused. **actor** is the canonical name; **move** is one sentence.
- **aim** is required: what the move is really for. **where** is a place slug from `## Places`, or `<sandbox>:<place>` for another sandbox's.
- **trigger**: `day:<N>`, `after:<id>`, `after:<id>=<token>`, `party:<choice-slug>` or `when:<condition>`, joined by ` & `. No Parts.
- **default** is `<playbook-stem> §<unit>[, §<unit>]` or `—` for the GM's own invention. A bare `§<unit>` belongs to the last stem before it in the cell. **present** and **elsewhere** say what happens with the party there or not; `elsewhere` stays `—` until ruled.
- **reacts_to** (move ids, comma-separated), **outcomes** (tokens split by `·`, only on a move that forks; they are this move's own forks, never the token its trigger consumes) and **knows** (`<strategy-stem>#<ledger id>` ledger rows, e.g. `grazzt_strategy#L4`, `velasta_strategy#VL2`) take `—`, `-`, `--` or blank for none.
- **commit** is `ask` or `committed [GM date]`, and only once `present` and `elsewhere` are both ruled. **state**: `pending`, `fired Ch. N [token] — prose`, `fired offscreen Day N [token] — prose [GM date]`, `held [GM date] — why`, `changed [GM date] — why` or `dead (why)`. A fired state on a move that forks carries one of its `outcomes` as `[token]`. `held` and `changed` always carry the `[GM date]` stamp; a `held` move stays live and is asked again whenever its trigger holds.
- Write a literal pipe in a cell as `\|`; an unescaped one shifts the cells and `check` reports the row.
- Strategy docs, arc beats and clocks point here with `→ move <id>` (or `-> move <id>`).

## Sandbox tables — `docs/arcs/sandboxes/<place-slug>-tables.md`

Roadside tables for the sandbox: random colour, sound, ground and non-fight encounters the GM rolls when the pace needs breaking (GM ruling, 2026-11-14).

**What they are for** (GM, 2026-11-14): **the mundane trivialities of the place, so it doesn't feel like a Disneyland ride, and so it has an existence outside the adventurers.** Most rows are ordinary life going on regardless of the party: work, weather, smells, people with their own small problems. **And the mundane intersects with what the party did** (GM, 2026-11-14): the farmers' market is talking about the thing they blew up. The best rows are ordinary people living with the consequences of the party's actions, as they understand them (rumour, half-truth, a price that went up, a road that's closed now).
- **Three kinds of row** (GM, 2026-11-14):
  - *life*: mundane activity that would still be happening without the party.
  - *echo*: ordinary life bent by something the party did, citing the chapter (`[TABLE Ch. N]`).
  - *local*: a small story of the place's own that may have nothing to do with the main adventure (a feud, a courtship, a lost animal, a debt). The party can take it up or walk past it; it goes on either way.
- **Echo rows know only what's public.** A commoner gossips about what they could have seen or heard; the secrecy check applies (GM-only facts never reach a table row).
- **Main-adventure hooks are the exception** and get a `[HOOK]` mark; a table that is mostly hooks is a plot generator, not a place. *Local* stories are not hooks: they are the place having a life. One file per sandbox, linked from the sandbox file's header. Every row carries a state, so a played session or a ruling can kill a row without anyone deleting it.

```markdown
# <Place> — roadside tables

> GM-owned origin file. Linked from [<Place>](<place-slug>.md). Session preps link this file; they never copy it.
> **Rolling:** roll the table's die; a row whose state isn't `live` (or whose `only if` doesn't hold tonight) means roll again.

## T1 — <name> (d<N>)
<when to use it, one line; any scope, e.g. "only when the army marches together">

| d<N> | Row | State | Tag |
|---|---|---|---|
| 1 | <one line of colour> | live | [MODULE §x] / [TABLE Ch. N] / [OVERLAY] |
| 2 | <…> | struck (why) · Ch. N / R<n> | [OVERLAY] |
| 3 | <…> | only if <condition> | [OVERLAY] |
| 4 | <…> | placed (Ch. N, where) | [OVERLAY] |
```

**Row states:** `live` · `struck (why) · <ruling or Ch. N>` · `only if <condition>` · `placed (Ch. N, where)` (taken off the dice and run as a fixed beat).
**Rules:** a struck row is never deleted (the reason is the record). A row's wording changes only through a GM ruling, and the ruling is cited. New rows are `[OVERLAY]` proposals until the GM rules. A whole table can be scoped ("only when …"), so one condition doesn't cost twenty strikes.

## `docs/arcs/clocks.md`

```markdown
# Clocks

| Clock | Sandbox / tag | State | Last touched | Due | Arc | Source |
|---|---|---|---|---|---|---|
```

`Due` is a date from `calendar.md`, in the campaign's System, or `—` when the clock has no date. A clock that counts days ("a week from Ch. 57") gets its date the moment the start day is ruled. Files written before the calendar existed may lack the column; add it when the campaign adopts `calendar.md`.

## `docs/arcs/calendar.md`

The method: use dates the table or the bible already gave, estimate the rest from travel, and say how sure you are. The worked example is `Phandalin/docs/arcs/calendar.md` (2026-10-30), which replaced the hand calendar in `Phandalin/notes/arc_cleanup/campaign_calendar.md`.

```markdown
# Calendar

> GM-owned origin file. Claude proposes each row with the lines it rests on; the GM rules. Unruled rows say `?`.
> System: <Harptos (Forgotten Realms) | Common Year (Greyhawk) | …> [GM yyyy-mm-dd]
> Anchor: <event>, <date> [GM yyyy-mm-dd]
> Backfill: <from Ch. N on | open clocks only | every chapter> [GM yyyy-mm-dd]

**Today (end of Ch. N):** Day <N> = <date> (±N days)

**Party at:** <place slug>

## Chapters

| Ch. | Days | Starts | Ends | How dated | Basis | Source |
|---|---|---|---|---|---|---|
| 59 | 1 | Deadwinter's Eve | Deadwinter's Eve | stated | "around 11am on Deadwinter's Eve" | [TABLE Ch. 59 / scene]; [GM yyyy-mm-dd] |

## Before the campaign

| Event | Date | Why | Source |
|---|---|---|---|

## Travel

| Route | Distance | Terrain | Time |
|---|---|---|---|

## What comes next

| Event | Expected date | Why | Clock |
|---|---|---|---|
```

- **Days** counts every day since the previous row ended, travel and downtime included.
- **How dated**, strongest first. `stated`: the table or the bible gives the date, such as a chapter header (Phandalin's bible stamps `01-02-Tarsakh 1495`, day–tenday–month) or a line like "Deadwinter's Eve". `counted`: days counted from a stated date using time markers in the summary ("the next morning", "three days on the road"). `travel`: estimated from the Travel table. `?`: nothing to go on, so ask. Never let a `travel` estimate quietly become `stated`.
- **Basis** quotes the summary lines the count rests on. "No time markers" is a valid basis, and the GM's ruling is still needed.
- **Travel** carries the distances and paces the estimates use (Phandalin's are road 24 mi/day, forest 15, rough 12). Distances come from the module or the map. When an estimate later meets a stated date, check the table against it.
- **Today** carries a ± range until a stated date pins it. Widen the range as `travel` and `?` rows pile up. `Day <N>` is the campaign day number that `day:<N>` triggers count against.
- **Party at** is a place slug from the sandbox stage (`<sandbox>:<place>` for another sandbox's): where the party ended the latest chapter. It is ruled with each chapter row, and the `due` command compares each move's `where` with it.
- **What comes next** lists dated expectations: a clock's `Due`, an NPC's arrival, a festival. Prep reads it as "in motion".
- **Harptos** (Forgotten Realms): twelve months of 30 days, three tendays each: Hammer, Alturiak, Ches, Tarsakh, Mirtul, Kythorn, Flamerule, Eleasis, Eleint, Marpenoth, Uktar, Nightal. Festival days fall between months and belong to neither: Midwinter (after 30 Hammer; Deadwinter Day in the North), Greengrass (after 30 Tarsakh), Midsummer (after 30 Flamerule), Shieldmeet (after Midsummer, in years divisible by 4), Highharvestide (after 30 Eleint), the Feast of the Moon (after 30 Uktar).
- **Other systems** (ToEE uses Greyhawk's Common Year, e.g. "Planting 15, 579"): write the month list and festival weeks under the System line the first time the file is made, and have the GM confirm them.
- **Before the campaign** dates events the table only counts back to ("absent for exactly seventy-three days", "seven tendays ago").

### What the Phandalin calendar taught (GM rulings, 2026-10-30)

- **When the bible and the summary disagree, ask. Don't pick a winner.** The bible's headers skipped nights the summaries count. The GM ruled the nights count, and the extra days came out of downtime ("Shrink the downtime"). Show both sources and let the GM rule.
- **Bible headers can be rewritten.** Phandalin's were folded once (commit `9c713511c`). If the history shows more than one set, the GM picks the baseline. Write the commit in the file's header.
- **Lines that count time are checks.** An NPC who says "exactly seventy-three days" or "three weeks ago" fixes a gap. List each one, with its source, and recount them after every ruling. Downtime is where the slack goes, so set downtime to make them hold. A check that fails goes to the GM.
- **The table can be wrong too.** A travel time said at the table ("seven days" to Neverwinter) can be a slip. Check it against the Travel table and ask. The GM: "I goofed with the seven days."
- **"Weeks" usually means tendays** in a Harptos game. "Seven weeks" turned out to be seven tendays (70 days), and "since midsummer" was a prep error. Ask before you read either way.
- **Fix the words at the origin, not the calendar.** When a ruling says the prose was wrong, fix the summary and the bible at the origin and regenerate their replicas. The tapes (VTTs) keep what was said.
- **A moved date re-opens its approval.** The GM approves a date, not a count. If a later ruling moves an approved date (a festival, an NPC's conversion), tell the GM the new date.
- **Check month names.** Phandalin had four wrong ones (`Taraksh`, `Tarksh`, `Taraskh` for **Tarsakh**). Check each against the System's month list. Fixing them is a name change, so show each one.
- **Many rows go in one artifact.** Phandalin's backfill was 24 cards: one per span, with a box for the GM's own day count, and the dates and checks recounted live as the GM marked them.
- **Keep the old hand calendar.** Mark it "Superseded by `docs/arcs/calendar.md` (date). Kept as a record." Don't delete it.

## Post-session notes — `notes/session_prep/<yyyymmdd>_post_session.md`

Written by `/gm-arc note`. Staging, not canon: `record` reads the leads only (GM ruling P1); prep pulls drafts in one at a time (`gm-session-prep` step 1a). `python3 $M drafts` lists the open drafts. Worked example: `out-of-the-abyss/notes/session_prep/20261208_post_session.md`.

```markdown
# Post-session notes — Ch. <N>, <yyyy-mm-dd>

> Staging, not canon. *What happened* holds leads only: `/gm-arc record` takes nothing from them
> unless the summary shows it. *Ideas and rulings* holds drafts: each is pulled in during prep
> (written to its target tagged `[GM <date>]`), kept (stays `open`), or dropped (struck). A draft
> is never deleted.

## What happened (leads)
- <event, as the GM reported it> `[GM REPORT <yyyy-mm-dd>, Ch. <N> unrecorded]`

## Ideas and rulings (drafts)

### <topic>
**Would go to:** `<file>`, <section>

- **D1** · state: `open` · <draft text> `[GM DRAFT <yyyy-mm-dd>]`
- **D2** · state: `open` · **Would go to:** `<file>`, <section>. Text: <draft text> `[GM DRAFT <yyyy-mm-dd>]`

<details><summary>D2: <a long draft, e.g. a stat block></summary>

…lines in here are never read as drafts…

</details>

## Still open
- <a question the GM raised but didn't answer>
```

**States:** `open`; `pulled <yyyy-mm-dd> → <path>` (the text was written to its target, tagged `[GM <drafted date>, pulled <date>]`; strike it here); `dropped <yyyy-mm-dd>` (strike it). Anything else is an error `drafts` reports. Ids are unique per file and numbered on from the highest. A `**Would go to:**` line under a `### ` heading, before its first draft, covers every draft under it; a draft's own target overrides it. Every target names a file ("the same place" gets a warning). A `<details>` block directly under a draft line belongs to that draft and is pulled in with it. Draft lines go only under `## Ideas and rulings (drafts)`.

## `docs/arcs/junctions.md`

```markdown
# Junctions — where arcs CAN meet (possibilities, never schedules)

| Junction (person / object / place) | Arcs | How they could collide | Source |
|---|---|---|---|
```
