---
name: gm-session-prep
description: Generate a co-GM session prep document for the active campaign in the style of toee/notes/phase3_endgame.md — win condition, default trajectory, branches, scene staging, anticipated player questions. Invoke when the user says "prep the next session", "co-gm me", "help me run the next session", "/gm-session-prep", or asks for help thinking through what happens at the next table. The output is a working doc for the GM to read at the table, not a player-facing handout. This is the foundational co-GM prep skill; other skills (gm-faction-network, gm-strategy-doc, gm-handout, gm-npc-build) are narrower specializations.
---

# gm-session-prep

The co-GM prep workflow that produced `toee/notes/phase3_endgame.md`. The output is a **working doc the GM reads before and during the session** — not narrative prose, not a player handout.

## When to invoke

Trigger phrases:
- "prep the next session"
- "co-gm me"
- "help me prep/run the next session"
- "/gm-session-prep"
- Any "help me think through what happens when [event]"

Refuse politely if the working directory is not inside one of the campaign subdirs (`Phandalin/`, `out-of-the-abyss/`, `Hillsfar/`, `toee/`, or a future sibling). The skill is campaign-scoped — see `campaigns/CLAUDE.md` for the isolation rule.

## Inputs to confirm (one at a time, via AskUserQuestion)

Only ask for things you can't infer. If the user already supplied an answer in the invocation, skip that question.

1. **The beat.** What does the user want this session to *do*? One sentence. ("The party arrives in Kelno's quarters", "the cult attacks the wedding", "the merchant prince tests the party's loyalty.")
2. **Genre/tone.** Political thriller? Dungeon crawl? Heist? Comedy of errors? Horror? This is the single most useful framing the user can give — it determines pacing, NPC density, and which moves to pull from the style sheet. Default if pressed: "whatever fits the current campaign state."
3. **Player level.** Numeric. Affects which threats are existential vs trivial. The user's own recipe was "the players were 15."
4. **Anything else load-bearing the docs won't tell you.** E.g., "one player is missing this week", "we're running short — needs to wrap in 90 minutes", "I want to introduce X NPC."

## Required context (read in this order)

Read from the current campaign's `docs/` and `summaries/`. If a path doesn't exist in this campaign, skip it and note the gap rather than failing.

0. `docs/gm_doctrine.md` — **read first when present.** The campaign's standing GM rulings (how villains, gods, factions and ordinary people behave) and an index of its design docs. Follow the index to any design doc the beat touches. Its rulings override your defaults.
0a. `docs/arcs/` — **read when present.** These are the GM's arc files, owned by `gm-arc`:
    - the sandbox the party is in (`sandboxes/<place>.md`);
    - the sandbox's moves file (`sandboxes/<place>-moves.md`), when it has one: what each actor does next, on what trigger, and whether the GM has committed it. **Moves live only there**; arcs, clocks and strategy docs point at a move with `→ move <id>` and never copy its state;
    - every arc running there, plus any travelling arc tonight touches;
    - `clocks.md`, `calendar.md` and `junctions.md`;
    - the strategy docs those arcs link to. **The strategy doc owns each villain's ledger.**

    Arcs are **hopes**, not outcomes. Seed the prep from them, but verify anything they say *happened* against the summaries. If `docs/arcs/` is missing, see step 0.

    Also read the **post-session notes** (`notes/session_prep/*_post_session.md`, written by `/gm-arc note`), when there are any. Their *What happened* leads are unrecorded reports, not canon: use them to know what the GM said happened, and verify against the summary once it exists. Their drafts are ideas, not rulings, until step 1a pulls them in.
1. `docs/campaign_state.md` — current state of the campaign
2. `docs/world_state.md` — the world's current state (factions, weather, calendar)
3. `docs/party_state.md` or `docs/party.md` — who the PCs are right now
4. `docs/background/` — campaign background lore (read selectively if large; prioritize files matching the beat)
5. The **last two session summaries** under `summaries/YYYYMMDD/` — most recent first. These are the *authoritative* record of what just happened.
6. `docs/npcs/` — selective. Read dossiers for any NPC the user named in the beat, plus their lieutenants.
7. If a `mempalace` is configured (`.mcp.json` lists it), assume the user can also retrieve scene-level detail via search — but don't depend on it.
8. **Every ruling already on file for tonight** (read in full, not scanned; step 1b turns it into a table):
    - every prep in `notes/session_prep/` since the prep for the last played chapter, including follow-up and rulings files, and the scene files under them;
    - each cast NPC's and faction's strategy doc (`notes/*_strategy.md`): its Ruled lines, Open decisions and hidden rows;
    - the sandbox's design folder (e.g. `docs/gauntlgrym/`): NPC cards, asset table, pitches;
    - every player handout and offer card tonight's cast can touch (`notes/handouts/`, `roll20/` if present).

Do **not** read other campaigns' directories. Do **not** invent canon — if a fact isn't in the docs, mark it as a decision the user needs to make.

## Style notes for this output

Co-GM prep docs in this workspace follow a recognizable shape. The user has corrected explicitly: **this is fanfic-narrative GMing, not lit-RPG.** That means:

- **Strategic clarity over mechanical exhaustion.** State the win condition plainly. State the default trajectory if the party does nothing. State the optimal play. Don't drown the GM in stat blocks — they have those elsewhere.
- **Mechanics live in their own file, never in the scene.** Fights bury structure: a scene with stat lines, spell lists and round-by-round tactics hides who wants what and where the scene points (GM, 2026-10-27). A scene with a fight says only what the fight is *for* and how it ends, then links one file per combatant at `notes/statblocks/{npc-slug}.md` (built with `/gm-statblock`, full mode). That file opens with **How to play them** (stance, body, voice, round by round, cuttable lines), then the block, tactics, the tells players can read, and the flaw's blind spot. The prep's "Open alongside" line links it too.
- **Every NPC in the cast has a stat block, fight or no fight** (GM, 2026-10-28). Anyone in THE CAST can end up in a fight, or travel with the party into one. Combatants get full mode; everyone else gets at least quick mode, filed at the same path. *Failure this fixes: at the machine-room session (Phandalin, played 2026-10-28), Bimble came along, and the prep linked no stat block for him because it only built blocks for the planned fight. His quick block existed but was linked from nothing, so the GM had to hunt for it mid-combat ("I thought I had created a stat block").*
- **Every scene has its own file, with the dialogue in it** (GM, 2026-10-28). The prep doc carries a scene's structure and rulings, and a ruling only says what happens: "Bimble works out the machine can be repaired" is not something the GM can say aloud. Each scene gets one file at `notes/session_prep/{prep-stem}/scene-{NN}-{scene-slug}.md`, where `{prep-stem}` is the prep's filename without `.md`. It lists the scene's beats in order, and **every beat an NPC delivers has the line they say**, tagged (`[TABLE]` for canon quotes, `[OVERLAY]` for lines you wrote). Branches that change who delivers a beat (an optional NPC absent, a PC finding it instead) get their own line. Template in step 11. *Failure this fixes: at the same session, Bimble's "oh look, I can fix it" beat got lost. The ruling was in the prep, but nothing gave the GM his words.*
- **Every NPC in the cast has a VTT token before play** (GM, 2026-10-28). The prep ends with a **Table setup** checklist the GM ticks off in Roll20 before the session: one row per cast NPC and companion, with the numbers the token needs taken from the stat block. You can't see Roll20, so you never mark a row done; the GM does. Template in step 12. *Failure this fixes: at the machine-room session (Phandalin, played 2026-10-28), there was no Aletra token when she stepped out of the machine ("I do not have an icon of her"), and Bimble's token hadn't been added to the party, so a player had to ask for it.*
- **Every beat says why, when, what the NPC does and what happens next** (GM, 2026-11-10). A beat is runnable only with four parts. **WHY:** what the beat is for, in one line, so the GM can tell when it has already happened some other way and skip it. **WHEN:** something that happens in play and tells the GM it's time ("the party makes camp after the fight"), never a slot in a schedule ("Night 3"). **DO:** the NPC acts first, with the line. **THEN:** two or three branches covering what players typically do, including "nobody reacts", each with what follows. Never hand a player an open introspective question ("who do you answer to now?"); give them something concrete to react to. A scene's theme goes once at the top of the scene file as "what this is for", in plain words, not as a tag. Keep provenance tags out of the text read at the table; sources go in the knowledge check. For travel or any stretch with many small beats, write a **run sheet**: one page in play order, opening with where the last session stopped. **Roleplay stretches need player prep too** (GM, 2026-11-10). Before a stretch of spotlight scenes (camp nights, downtime, a long journey), write a player handout that explains how it will work. For example: "It's night. Every night one of you gets the spotlight: a companion comes to you, or you go to them. If you don't have a topic, the GM picks." The handout also introduces each NPC the players can talk to (portrait, what the party has seen of them, three or four things to ask or do) and gives one short card per PC with optional hooks. It goes through the secrecy check. The run sheet's camp beats then open with "Do you have a topic?", and the NPC's **DO** is what happens when the answer is no. **Players like to do something** (GM, 2026-11-10: "That is the key insight"). Build a spotlight beat around a **shared activity** with an NPC: survey, tinker, trade, play a game, test something. Give it a roll (a tool, skill or contest) and a concrete result on success and on failure, and let the talk happen while they do it. A conversation opener alone ("ask her about her family") is the weakest kind of beat. Look at what the table engaged with last session (the summary shows which beats had rolls, tools or powers in them) and build the menu from that. *Evidence: in OOTA's Ch. 75 road session, every beat the players engaged with had a check or a power in it: Arcana on the script, a Deception check to throw the guardian's chess game, mapping, Glabbagool tasting the water. The talk-only campfire prompts never ran.* **Every spotlight has a stated payoff** (GM, 2026-11-10). Players will ask "why am I doing this?", so the handout answers it up front with something they can see and use, and the run sheet says when to hand it out. State the success test as well, in one line the GM can judge at the table and the players can read. Ask the GM which payoff and which test to use; never pick them yourself. (OOTA's road chose Heroic Inspiration per scene, earned when the GM can write one new sentence about a person in the session log: a PC reveals something about themselves, draws something out of an NPC, or makes a choice that costs them. No roll, and no penalty for passing.) Make the test concrete: list what counts and what doesn't, with an example of each. "Something real" was too vague for the GM to use (GM, 2026-11-10). *Failure this fixes: the Ch. 75 road prep (out-of-the-abyss, played 2026-11-10) had "Campfire prompts — cycle 1": one "GM asks" question per PC per night, an NPC quip and a theme tag. The GM: "I didn't know how to use it… it wasn't clear what was being attempted."*
- **Rooms live in their own file, never in the scene.** A scene can carry the whole story and still leave the GM with nothing to say when the players walk in (GM, 2026-10-28). Each place a scene happens in gets one file at `notes/locations/{place-slug}.md`, linked from the scene's **Where** line and from the prep's "Open alongside" line. The file belongs to the place, not the session, so later preps link the same file and add to it. **Rooms come after the beats are settled** (GM, 2026-10-28): a room built for a beat that changes is wasted work. Template in step 9.
- **Branches, not rails.** For every choice point, sketch ≥2 paths. The party *will* go off-script; pre-stage the off-script.
- **Antagonists get interiority.** Even one-scene NPCs need a stake, a worry, a small goal. The party may never learn it; the GM needs to know it to play the NPC right.
- **Failure is comedic and material.** If a roll fails, what does the party *lose*? (A bow. A reputation. An ally's trust. Not "you take damage.")
- **In-fiction vs GM-only is explicit.** Mark which information the players can pick up and which is GM-only. Use quoted-block (`>`) for GM-only.
- **Theatrical timing matters.** When to be silent. When to escalate. When to let an NPC interrupt. Call these out as stage directions.
- **Modern register is fine.** Contemporary jokes, management-speak, references — all in bounds. Don't force "thou."
- **The Tenday calendar is real.** Use FR date stamps when relevant. When `docs/arcs/calendar.md` exists, it is the only source for today's date. Never work a date out from prose.
- **Mark provenance on every claim.** The GM must be able to tell, at a glance, what is adventure canon, what is already-played table history, and what you invented. See *The mandatory blocks*, below.
- **Organize by person, not by thing.** At the table the GM thinks "what does Morista give them?", not "where's the spore-ward file?". Every offer, handout and promise hangs off the person it belongs to. See block 4.
- **Nothing at the table needs a search.** If the GM would have to grep a folder or ask an AI mid-session to find something, the prep has failed. One click from the prep doc reaches every handout, card and term the session can touch.
- **No NPC arrives unannounced.** If someone can speak this session, they are in the cast sheet with a reason for being there.
- **Offstage clocks are visible to the GM.** Anything running on its own schedule is listed up front, not buried in a branch.
- **BBEGs pass the Evil Overlord test.** Every villain move must pass `gm-assistant/references/evil_overlord_list.md` (see the workspace `CLAUDE.md`). **A counter the villain knows about violates the rule**: if a party spell, item or trick is known to the villain, the plan already accounts for it. Exceptions only for in-character reasons the GM has ruled.
- **Every NPC knows only what they have a source for** (GM, 2026-11-02). The no-meta-gaming rule (D-rules) covers every speaking NPC, not just villains: a line names a fact only if that NPC saw it, was told it, or could reasonably know it. A handout that reveals something the party hasn't worked out yet carries its trigger ("hand over once the party connects X"). *Failure this fixes: in the Ch. 74 follow-on prep (out-of-the-abyss, 2026-11-02), Bruenor's forge line named the Dust of Mechanus, which he doesn't know about, and the clock card and vault list were set to be handed over before the party connected the dust to the anvil.*
- **Player-facing text passes a secrecy check** (GM, 2026-11-02). Before any player handout, sheet or shared artifact is written, regenerated or shared, check it against the strategy docs' hidden rows, `GM-ONLY` notes in `docs/entity_registry.yaml` and every GM-only tag in the prep, and bring every hit to the GM. *Failure this fixes: the same prep named Yi Lao as SEER on the Roll20 faction sheets and the shared player sheet. Her identity is a state secret: only those who meet her know.*
- **A ruling is written once and propagated** (GM, 2026-11-02). When the GM rules, every file that repeats the ruled thing changes with it (step 8). A ruling that lands in the prep but not on the NPC card is a contradiction the GM will read mid-scene.
- **Every question to the GM is a plain question, and every answer says exactly what happens** (GM, 2026-11-27). This covers chat questions, the ADVANCE page, the pre-flight, Open decisions and every delta, and it is the same rule as gm-arc's **Review cards** rule (`gm-assistant/skills/gm-arc/SKILL.md`). The GM is dyslexic and reads at speed: a question they have to decode gets a reflexive answer, and that destroys the checkpoint.
  - **Ask in plain words, with canonical names**: "Did the cambion rumour spread while the party was at the base?", not "Clock 4: tick?". Never a raw id, slug or letter code as the headline.
  - **Each answer says what gets written, and where**: the file and the after text, or the move's new state in a sentence. Never "apply the proposed change" or "as drafted". Explain terms of art on the card: `held` means "not yet; asked again next time its trigger holds", and committing a move means it will fire on its own and be reported.
  - **Rejecting says what stays, and what else it blocks.**
  - **Most ADVANCE questions aren't yes or no, so give named picks**, each saying what gets written. "Does it fire, and what happens?" becomes, for example, "It fired: <the proposed outcome>" / "Not yet (held)" / "It changed: tell me how". The same goes for a proposed `elsewhere`: "Accept: <the proposed elsewhere>" / "Change it" / "Commit it". Label one as the recommendation; nothing is preselected. Never repurpose Approve and Reject for these. What each pick writes: "It fired" writes `fired …`; "Not yet (held)" writes `held [GM date]`; "It changed" writes `changed [GM date] — why`. For a horizon move, "Accept: <elsewhere>" writes the `elsewhere` with tonight's `[GM date]` stamp, "Change it" writes the GM's new `elsewhere` with the same stamp, and "Commit it" writes `committed [GM date]`; in all three the move stays `pending` and stays in `--asked`. "Keep as is" is the explicit-deferral pick: on a due-now move it is "Not yet (held)" and writes `held [GM date]`; on a horizon move it is "Leave it for later", which writes nothing, puts the move under Open decisions as "deferred by the GM", and leaves it out of `--asked`. An unmarked card is UNDECIDED: re-ask it, and never read it as either pick. Long queues follow gm-arc's Review cards rule (named picks, "Keep as is" and Discuss on every card, unmarked cards re-asked).
  - **Questions that interact say so**: "your answer here decides the chain question below".
  - The evidence (the citation, the summary quote, the move's raw fields in a fold-out) goes under the question and its answers, never in place of them.

## The mandatory blocks (before Scene 1)

**These go at the top of every prep doc, after the rulings and before the first scene.** They exist because of failures at the table, and each block fixes one. Blocks 1–3 are always required. Block 4 is required whenever the party can receive anything (an offer, a gift, a deal, a handout) from more than one NPC this session. Block 5 is required whenever more than three NPCs can speak; it's written after the scenes but sits with the others.

**Counting NPCs:** count everyone who can speak in any branch, including by *Sending*, letter or projection. One NPC in two forms (in person and as a projection) is one card with two rows.

**Prep that already exists:** insert the missing blocks above Scene 1. Don't rewrite the scenes; where a scene restates an NPC, replace the restatement with a link to the NPC's card.

### 1. Provenance legend — and tag accordingly

The GM cannot tell where the module ends, the intended plan begins, and your invention starts. **Fix it with visible tags:**

| Tag | Means | Trust |
|---|---|---|
| `[MODULE §x]` | Adventure text, with a section reference | Canon |
| `[TABLE]` | Already played at the table | Canon |
| `[RULED date]` | A GM ruling, with its date | Canon |
| `[OPEN]` | Not yet decided; listed under Open decisions | **Ask before play** |
| `[OVERLAY]` | **Yours.** Invention, staging, connective tissue, recommendations | **Cuttable — nothing downstream breaks** |

State the tiebreak explicitly: **if an overlay item and a module item disagree, the module wins and the overlay is what you got wrong.**

*Failure this fixes: prep docs blended module canon, campaign state, and invention indistinguishably, so the GM could not tell what was safe to cut or what the adventure actually required.*

### 2. THE CAST — everyone who can walk on this session

A table: **who they are, what they are, why they are here, and the source tag.**

**Include module-supplied support NPCs first** — the allied detachment attached to an objective, the faction contact, the escort. **These are the ones that ambush the GM**, because they arrive automatically without being anybody's plot.

*Failure this fixes: an allied priestess the module attaches to an objective walked into a scene and the GM said "what's she doing there?" — she had been mentioned only in a setup line and an NPC-notes footer.*

### 3. ALREADY IN MOTION — clocks running whether or not the party touches them

A table of everything happening offstage this session on its own schedule, with where each one stands tonight. When `calendar.md` exists, open the block with today's date (and its ± range), and add every row from its *What comes next* table that falls within reach of this session.

**Never restate the previous prep's rows by hand** (design A3): a row comes from a clock, the calendar or a move, as tonight's ADVANCE left it, or it isn't here. *Failure this fixes: a review found 8 of 12 "in motion" rows restated from the prior prep.*

When the sandbox has a moves file (`docs/arcs/sandboxes/<place>-moves.md`), **seed the rows from tonight's `python3 $M due`** (step 1a) as ADVANCE ruled them: every committed move that fired (with how the party hears of it, if they weren't there), every due move the GM ruled, and every horizon move, plus the clocks.

**The rule this enforces:** *if something is going to land on the party later, it should already be visible this session as noise, weather, or a messenger — never introduced at the moment it matters.*

*Failure this fixes: a major NPC was leaving a trail of bodies across the region during a session and the GM did not realise it was happening.*

### 4. WHO HAS WHAT — the person-first index, plus one player sheet

**GM side: a table with one row per person**, in the order they're likely to come up:

| Who | What they offer | For whom | Handout | What they ask | What the party promised |
|---|---|---|---|---|---|

- **Who:** the NPC making the offer, and who actually delivers it if that's someone else (sponsor → operator).
- **For whom:** the whole party, or the one PC it's tied to. Say so when it's one PC.
- **Handout:** a direct link to every card that belongs to this person. **No handout exists without a row here.** A card that isn't linked from a person is a card the GM can't find. PC-kept logs and briefings belong to no NPC: list them on one line, and check each against tonight's offers for contradictions.
- **What the party promised:** left blank for the GM to fill in at the table, in the party's own words. This is the live record. Don't keep a second copy of it anywhere else in the doc.

**Player side: one consolidated sheet** at `notes/handouts/{YYYYMMDD}_{slug}_who_has_what.md` (same date rule as the prep file). **Hand it over when the NPCs are introduced**, not afterwards: the players need the names the moment they hear them.

It opens with **"How this scene works"**: two or three sentences the GM can also read aloud. Who is offering, whether the party picks one or can take several, and when (if ever) the deals will pull against each other. Then:

| Who (faction) | What they care about | Heard yet? | What they give us | How we use it | What we owe them | If we break the deal |
|---|---|---|---|---|---|---|

- **Generate it from the GM table**, dropping the GM-only columns and anything behind the firewall. Never write it independently: two hand-kept copies drift.
- **What they care about:** one line, in the players' terms ("the Gauntlet fears adventurers on a killing spree"). It saves the GM explaining every faction out of character.
- **Heard yet?:** *not yet* / *heard* / *offered* / *agreed*. It answers "have we heard from everybody?"
- **If we break the deal:** the consequence, as the NPC would state it. If the docs don't say, it's a question for the GM before play, never improvised into the sheet. If the consequence is deliberately hidden, write *not told*.
- **Reveals stay off the sheet until they land.** An offer that is itself a twist (a villain's projection bidding for the books) is added when it happens, not before.
- Plain language, one line per cell. It's a lookup, not flavour; the individual cards carry the flavour.
- Link it from the top of the prep doc and from block 4.
- **Send it ahead when you can.** A per-PC briefing sent before the session worked: at Chapter 74 (out-of-the-abyss) Daz's player read the character briefing that morning and said it felt "like slipping on the glove that fits perfect". The player sheet can go out the same way.

Individual handout cards are still `gm-handout`'s job. This block is what ties them to people and gives the players one page instead of twelve.

*Failure this fixes: at the Gauntlgrym negotiation (out-of-the-abyss Chapter 74, played 2026-10-26), twelve offer cards were named by asset rather than by who gave them, and there was no single sheet of who gave the party what. The GM had to search flat files mid-session, an AI lookup was too slow for the table, and the players got confused and frustrated. Tracked in kostadis/campaigns#506.*

### 5. DOES IT HANG TOGETHER — the pre-flight for social sessions

**Required whenever more than three NPCs can speak.** Write it *after* the scenes. Bring it to the GM before play as a short list of questions. **Never answer them yourself.**

**a. The players' goal, in one sentence a player could repeat.** It names a place and the next step, not only a purpose ("go into the Underdark" is not enough; where?). If it only becomes clear after Scene N, say what the players think they're doing before that. If you can't write it from the docs, stop and ask.

**b. One card per speaking NPC, on one screen.** Everything the GM needs to run them, in one place. Every other file links to the card and never restates it: two phrasings in two files is a defect, and it's how a GM misreads an offer mid-scene. Walk-ons may share a card.

| Field | One line each |
|---|---|
| **Role** | ally / gatekeeper / rival / threat / fun. Most aren't threats. "Fun to talk to" is a real role. |
| **Wants tonight** | 12 words max. If files disagree, name the file that wins. *Not stated* is a question for the GM. |
| **Why the PCs bother** | Tied to sentence (a). *Nothing tonight* is an honest answer: then they're colour or a seed. |
| **The ask / the offer** | What they want from the party; what they give. Kept visibly apart. |
| **Hook and its stakes** | How they open (a game, a dish, a note). If it's a game or test, what winning gets the party, and the ask and offer are said *before* it starts. |
| **If they break the deal** | What this NPC does. Feeds the player sheet. *Not told* if it's hidden from the players. |
| **Off-script** | One line covering insulted, robbed, recruited, ignored. Or a link to the branch that already covers it. |
| **Players can see it?** | If a hidden fact makes them look like something else from the player side (a dealer who reads as a trap), say so and pick: play the visible version, or give the players one clue. |

**c. Crowds react too.** One line per group present (a clan, a court, a guild): what it does if the party says or does something touchy.

**d. Needs versus hooks.** List the NPCs the party *needs* tonight to reach sentence (a), and the ones with the most fun hooks. Players go to the best hook first. If those are different NPCs, flag it, and give each needed NPC a way to reach the party (a note, an interruption) or a time budget per conversation.

**e. Pointing check.** List everything that tells the players what to do: the commission, each offer, each gift, any checklist or clock. One line each: does it point at sentence (a)? Anything pulling another way is a GM question with file:line, not a silent fix.

**f. Overlap.** Offers that fill the same need. Merge, cut, or say why both stay.

**g. Player words.** Every term on a player card is defined on a player card.

*Failure this fixes: at the same Chapter 74 session, the transcript shows the GM starting one representative's turn with another's hook, and correcting a misread offer mid-scene. The players asked mid-session whether they had to pick one faction, and what a chess game was for before anyone had offered anything. They spent the evening on the three representatives with the best hooks, who answered nothing they needed that night, and ran out of time before the two they did need. Every "if you break the deal" consequence was improvised. Two reviews of the prep found three representatives' wants written differently across four files.*

---

## Output shape

Use `toee/notes/phase3_endgame.md` for register and `toee/notes/sessions/nulb-knows-now.md` for **structure** — the latter states the intended session order up front in a blockquote, gives "keep this beside you" reference tables before Scene 1, and labels its invented layer explicitly as an overlay. The headings vary by session shape, but the canonical structure is:

```
# {Session title — evocative, not functional}

Co-GM working doc. Not canon yet — staging for {what session}.
Party: {level, names, who is player-run vs GM-run}
Register: {one line — the genre this session is in}

> **Scope:** where the session opens and where it stops. State the intended order and say what NOT to pull forward.

## How to read this doc — provenance legend
{[MODULE §x] / [TABLE] / [RULED date] / [OPEN] / [OVERLAY], and the tiebreak}

## Rulings already on file
{Step 1b. Topic · ruling · date · file:line. Superseded rulings struck through, with what replaced them.}

## THE CAST — everyone who can walk on tonight
{Table: who / what they are / why they are here / tag. Module-supplied support NPCs FIRST.}

## ALREADY IN MOTION — running whether or not the party touches it
{Table: what / where it stands tonight / tag}

## WHO HAS WHAT — by person
{When required (see block 4). Table: who / offers / for whom / handout links / ask / promised (blank).
Link to the player sheet: notes/handouts/{YYYYMMDD}_{slug}_who_has_what.md}

## DOES IT HANG TOGETHER — pre-flight
{When required (see block 5). The players' goal in one sentence; one card per speaking NPC;
crowds; needs vs hooks; pointing check; overlap; player words. Open items are GM questions.}

## The Win Condition (state plainly to yourself)
{One paragraph. What state must obtain for this session to count as "landed"?}

## The Default Trajectory (what happens if the party does nothing)
{Bulleted. The fates of each major NPC/faction if the party is passive.}

## The Clever Play (what the optimal party would do — the GM should know this)
{Numbered. Not because the party must do this, but so the GM knows when to nudge.}

---

## {Scene 1 — name}

### Setup
- Time and place in-fiction.
- Who's present, who's offstage.
- **Where:** [{place}](../locations/{place-slug}.md). Room details live there, not here (step 9).
- **Lines:** [Scene 1 dialogue]({prep-stem}/scene-01-{scene-slug}.md). What each NPC says at each beat lives there (step 11).

### Approach — {sub-area or first beat}
{Prose + dialogue snippets the GM can lift verbatim if the moment lands.}

### Fight — if there is one
- **What it's for:** {one line: what the fight changes in the story, not who wins on HP}.
- **How it ends:** {death, retreat, capture, surrender; and what each one costs}.
- **Stat block and how to play them:** [{NPC}](../statblocks/{npc-slug}.md). No stat lines, spell lists or rounds here.

### Branch — if the party {does X}
{Consequence + how the next scene shifts.}

### Branch — if the party {does Y}
{Consequence + how the next scene shifts.}

### NPC notes
- **{NPC}** — link to their block 5 card. Add only what is new in this scene (a voice tic, a line); never restate their want, ask or offer.

---

## {Scene 2 — name}
...

---

## Anticipated player questions
- **"What about {X}?"** → answer the GM should give, plus what's *not* answered.
- **"Can we just {bypass plan}?"** → the path-of-least-resistance the GM should leave open or close.

## Stage directions (timing/silence cues)
- When the party reads {handout}, leave a beat before reacting.
- If {NPC} is killed, don't fill the silence.
- {Other moments where pacing carries the weight.}

## Table setup — tokens and maps (GM ticks these in Roll20 before play)
{Step 12, pass 2. One row per cast NPC and companion: ☐ / who / token art / AC / HP / init / stat-block link / placement. One row per map.}

## Open decisions (for the user — don't decide for them)
- {Things the canon-and-state docs don't answer that the GM needs to pick before play.}

## Plot ideas the players already planted
- {Pool threads from `/gm-arc mine` touching tonight's cast and places: title · status · citation. Suggestions only, never written into an arc unless the GM pulls one in.}

## Proposed arc delta (GM approves before anything is written to docs/arcs/)
- {New possible beats (with gate), rulings made during this prep (all of them, tagged and given a reveal state), deferred decisions with a "decide by" trigger, new clocks, new affordances, junctions. As a diff, per arc or sandbox file.}
```

## Steps

The prep is built in two passes (GM, 2026-10-28). **Pass 1 is the structure**: what the session is for, the cast, the scenes and their beats, the rulings and the open questions. **Pass 2 is the details**, and starts only after the GM has signed off pass 1.

### Pass 1: the structure

0. **Arcs check.** If the campaign has no `docs/arcs/`, this prep is the campaign's import point (arc-tracking ruling D5). Ask the GM whether to set up the sandbox and arcs first with `/gm-arc new`. If the GM declines, prep without them and say so in the doc. Never create arc files without the GM's confirmation.
1. Read the docs in the order above. Take ~5 minutes of clock time max for items 0–7 — don't try to absorb everything; scan for what matters for this beat. Item 8 (the rulings on file) is the exception: step 1b reads it in full.
1a. **ADVANCE: `/gm-arc record` first, then the date, then one question per untouched clock, then the moves.**
    - **`/gm-arc record` first** (design A2). Before anything else, compare the `as_of:` frontmatter field of every **active** file with the newest summarised chapter (the highest `NNN` among `docs/summaries/NNN-*.md`). Active means an arc in `docs/arcs/*.md` with `status: active` (not `dormant`, `resolved` or `abandoned`), or a sandbox in `docs/arcs/sandboxes/*.md` with `status: active` (not `left` or `closed`); `record` bumps `as_of` only on active files, so the others are skipped, as are files with no `status` (clocks, calendar, junctions, tables, moves). If `summaries/<session>/` holds a chapter that `docs/summaries/` doesn't have yet, say so and point the GM at `scripts/publish_sumamries <campaign>` first; never compare against a `docs/summaries/` you know is behind. If any active `as_of` is lower, **stop: ADVANCE does not run.** Name the stale files and the missing chapters, and offer to run `/gm-arc record` for them first. There is no way round this: ADVANCE asks what moved *since* the last recorded chapter, and on a stale record it would ask about things the summaries already answer. *Failure this fixes: on 2026-11-26 every Hillsfar arc and sandbox was `as_of: 59` with Ch. 60–62 summarised.*
    - **The date** (when `calendar.md` exists). If the latest played chapter has no ruled row, propose one: its days and end date, with the summary lines the count rests on. The GM rules it. Then say how many days have passed since each clock was last touched, and which `Due` dates have arrived or passed.
    - **The clocks.** List every clock (in `clocks.md`, and in the arcs' Clocks sections) whose `last touched` predates the latest played chapter. For each one, ask the GM: "*<clock>* — did it move offscreen since Ch. N? If so, to what?"
    - **The moves** (only when the campaign has `docs/arcs/sandboxes/*-moves.md`; without one, ADVANCE is the date and the clocks, as above). Set `M=<workspace>/gm-assistant/skills/gm-arc/moves.py` once; every moves call in this skill is `python3 $M <cmd>`. Run `python3 $M due` from the campaign directory (it reads *Today* and *Party at* from `calendar.md`; pass `--campaign-dir` from elsewhere). If it exits 2 with `cannot read Today … pass --day`, ask the GM what day it is and rerun with `--day <N>`; never assume a day. Present what it lists in this order (design §6):
      1. **Fired on its own (committed).** Committed moves whose triggers hold. These are **reports, not questions**: the GM committed them ahead of time, so ADVANCE says they fired. Always list them first, under that heading, each with the actor, what happened, whether the party was present or elsewhere, and the GM date it was committed, and each with an **overrule** option. A committed firing **stands unless the GM overrules it**: it is not an unanswered item, but it is still shown in the write-back delta (below) for approval. An overruled firing becomes `changed [GM date] — why`. A committed firing is never silent.
      2. **Due now.** `ask` moves whose triggers hold. One question each: "does it fire, and what happens?" A `held` move is still live: each ADVANCE where its trigger holds, it comes back here marked "held since <date>" and is asked again. A held move comes back here even if it was committed earlier: the later "not yet" wins until the GM re-commits it. When the party is elsewhere, propose the `elsewhere` outcome, drawn from the move's `aim`, for the GM to accept or change.
      3. **The horizon.** Moves that will come due *during* tonight's session. Run `python3 $M due --through <last day tonight could reach> --after <ids of the moves staged tonight, comma-separated>`. For each, the GM rules its `elsewhere` now, or commits it. Write the ruling with tonight's `[GM date]` stamp (the `elsewhere` cell, or `committed [GM date]`); the move stays `pending`, because it hasn't fired, and stays in `--asked`. This is what makes "they travel two days and the attack still happens" true at the table instead of improvised.
      4. **Chains, one step deep.** For each move ruled fired, including every committed firing the GM didn't overrule, run `python3 $M chain <id> --depth 1` and ask about its dependants. Deeper links wait until those fire.
      5. **Possible reactions (no link on file), at most 3.** Actors who would plausibly hear of a fired move but have no `reacts_to` link. They are questions, never writes. An accepted one adds a `reacts_to` link, so next time it's exact.
      6. **Conditions.** Only the `when:` moves you can **cite as met** from the summary, with the citation, plus a count of the rest ("7 other conditions unchanged").
      7. **Party choices.** None are asked here; `record` writes them from the summary.
    - **Deferred decisions** (every campaign with `docs/arcs/`, moves file or not). Run `python3 $M deferred`: it lists every open row of every arc's and sandbox's *Deferred decisions* table (struck rows are closed and skipped). Ask about each row whose **decide by** tonight's session can reach: a place the party may get to, a date inside tonight's horizon, a scene that's staged. Use a plain question with named picks, and include "Not yet" (which writes nothing and leaves the row open). A ruled row is struck in its arc (`~~decision~~ ruled <date>`) and the ruling goes into that arc's Rulings table, in the ADVANCE write-back. Rows tonight can't reach are only counted ("12 other deferred decisions, none due"). Also strike any row the summaries or tonight's rulings have already settled, and show it in the write-back. *Failure this fixes: on 2026-12-01 three settled rows were still open, and two due on the party's arrival in Leilon (Merrygold's stance, what Jerome wants) were missing from the prep, because nothing read the tables back.*
    - **Post-session drafts** (when any `notes/session_prep/*_post_session.md` exists). Run `python3 $M drafts`: it lists every `open` draft, with where it would go. An error (a mistyped state, a duplicate id) is shown to the GM, not worked around. Ask one card per open draft, a plain question with named picks: *Pull it in* (writes the draft's text into its target, retagged `[GM <drafted date>, pulled <tonight's date>]`, together with its `<details>` block when `drafts` marks it `(+ details block)`; then sets the draft's state to `pulled <date> → <path>` and strikes its text); *Keep it for later* (writes nothing; the draft stays `open`); *Drop it* (sets the state to `dropped <date>` and strikes the text; a draft is never deleted); and Discuss. An unmarked card stays `open` and is re-asked next prep, never defaulted. Pulled drafts join the ADVANCE write-back delta (below), shown as a diff of the target file and of the notes file, and are written only once approved. Drafts don't count against the question budget below: they're the GM's own ideas, asked as their own queue, and past about a dozen they go on one review page (the long-queue rule). A draft not asked tonight stays `open` and is listed under Open decisions as "not asked tonight". A draft with no target (`?`), or one `drafts` warns names no file ("the same place"), asks the GM where it goes before it can be pulled in. *Why (GM, 2026-12-08): "i would like all of it to stay as notes that i pull in during prep." The Ch. 80 rulings were made before the summary existed, and writing them straight into the sandbox mixed unrecorded events with canon.*
    - **The budget: about 10 questions on an active night.** Committed reports don't count against it, because they're reports. If the queue runs over, defer horizon items far out in the session first, then the suggested reactions. Deferred items go under Open decisions. Items deferred because the budget ran out were never asked, so they are not in `--asked` and need no stamp; they go under Open decisions as "not asked tonight".
    - **Sentences with names, never raw ids.** Write every item as a sentence with the canonical names of actor and place ("the bandits ambush the mill road on Day 12, while the party is still in town"), with the move id shown small underneath.
    - **You may suggest committing** a move whose `elsewhere` follows plainly from its `aim`. Committing is always the GM's act; never commit one yourself.
    - **A committed move that fired off-screen proposes how the party hears of it**: one echo row through the roadside tables (step 9b), or a named messenger or sign. It's a proposal, ruled like any table row. An approved echo row joins the write-back delta (below) at once; step 9b only renders it.
    - Ask one at a time. If there are more than about 12 items in all, put them on one review page in the long-queue format of gm-arc's **Review cards** rule, with each item written to the plain-question rule above.
    - **Nothing advances without an answer.** An unanswered clock or move stays where it was. A "not yet" from the GM sets a new trigger, or stamps the row `held [GM date]`; write `held` **only when the GM explicitly answered "not yet"**, never to close an unanswered question. An unanswered move is re-asked, not defaulted (an unanswered question is not a decision). The only move that leaves the asked list without a state change is one the GM **explicitly deferred**: it goes under Open decisions, marked "deferred by the GM".
    - **Write back when ADVANCE closes** (design A1). ADVANCE's answers are their **own delta**, written now and not folded into step 8's. Show it as a diff, per file, including the committed firings and approved echo rows: clock states, arc rulings, move states (`fired offscreen Day N [token] — prose [committed GM date]` for a committed firing, `fired …`, `changed [GM date] — why`, `held [GM date]`, new triggers and accepted `reacts_to` links), and **the strategy-doc entries** each answer implies (a villain's refined trigger or new position goes into its strategy doc in the same delta). Write it once the GM approves, and only what was approved, **before drafting the prep doc**. Then, when a moves file exists, run `python3 $M check --asked <the ids of every move asked about tonight, comma-separated> --asked-on <tonight's date, yyyy-mm-dd>`. Leave out only the moves the GM explicitly deferred; an unanswered move stays in the list. It fails if an asked move has neither a state change, a `held` stamp, nor (for a horizon move still `pending`) an `elsewhere` or `committed` stamped with tonight's date; then re-ask that move. A held move that came back tonight must be re-stamped with tonight's date when the GM answers "not yet" again; an old held stamp fails the check, so re-ask it. Never drop the id or stamp it `held` to make the check pass.
    - **The same rule holds for every later ruling** (design A1). Any ruling the GM makes during this prep that touches an arc, a clock, a move or a strategy doc (an Open decision answered, a pre-flight question settled, a sign-off ruling) is written as its own GM-approved delta **at the checkpoint where the GM makes it**, not held for step 8. That delta carries step 8a's propagation for the ruling: every strategy doc (Ruled lines, Open decisions, *not yet heard* lines) and arc file that repeats the ruled thing. When it touches a moves file, run `python3 $M check` after writing. *Failure this fixes: the 11-22 prep refined Graz'zt's trigger in its N14 ruling (an Open decision, OD-12), and his strategy doc was never updated, because the ruling waited for an end-of-prep delta.*
1b. **Rulings sweep, before anything is drafted** (GM, 2026-11-02). Read every source in Required context item 8 and build a **Rulings already on file** table in the prep (topic · ruling · date · file:line). Later rulings supersede earlier ones; say which. **An open decision may be raised only when no ruling covers it**, and each one names what you searched. *Failure this fixes: the Ch. 74 follow-on prep's Pass 1 raised eight open decisions, several already settled in the 10-27 and 10-29 files (the clock's first tick, the Whisper Chain wording, Davra's room and her ask). The GM had to point to the earlier preps, the faction clarifications and the player handouts, one at a time, before they were read.*
1c. **Promises sweep** (GM, 2026-11-02). List everything earlier preps, rulings and handouts promised the players and that hasn't happened yet: rewards, offered items, documents ("the DM will provide a written comparison"), choices to be put to them. Each one gets a scene and who delivers it, or an Open decision. *Failure this fixes: in the same prep the vault items (one per PC, if the party stays two days and spends the dust) had dropped out of the draft until the GM raised them.*
2. Ask the 1-4 inputs the user hasn't supplied, one at a time.
3. **Draft the doc to `notes/session_prep/{YYYYMMDD}_{last_chapter_title}.md`.** Create `notes/session_prep/` if it does not exist — do not fall back to a flat `notes/{slug}.md` just because the directory is missing, and do not name the file after the location or the beat.

   - **`{YYYYMMDD}` is the date the prep is written**, not the date of the session being prepped and not the date of the chapter it follows.
   - **`{last_chapter_title}` is the title of the most recent *played* chapter**, snake-cased, chapter number included — the session this prep picks up from. Take it verbatim from that session's summary heading. If the chapter has no title yet, use `chapter_NN`. A prep written on 2026-09-04 to follow `# Chapter 10 The Wizard of the Old Owl Well` is:

     ```
     notes/session_prep/20260904_chapter_10_the_wizard_of_the_old_owl_well.md
     ```

   **Why the last chapter and not the next one:** the chapter being prepped has no title yet, and it will not have one until it is played and summarised — sessions routinely stop somewhere other than where the prep expected, so a forward-looking name goes stale the moment the dice hit the table. Naming from the played chapter makes the filename a stable, sortable pointer to a document that already exists, and it means the prep and the summary it descends from can be lined up by eye.

   The `# H1` inside the doc is still the evocative session title — the filename is an index, not a headline. If prep gets rewritten before the session runs, overwrite the same file rather than minting a second date.
4. Open with a 2-3 sentence summary of what you understood from the docs so the user can catch you if you misread.
5. Produce the working doc. **Write the mandatory blocks before writing any scene** — building the cast sheet first is also how you catch NPCs you were about to leave unintroduced.
   - **When arcs exist, seed the blocks from them.**
     - ALREADY IN MOTION comes from the clocks and, when a moves file exists, from `python3 $M due` (committed moves fired, due moves, the horizon), with tonight's ADVANCE answers applied (already written, step 1a). Don't restate the previous prep's rows (block 3).
     - THE CAST comes from the sandbox's faction roster.
     - The villain ledger is **linked from** each villain's strategy doc, not re-derived.
     - Possible beats whose gates are open become candidate scenes.
   - **Stage scenes here, never in the arc.** Rooms, lines and handoffs belong to this doc. A possible beat marked `dead` is never staged again.
   - **Respect the payoff rule.** An arc with nothing under *Seen by the party* can't pay off tonight. Plant it on-screen first.
5a. **Mine threads.** Run `/gm-arc mine` for tonight's key NPCs and places, and list the useful hits under *Plot ideas the players already planted*. They are suggestions behind the firewall.
6. **Re-read your own scenes and check every named NPC appears in the cast sheet.** If one doesn't, add it — that is exactly the NPC that will surprise the GM.
6a. **Run the Evil Overlord audit.** For each BBEG beat, check it against `gm-assistant/references/evil_overlord_list.md`, the D&D rules in `gm-assistant/references/evil_overlord_dnd.md` (D1–D19), and the party's sheets: does the party hold a counter the villain knows about? If a beat fails, fix it or list it under Open decisions with the rule number. The list is a guideline and villains aren't prescient: for each BBEG in the session, name their flaw and the blind spot it opens tonight, and list the blind spots in the prep so the GM can recognize, and reward, players who find them. Villains think they are right: for each beat, ask whether the villain would call it correct. If it is the flaw talking, keep it and list it as a blind spot; if it is a plain mistake, fix it (workspace `CLAUDE.md`). A BBEG with no recorded flaw is a question for the GM. Never write "the villain planned for that" unless the plan is written down.
6b. **Run the table-lookup check.** List every handout, card and term sheet the session can touch, including ones written by earlier preps. Each must be linked from a person's row in WHO HAS WHAT, and each row's offer must appear on the player sheet. Fix any orphan. **Then check every card against the rulings** (GM, 2026-11-02): for each term a player card states (price, reward, timing, break-faith consequence, what was already given), compare it with the latest ruling in the step 1b table. Bring each contradiction to the GM with the card line and the ruling side by side; never fix a player card silently. Then write or regenerate the player sheet from the GM table, and run the secrecy check (Style notes) on it. *Failure this fixes: at the 2026-11-02 prep, the departure clock card had the brief's timing backwards, Bruenor's "Given now" listed offers nobody had accepted, the Brief card promised "later briefs" after there was only one, and Morista's note left out her main ask. Every card was linked, so the link check passed.*
6c. **Run the hang-together pre-flight (block 5).** Bring every *not stated*, *nothing tonight*, missing consequence, needs-versus-hooks flag, pointing conflict, overlap and undefined player term to the GM as questions before play. Never fill them in yourself. More than about a dozen: use one review page in the long-queue format of gm-arc's **Review cards** rule. Either way, each one is a plain question whose answers say what gets written (the plain-question rule above).
7. End with **Open decisions** explicitly. Don't decide things the user should decide.
8. **Propose the arc delta** (when `docs/arcs/` exists). Include the rulings made during this prep that touch no arc, clock, move or strategy doc, new possible beats, deferred decisions, and new clocks and affordances. The ADVANCE answers and every ruling that touches an arc, clock, move or strategy doc are not in it: they were already written as their own deltas when the GM made them (step 1a, design A1). Show it as a diff. **Write to `docs/arcs/` only after the GM approves**, and then only what was approved. When a moves file exists, run `python3 $M check` once more after writing.
8a. **Propagate the rulings** (GM, 2026-11-02). For every ruling made in this prep, list each other file that repeats the ruled thing: NPC cards, offer cards (their GM headers too), strategy docs' Open decisions and *not yet heard* lines, the player sheet, and the prep's own status banner. Show one diff per file in the same delta. When scenes or beats are renumbered, update every cross-reference to them. *Failure this fixes: after the 2026-11-02 rulings, the NPC cards still said "Not stated" for five answered questions, seven offer cards pointed at retired beat numbers, and the strategy docs said the break-faith terms were "not yet heard". It took a separate 1x1 pass to catch them.*

### Checkpoint: the GM signs off the structure

Stop here. Bring the GM the doc as it stands: the scenes and their beats, the rulings, Open decisions and the pre-flight questions. **Pass 2 starts only when the GM has ruled on them.** A beat still open stays out of pass 2 until it is settled: detail built on a beat that changes is wasted work, and detail that looks finished hides that the beat underneath it is still open.

### Pass 2: the details (after the GM signs off)

Everything the GM needs at the table, built on the settled structure: rooms, stat blocks, the words each NPC says, and the Roll20 setup.

9. **Build the rooms, once the beats are settled.** Start this only after the GM has ruled on the scenes and Open decisions; if a beat is still open, its room waits. For each place a settled scene happens in: is there a file at `notes/locations/{place-slug}.md`, and is it linked? If not, write it. Look first for what is already canon: the place's reference file (e.g. a district file), earlier preps, the summaries, the module (5etools `get_section`). Tag every detail `[TABLE]`, `[MODULE]` or `[INVENTED]`. **Invented details are proposals:** bring them to the GM, one at a time or in the review artifact if there are more than about a dozen, and change a tag only after the GM rules. The file has these sections, in this order:
   - **What they see first.** Two or three short sentences the GM can read aloud.
   - **Size, light, sound, smell.** One line each.
   - **Ways in and out.** Every door, window, hatch and stair, and where it leads.
   - **What's in the room.** A numbered list. Each item says what it is, where it is, and what a PC can do with it (climb, hide behind, break, read, use).
   - **Who is where.** Where each NPC stands or waits when the scene opens.
   - **If it turns into a fight.** Cover, height, hazards, chokepoints. Terrain only; combatants stay in `notes/statblocks/`. **Ask the GM for the room's size and grid** (e.g. 120 × 60 ft at 5-ft squares) rather than inventing it, then offer a battle map: a player copy with no labels and a GM copy keyed to the numbered items, with the layout tagged `[INVENTED]` for the GM to rule on. Maps and the scripts that draw them go in `notes/location_maps/`, outside the corpus dirs, so the search index never mines them (GM, 2026-11-02).
     - **Size every player map for the VTT: 70 px per 5-ft square** (Roll20's default), with the grid starting at the image's top-left corner. Make every edge a whole number of squares, so the image drops onto the page and lines up. In the report, state the image's size in pixels and in squares (e.g. "1960 × 2170 px = 28 × 31 squares"). If a map can't be made at 70 px, **tell the GM the pixel size of a square** instead of leaving them to measure it (GM, 2026-11-11).
     - **Draw both copies from one script**, with a `--player` flag that leaves out everything the party can't see: trigger radii, DCs and damage, NPC names, internal room names, and GM notes. Check that the GM copy still renders byte-for-byte identical after you change the script.
     - **A player copy may be split by floor or area**, so parts can be revealed as the party reaches them (e.g. the basement handed over at the stair). Each part follows the same 70-px rules.
   - **Hidden (GM-only).** What a search finds, and where.
   - **Sources.** Where each `[TABLE]` and `[MODULE]` detail comes from.

9a. **City colour, for any scene in a settlement** (GM, 2026-11-02). Write `notes/locations/{place}-colour.md`: numbered sights, people and rumours the GM can drop between scenes or roll for, so the place feels lived in. Draw first on canon (the module, summaries, earlier preps), tag every entry, and give rumours a truth tag (true / partial / false, GM-only). Link it from each scene's **Between scenes** line. Invented entries go to the GM for review with the rest of pass 2.
9b. **Roadside pass, for the sandbox** (GM, 2026-11-14). The tables hold the place's mundane trivialities, so it doesn't feel like a Disneyland ride and has an existence outside the adventurers; the mundane should intersect with what the party did (the farmers' market is talking about the thing they blew up), and the place should have small stories of its own that may have nothing to do with the main adventure. Keep that balance when fixing rows: a fix stays ordinary, not a hook. If the table has no echo of the last session's deeds, propose one or two (public knowledge only; secrecy check). When the party is in a sandbox, the prep links its roadside tables (`docs/arcs/sandboxes/<place>-tables.md`) from the flex block or Between-scenes line; it never copies them. Check every `live` and `only if` row against the step 1b rulings table and tonight's scope (where the party is, who is with them, what must not be revealed yet). Bring each row that no longer fits to the GM with the ruling or fact it conflicts with, and the options: **strike** (with the reason), **fix** (show the new wording), **place** (take it off the dice and run it as a fixed beat), or **keep**. Scope a whole table with one ruling when one condition kills most of it. Write only what the GM rules, citing the ruling. If the sandbox has no tables file, offer to draft one; don't build it unasked. *Failure this fixes: the Hillsfar Ch. 26 prep (2026-11-14) inherited the 08-30 prep's six roadside tables as "filler", and they were unusable: rows still had the Nerevenans, destroyed in Ch. 25, and others leaked outcomes not yet rolled. Cleaning them took a per-row pass; kept per session, the same pass would have to be done again next time.*
10. **Build the stat blocks (mechanics check).** For **every NPC in THE CAST**, not only the ones in a planned fight: is there a stat-block file at `notes/statblocks/{npc-slug}.md`, and is it linked from the prep's "Open alongside" line? If not, build it with `/gm-statblock`, asking its questions one at a time: full mode for anyone in a planned fight, at least quick mode for everyone else. For each fight, the combatants' files must open with How to play them. Then strip any stat lines, spell lists or round-by-round tactics left in the scene, and move them into those files.
11. **Write the scene files, and run the dialogue check.** For each scene, write `notes/session_prep/{prep-stem}/scene-{NN}-{scene-slug}.md` and link it from the scene's **Lines** entry. Then walk every ruling and beat in the scene: if an NPC delivers it, the scene file must have the words. A ruling with no line is the failure this step exists for. Read the NPC's voice file or strategy-doc voice samples before writing; reuse a canon quote where one fits, and tag everything you write `[OVERLAY]`. The file has these sections, in this order:
   - **Who's in it.** Each speaking NPC, linked to their block 5 card (or cast row) and their stat block.
   - **What this scene is for.** Two or three plain sentences at the top: what the GM is trying to achieve. No tags.
   - **Beats, in order.** One numbered entry per beat, in the four parts from the Style notes: **WHY** (one line), **WHEN** (the trigger in play), **DO** (who acts first, and **the line**, quoted, ready to read aloud), **THEN** (two or three branches, including "nobody reacts", each with what follows). Add a second line when the beat lands differently with a different listener (e.g. Valphine).
   - **If {NPC} isn't there.** For each optional NPC, who delivers their beats instead, and that person's line.
   - **Lines for likely questions.** What the NPC says when the party asks the obvious thing. Point to the prep's Anticipated questions for the ruling; only the words go here.
   - **Never says.** From the voice file or strategy doc.

   Then run the **knowledge check** (Style notes): for every line, does this NPC have a source for each fact in it? For every handout a beat hands over, is its trigger written? Rewrite or flag any line that fails.
11a. **Build the Social AI & relationship tracker for social scenes (default)** (GM, 2026-12-20). For every scene that is a negotiation, interrogation, stand-off, or multi-NPC social encounter, write `notes/session_prep/{prep-stem}/scene-{NN}-social-tracker.md` by default and link it from the scene's **Lines** entry (so `gm-prep-view` folds it right under the scene). Built on `/gm-social-encounter` (`~/src/mytools/flexai-social/RULES.md`):
   - **5-step relationship ladder (FlexAI Social Roles):** `[1] Opponent` ⇄ `[2] Bystander` ⇄ `[3] Acquaintance` ⇄ `[4] Asset` ⇄ `[5] Ally`.
   - **Live cast tracker table:** one row per speaking NPC (plus any crowd group), with Role × Size × Context, starting state, blank `Now` column for mid-session tracking, concrete **+1 step (Up)** and **−1 step (Down)** triggers, and breaking point / won't-budge line (including any active tell or lie/truth field).
   - **6-choice PC action cheatsheet** (`Diplomacy`, `Intimidate`, `Sense Motive`, `Mislead`, `Gather Info`, `Subject Info`): call the live `flexai-social` API (`localhost:5105`) when running; when cold, supply level-appropriate baseline estimates clearly flagged as simulated (with the exact start command `cd ~/src/mytools/flexai-social && python3 app.py`) plus a **d12 NPC-turn / result fallback table**.
   - **Session log block** at the bottom for opening states, key truths/lies spoken, and stickies carried forward.
12. **Write the Table setup checklist**, as the prep's last section before Open decisions. One row per NPC in THE CAST, plus companions who travel with the party (an optional NPC the party may bring, a mount, a familiar):

    | ☐ | Who | Token art | AC | HP | Init | Link | Placement |
    |---|---|---|---|---|---|---|---|

    - **AC, HP, Init** come from the stat block in `notes/statblocks/`, so they match it. A blank here means step 10 isn't finished.
    - **Link** is the stat-block file, so the numbers are one click away at the table.
    - **Placement**: *on the party page* (companions and anyone who may tag along), *on the map at {spot}*, or *GM layer until they arrive* (anyone who enters mid-scene, like a villain through a door or a machine).
    - **Token art**: always check `notes/art/tokens/` first — tokens live **flat** at `notes/art/tokens/<slug>.png` (never split into per-chapter subdirectories like `ch63/` or `ch65/`), so recurring NPCs keep one permanent path across sessions. Link existing tokens from `notes/art/tokens/<slug>.png`; otherwise write *needs art*. Never generate or pick art yourself unless the GM asks (when asked, use `gm-token-art`). Prompts and artist briefs live in `notes/art/prompts/`; card art in `notes/art/cards/`; battle maps stay in `notes/location_maps/`.
    - Add one row per map: the location file and whether the map is built.
    - Leave the ☐ column empty. Only the GM ticks it.
13. **Update the players' calendar** (when `docs/arcs/calendar.md` exists). If step 1a ruled a new chapter row, or moved *Today*, run `/gm-player-calendar` to add the new events to the players' page (`notes/handouts/player_calendar.json`) and republish it to the same link. Its own GM review applies: the event wording is a proposal until the GM rules. If the campaign has no players' calendar yet, ask the GM whether they want one; don't build it unasked. Add a row to the Table setup checklist: *players' calendar updated to Ch. N* (☐ left for the GM).
14. **Corpus check before committing** (GM, 2026-11-02). If the prep created a new folder (e.g. `notes/locations/`, `roll20/`), run the `/corpus-gaps` scan so the new documents become searchable, and generated files (HTML copies, images, scripts) are kept out of the declared dirs instead of being moved later. Membership is the GM's ruling, through that skill.

## What this skill is NOT for

- Writing individual player handouts (use `gm-handout`). The one exception is the consolidated WHO HAS WHAT sheet, which this skill generates from block 4.
- Building a faction operational map (use `gm-faction-network`)
- Per-NPC strategic dossier (use `gm-strategy-doc`)
- Designing a single NPC (use `gm-npc-build`)
- Mid-session improv (use `gm-improv`)
- Writing up what happened *after* the session (that's CampaignGenerator's job, not this skill)
- Recording a played session into the arcs (use `/gm-arc record`, once the summary exists)
