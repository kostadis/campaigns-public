---
name: gm-arc
description: Track a campaign's arcs across sessions — sandboxes (places the party lives in for several sessions, with factions and an affordance menu), arcs (storylines with a question, possible beats, rulings and what the party has seen), clocks.md and junctions.md under docs/arcs/. Five verbs. `new` drafts an arc or sandbox for GM confirmation. `import` drafts actor moves from a module playbook into a sandbox's moves file, for the GM to rule on every row. `record` writes what a played session's summary shows, as a GM-approved delta. `mine` searches the thread pool for plot ideas the players already planted. `note` stages the GM's post-session thinking (what happened, draft rulings) in a notes file that `record` reads as leads and prep pulls in. Invoke as /gm-arc new <arc-or-sandbox>, /gm-arc import <playbook>, /gm-arc record [session-dir], /gm-arc mine <subject>, /gm-arc note [chapter], or when the user says "make an arc for…", "set up the sandbox for…", "record last session into the arcs", "what threads touch…", "note this for prep", "after the session…". Design and rulings are in gm-assistant/working/arc-tracking/DESIGN.md and DECISIONS.md.
---

# gm-arc

Arcs hold the GM's intent across sessions so that session prep stops rediscovering it. The full design is in `gm-assistant/working/arc-tracking/DESIGN.md`. The rulings behind it, and what was dropped, are in `DECISIONS.md` alongside it. **Read DESIGN.md once per session before using this skill.**

## The two principles this skill exists to enforce

1. ***Arcs drive story; the sandbox is what the players can do to drive story.*** Arcs are the GM's side. Sandboxes are the players' side, as affordances that push arcs.
2. ***Outcomes and hopes are two different things.*** `record` writes **outcomes**: only what the session summary shows. `new`, and the prep deltas, write **hopes**: what the GM intends. **Never write arc text into a grounding doc** (`docs/campaign_state.md`, `world_state.md`, `planning.md`, `party.md`). Never infer that something happened.

## Scope

Run this from inside a campaign directory (`obelisk/`, `Phandalin/`, `out-of-the-abyss/`, `toee/`, `Hillsfar/`, `stormgiants/`). Refuse if you're not in one. Read and write only that campaign. Everything lives in `<campaign>/docs/arcs/`:

```
docs/arcs/
  <arc-slug>.md                  # one per arc
  sandboxes/<place-slug>.md      # one per sandbox
  sandboxes/<place-slug>-tables.md  # the sandbox's roadside tables (row states)
  sandboxes/<place-slug>-moves.md   # the sandbox's actor moves and party choices
  clocks.md                      # small obligations, minor NPCs not yet promoted
  calendar.md                    # the in-fiction date, and days per chapter
  junctions.md                   # where arcs CAN meet
```

All of these are **GM-owned origin files**. Nothing regenerates them. Formats are in `templates.md`, next to this file.

One file lives outside `docs/arcs/`: the **post-session notes**, `notes/session_prep/<yyyymmdd>_post_session.md`, written by `note`. It is staging, not canon (*notes are staging*): nothing in it is an arc fact until prep pulls a draft in.

## Hard rules (every verb)

- **Nothing is written without explicit GM confirmation.** Show a draft or a diff and wait. An unanswered or ambiguous reply is not a confirmation, so re-ask. A delta of more than about a dozen items goes onto one review page in the format of the **Review cards** rule below (the repo CLAUDE.md long-queue rule). It never goes as a serial chat queue.
- **Provenance on every line.** Tag it `[TABLE]` (played or locked; cite `Ch. N / scene`), `[GM yyyy-mm-dd]` (a ruling), `[MODULE §x]`, or `[OVERLAY]` (your invention). Two more tags live **only in a post-session notes file, never in `docs/arcs/`**: `[GM REPORT yyyy-mm-dd, Ch. N unrecorded]` (an event the GM reported before the summary exists; a lead) and `[GM DRAFT yyyy-mm-dd]` (an idea or ruling not yet pulled in). A draft's state is `open`, `pulled <date> → <path>` or `dropped <date>`; a pulled draft lands in its target as `[GM <drafted date>, pulled <date>]`. **You write the tags. The GM never tags anything.** If the GM writes an untagged line, tag it on your next pass.
- **States.**
  - Rulings: `unrevealed` / `revealed Ch. N` / `contradicted Ch. N`.
  - Beats: `pending` / `seen Ch. N` / `dead (why)`.
  - Affordances: `untouched` / `offered Ch. N` / `used Ch. N — outcome` / `dead (why)`.
- **Numbering.** "Ch. N" always means a played session. Write module references as "Module §…".
- **Names.** Resolve every proper noun with `registry_resolve_name` (the canon chain in the repo CLAUDE.md) before writing it. If a name is `not_canon` or `ambiguous`, it goes to the GM. Never pick a spelling yourself.
- **Villain ledgers live in the villain's strategy doc** (`notes/<npc>_strategy.md`, from `gm-strategy-doc`), never in an arc. Arcs link to the strategy doc. If the villain has no strategy doc, **ask the GM** where the ledger goes for now. That is open question Q4 in DECISIONS.md.
- **Evil Overlord.** Any villain beat you draft must pass `gm-assistant/references/evil_overlord_dnd.md`. A villain acts only on facts in its ledger, each with a named source.
- **Thread firewall.** Pool threads are suggestions. None enters an arc unless the GM pulls it in by name.
- **Arcs hold all rulings that touch them**, both world-fact and table-procedure (GM ruling R1c).
- **Moves live only in `<place>-moves.md`; run `python3 $M check` after every write to it**, where `M=<workspace>/gm-assistant/skills/gm-arc/moves.py` (every `python3 $M` call below uses it). Arcs, clocks and strategy docs point at a move with `→ move <id>` and never copy its state.
- **Review cards: every card is a plain question, and Approve and Reject say exactly what happens** (GM, 2026-11-27, after two confusing pages). This applies to every review page or artifact this skill builds (`record`, `import`, `new`, prep deltas). The GM is dyslexic and reads at speed: a card they have to decode gets a reflexive mark, and that destroys the checkpoint.
  - **The headline is a question in plain words, with canonical names**: "Is Fortify Gains finished?", "Should Vragni Moonsmith's dwarves march across the battlefield?". Never a label ("A1 — Fortify Gains: …"), and never a raw id or slug.
  - **Approve states what gets written, in plain words, and where.** Give the file and the after text, or, for a move, the move itself in one or two sentences (who does what, where, when, and the numbers that matter). The headline stays the plain question; those sentences are the Approve wording and the lead of the card body, and the full list of drafted fields (`import` step 9) follows in the body. Never "write the proposed change", "as described" or "as drafted". If the card's meaning depends on a term of art (`pending`, `elsewhere`, `commit ask`), explain it on the card: approving a move **records** that it can happen; it never fires unless the GM rules it at prep.
  - **Reject states what stays, and what else it blocks**: "the beat stays pending, as it is now"; "the breach stays only in the playbook, and the three moves triggered by it can't be written either".
  - **Never repurpose Approve and Reject for a question that isn't yes or no.** When the summary or the module can't settle something (two readings, a slip or new canon, which of two places), use **named picks** on the review page, each saying what gets written. Label one as the recommendation; nothing is preselected.
  - **Long queues use one format.** Over about 12 items go on one review page, never a serial chat queue. Each card is either Approve / Reject / Discuss (a yes/no ruling) or named picks on the review page (a ruling with several answers), and every card has a Discuss option.
  - **Safeguards for named-pick cards.** Every one carries "Keep as is" (or "None of these") and Discuss. A card left unmarked is UNDECIDED: it is re-asked and never defaulted. A Discuss note is talked through before acting. Read-back is in `import` step 10.
  - **Cards that interact say so**: "card X1 may move this", "rejecting this blocks C2".
  - The evidence (the source quote, citations, the raw fields in a fold-out) goes under the question and the two outcomes, never in place of them.
  - **Group cards into sections named by what they change** ("What happened to the planned beats", "The sandbox file"), not by letter codes.
- **Deferred decisions are read back at prep.** Every arc's *Deferred decisions* table needs a **decide by** that a prep can test (a place, a date, a scene, or a named event). `python3 $M deferred` lists the open rows; `gm-session-prep` asks the ones tonight can reach. Close a row by striking it (`~~…~~ ruled <date>`), never by deleting it.
- **Staging stays in prep.** Arcs hold *possible beats* with gates. Which room, which line, which handoff belongs in `notes/session_prep/`.

---

## `/gm-arc new <name>`

Drafts one arc or one sandbox.

1. **Classify, and ask if it's unclear.** A sandbox is a place the party will spend several sessions in, with factions. It has no question. An arc has a question. If what the GM named has no question and is not a multi-session place, it is probably a **clock**. Propose a `clocks.md` row instead.
2. **Read the sources:**
   - the most recent `notes/session_prep/*.md`;
   - any `notes/gm_rulings_*.md`;
   - `docs/campaign_state.md` and `docs/planning.md`;
   - the summaries the arc touches, from `summaries/<session>/session-summary.md`, which is authoritative;
   - linked strategy docs;
   - existing `docs/arcs/` files, so you link to them and don't duplicate them;
   - the module playbooks for the campaign's modules (`~/src/homebrew-private/playbooks/<SOURCE>/*.md`, shared by every campaign), the module source; fall back to `docs/background/` if there are none.
3. **Draft from `templates.md`.** For an arc:
   - Fill **Seen by the party** from the summaries only, with a chapter citation for each entry. If it's empty, say so; that is the payoff flag.
   - Fill **If nobody intervenes** as `[OVERLAY]`, unless the GM has ruled it.
   - Set `driver: players` only when the summaries show the players pushing it on their own initiative.
   - Draft **possible beats** with gates, and with states taken from the summaries.

   For a sandbox:
   - Draft the faction roster (state · want · clock).
   - Draft the **roadside tables** (`<place-slug>-tables.md`, template in `templates.md`): a few short tables of the place's **mundane trivialities**: ordinary life, ordinary life talking about what the party has done (echo rows citing `[TABLE Ch. N]`), and small local stories that may have nothing to do with the main adventure; main-adventure hooks are the exception, marked `[HOOK]`, drawn first from the module, earlier preps and the summaries. Every invented row is an `[OVERLAY]` proposal for the GM.
   - Draft standing rules, **party goals** (players' own words, with a chapter citation), the affordance menu (each entry with the arcs it pushes, and labelled *not exhaustive*), and the arcs running here.
4. **Run `mine <name>`** and list up to 5 pool threads under the draft as *"plot ideas the players already planted"*. They are not part of the file unless the GM pulls them in.
5. **List junctions.** These are people, objects or places this arc shares with existing arcs. Propose any new `junctions.md` rows.
6. **Present the draft and the open decisions.** Wait for the GM to confirm or correct, then write. Update `links:` in any arcs the new one connects to, and show those edits in the same diff.

## `/gm-arc import <playbook>`

Drafts actor moves from one module playbook (`<stem>.md`, with its `.source.json`, found by stem anywhere under `~/src/homebrew-private/playbooks/`, or `$GM_PLAYBOOKS_DIR`) into the sandbox's `<place>-moves.md`. The format is in `templates.md`; the design is `gm-assistant/working/arc-tracking/MOVES-DESIGN.md` (§2, §3, §10). **The model drafts and the GM rules every row. Nothing is written to the moves file until the GM approves.**

1. **Read** the playbook and its `.source.json`, the sandbox file (its stage and roster), the existing `<place>-moves.md`, the arcs, `clocks.md`, and the linked strategy docs.
2. **Draft every field except `elsewhere` and `commit`.** Leave those as `—` and `ask`. They are the GM's: `elsewhere` is ruled when a move comes into the horizon, and `commit` is only ever the GM's act. Draft every move with `state: pending`. A non-pending state is drafted only with a summary citation (`Ch. N / scene`) shown on its card, as `record` requires. Each `default` cites the playbook as `<stem> §<unit>` and every unit must exist in `.source.json`. Use `—` for the GM's own invention. Tag every row `[OVERLAY import <stem>]`.
3. **Assign actors per design §3.** A handoff is a move by whoever causes it (the coalition's breach is Elanil's move; Mother's attack triggers `after:` it). **There are no Parts.** Round-level timing stays in the playbook and in prep.
4. **Write each party fork into `## Party choices`** as `open`, with its source scene. A move that forks declares `outcomes` tokens.
5. **Propose `→ move <id>` links** for the arc beats, clock rows and strategy-doc `## Next Move` / `## Contingencies` entries that are the same event as a move. The text is kept; the state cell points to the move. Pointer links are proposals, approved with the rest.
6. **Resolve every proper noun** with `registry_resolve_name` before writing it (the repo CLAUDE.md name rule). `not_canon` and `ambiguous` names go to the GM; never pick a spelling.
7. **Check the draft without writing it to the campaign.** Write it to the session scratchpad as `<place>-moves.md`, then run `python3 $M coverage <stem> --draft <path>` (playbook steps no move cites, so omissions show) and `python3 $M check --draft <path>`. `--draft` loads that file in place of the same-named file in the campaign (or adds it), and writes nothing. Put the coverage gaps and check errors on the review page.
8. **List every playbook-versus-sandbox conflict found** (the #155 kind: a sandbox rule or overlay that disagrees with a playbook unit). Show both sides with citations. **Never auto-fix either one.**
9. **Present for review.** Render each proposed move as a **sentence card with canonical names, the id small underneath**, never a raw id as the headline. Group by actor. Each card lists **every drafted field** in sentences: what the move does and its aim, where, the trigger in words, the `default` with its citation, what happens with the party present, what it reacts to, its outcomes, what the actor knows (with the ledger rows), and its state. The sentences come first; the raw fields sit in a fold-out under them. Each card has Approve, Reject and Discuss options, written to the **Review cards** rule above: the headline asks whether to add the move, Approve restates the move in plain words and says it is recorded, not fired, and Reject says what stays only in the playbook and which other cards it blocks. Open questions and conflicts are named picks, not Approve/Reject. When there are more than about 12 cards, put them on **one review page**, per the long-queue format in the **Review cards** rule. Show the `coverage` gaps and the conflicts on the same page.
10. **Read the verdicts back.** UNDECIDED is not a verdict: re-ask it. A DISCUSS note is an instruction to talk: state your reading and confirm it before acting. Write exactly what was approved, and name every write as you make it: the move rows in `docs/arcs/sandboxes/<place>-moves.md`, the `## Party choices` rows, and each `→ move <id>` pointer edit to the arcs, `clocks.md` and the strategy docs. Then delete the scratch draft and run `python3 $M check` (no `--draft`).

**Precision check.** Owner, place, trigger and links are scope and ordering decisions. A first draft is the ceiling of what the model can do unaided, so no row is written without the GM ruling on it.

## `/gm-arc record [session-dir]`

Runs after a session's `summaries/<session>/session-summary.md` exists. If no session dir is given, use the newest one past the lowest `as_of` in `docs/arcs/`. **Record writes outcomes only.**

1. **Read** the session summary (authoritative), every active arc, sandbox, `clocks.md`, `calendar.md`, `junctions.md`, and the linked strategy docs.
   - **Also read the session's live notes** (`notes/session_prep/*_live_notes.md`), if there are any, **as leads only.** They are a map of where to look in the summary: what the GM reported, and which in-session suggestions may have been used. **Nothing is recorded from them unless the summary shows it** (GM ruling P1).
   - **Also read the post-session notes' leads** (`notes/session_prep/<yyyymmdd>_post_session.md`, section *What happened (leads)*), **as leads only, under the same rule (P1).** A lead the summary confirms is recorded with its summary citation, never with the `[GM REPORT …]` tag. A lead the summary contradicts or doesn't mention is a flag for the GM (step 3). Leave the file's *Ideas and rulings* drafts alone: they reach the arcs only through prep (`gm-session-prep` step 1a), never through `record`.
2. **Build the delta.** Every entry cites `Ch. N / scene`.
   - **Beats:** pending → `seen Ch. N`, or → `dead (why)` when play removed a gate. A dead beat is never carried forward or re-offered.
   - **Seen by the party:** new on-screen sightings for each arc.
   - **Roadside tables:** propose a state change for every row this session killed or placed (e.g. a faction destroyed, an NPC dead, a mystery answered), with the citation. Never delete a row; strike it. Then propose **one to three new echo rows** from what the party did this session that ordinary people in the sandbox would have seen or heard about (the market talking about what they blew up), each citing `[TABLE Ch. N]`, each a proposal for the GM.
   - **Affordances:** state changes. **Unlisted player actions are appended** to the sandbox menu, not treated as off-plan.
   - **Moves** (when `<place>-moves.md` exists): a move is marked `fired Ch. N [token]` only with a summary citation (`Ch. N / scene`); the token is required when the move forks. Nothing advances by inference. A `committed` move does not fire by being committed: it is the GM's ADVANCE ruling, not a `record` call. When the summary is ambiguous, ask. After writing moves, run `python3 $M check`.
   - **Party choices:** `open` → `made Ch. N`, only when the summary shows the choice, with the source scene.
   - **Clocks touched:** new state, `last touched: Ch. N`.
   - **Calendar** (when `calendar.md` exists): a proposed row for the chapter. Give the days it covered, its end date and how it was dated (`stated` / `counted` / `travel` / `?`), and quote the summary lines the count rests on. Each row also rules where the party ended the chapter, and `**Party at:**` is updated with it, GM-confirmed and cited (`Ch. N / scene`). New routes go in the Travel table. A count is a precision decision: the GM rules it, and an unruled row stays `?`. Give any clock that just got a start day its `Due` date. Recount every check (a line that counts time, like "seventy-three days"), and flag any that no longer holds. Flag any GM-approved date the new row moves. The lessons from Phandalin's backfill are in `templates.md`, under *What the Phandalin calendar taught*.
   - **Rulings:** reveal-state changes (`revealed Ch. N` / `contradicted Ch. N`). A contradicted ruling is flagged to the GM. Never rewrite it to fit.
   - **Villains who gained a source:** a ledger entry for that villain's **strategy doc** (fact · source · Ch. N). Add one only if the summary shows the villain gaining the information.
   - **PC scores** (`docs/tracking/`): moves only on recorded player actions, never on staged scenes.
   - **Party goals:** anything the players said they want, in their words.
   - Bump `as_of` on every arc and sandbox reconciled.
3. **Flags** go at the end, as information for the GM, not as edits:
   - clocks untouched for 2 or more chapters, and arcs untouched for 4 or more;
   - arcs with nothing in *Seen by the party*;
   - PCs with no `driver: players` arc (a target, not a rule; the GM decides);
   - **at most 3 orphan threads**: pool threads resurfacing in this chapter or recently that no arc claims (see `mine`);
   - any [OVERLAY] the session made obsolete;
   - **promotion candidates:** a non-villain whose move now needs a `knows` entry. A non-villain gets a strategy doc when what it does starts to depend on what it knows about the party, which is the moment its move needs `knows`. Being aimed at the party is not enough. The GM decides; never promote (design §8);
   - **moves whose `default` this session contradicted:** the playbook beat a move cites versus what was said or shown at the table. Show both, cite each, and ask. This sits next to the module/sandbox flag below and follows the same rule: **never auto-fix** (GM ruling P2);
   - **anything play contradicts in the module or a sandbox:** a fact said or shown at the table that disagrees with a `[MODULE §x]` or sandbox line (e.g. Snarl given to the hobgoblins when the module puts him with Grol). Show both, cite each, and ask: misinformation in-world, a slip at the table, or new canon? **Never auto-fix it in either direction** (GM ruling P2).
4. **Present the delta and wait** (artifact if more than about 12 items). Each item is a card written to the **Review cards** rule above: "Is Fortify Gains finished?", with Approve giving the file and the exact after text, and Reject saying what stays. Anything the summary can't settle (the module/sandbox and contradicted-default flags, ambiguous attributions) is a named-picks card. Read the verdicts back as in `import` step 10 (UNDECIDED re-asked, Discuss talked through). Then apply exactly what was approved. Record in the arc files that the delta was GM-approved, with the date.

**Precision check.** "Was this beat seen?" and "did this villain gain a source?" are attribution decisions. Never mark one without a summary citation. When the summary is ambiguous, ask.

**What record does NOT do:** it does not advance clocks nobody touched. ADVANCE happens at the next prep, with one GM question per untouched clock (`gm-session-prep`). If the GM runs `record` with no prep planned, list the untouched clocks and offer to ask about them now. Don't assume they ticked.

## `/gm-arc note [chapter]`

Runs after a session, usually before its summary exists, when the GM wants to set down what happened and what they now think, without touching the sandbox. *Why (GM, 2026-12-08): the Ch. 80 rulings were made the night of the session, before the summary existed; written straight into the sandbox they mixed unrecorded events with canon. "i would like all of it to stay as notes that i pull in during prep."*

1. **Find or create the file:** `notes/session_prep/<yyyymmdd>_post_session.md`, dated for the session the notes are about, from the template in `templates.md`. One file per session; never a second one for the same date.
2. **Draft what the GM says into its sections, and nowhere else:**
   - **What happened (leads):** events the GM reports, each tagged `[GM REPORT <yyyy-mm-dd>, Ch. N unrecorded]`. Write what was said, not a reading of it; mark a detail the GM wasn't sure of as open.
   - **Ideas and rulings (drafts):** each idea or ruling is one draft line, `` - **D<n>** · state: `open` · <text> ``, tagged `[GM DRAFT <yyyy-mm-dd>]`, with a **Would go to:** target (a file and section), on the draft's own line or on its `### ` section. Number on from the highest `D<n>` already in the file. A long draft (a stat block) goes in a `<details>` block under its draft line.
   - **Still open:** questions the GM raised but didn't answer.
3. **Resolve every proper noun** through `registry_resolve_name` before writing it, and show any correction with its source (*canon-name chain*).
4. **Show the GM the text to be added and wait** (the every-verb hard rule: nothing is written without explicit GM confirmation). Write only what the GM confirms.
5. Then run `python3 $M drafts`, which must exit 0. Every draft's target names a file, not "the same place".

**What note does NOT do:** it writes nothing outside the notes file: no arc, sandbox, moves file, strategy doc or stat block. A draft is never deleted; prep strikes it with its state (`pulled <date> → <path>` or `dropped <date>`). `record` reads only the leads.

## `/gm-arc mine <subject>`

Read-only. Writes nothing.

1. **Pool source,** in order:
   - `docs/summary_native/<range>/state/notes/*.out.md`: the `## Threads` sections, formatted as `- [OPENED|ADVANCED|RESOLVED] **Title** — text [ch NNN / scene]`. Use the newest range.
   - Otherwise `docs/ensemble/threads.md`.
   - If neither exists, say so and stop.
   - Read through `git show HEAD:<path>` when the checkout is sparse.
2. **Search** for the subject and its registry aliases (`registry_resolve_name`). Group the hits by thread title. The latest status wins. Down-rank RESOLVED threads, and threads untouched for 6 or more chapters, but never drop them.
3. **Output** up to 10 threads, as *"plot ideas the players already planted"*: title · latest status · one line · citations · which arc claims it, if any (by matching against arc `Threads pulled in` and the arc topics). Unclaimed threads that keep resurfacing are the orphan signal.
4. **Stop.** Promotion happens only when the GM pulls a thread in by name, through `new` or a prep delta.

## Relationship to other skills

- **`gm-session-prep`** reads `docs/arcs/` and runs ADVANCE. It seeds its mandatory blocks from arcs, and ends with a proposed arc delta, which goes through the same GM-confirm gate as this skill.
- **`gm-strategy-doc`** owns each villain's ledger, position and next move (no phases). `record` proposes ledger entries to it.
- **`gm-faction-network`** is the right tool for building a sandbox's faction roster in depth.
- **`/grounding-refresh`** is the outcome side. Nothing here feeds it text.
