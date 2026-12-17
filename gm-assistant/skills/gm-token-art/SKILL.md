---
name: gm-token-art
description: Use when a session prep has "needs art" token rows, when generating or refreshing Roll20 circular VTT tokens for NPCs/monsters/captives, or when organizing campaign art and prompts under notes/art/.
---

# gm-token-art

Creates circular Roll20 VTT tokens for a campaign and enforces the single-location `notes/art/` layout across every campaign. Companion to [gm-map-art](../gm-map-art/SKILL.md) (which owns battle-map mood art in `notes/location_maps/`).

## Canonical Art Layout (every campaign)

Keep all non-map art in one place under `<campaign>/notes/art/`:

| Folder | Contents | Rule |
|---|---|---|
| `notes/art/tokens/` | Roll20 circular VTT tokens (`<slug>.png`) | **Flat — never split by chapter** (`ch63/`, `ch65/`, etc.). Every recurring NPC keeps one permanent path. |
| `notes/art/prompts/` | Token prompt logs (`token_prompts_chNN.md`), NPC image prompts, artist briefs | Record every generation batch here so prompts and visual continuity survive across sessions. |
| `notes/art/cards/` | In-world cards and their generator scripts | Keep generator `.py` beside the rendered `.png`. |
| `notes/location_maps/` | Battle maps (`*_player.png`, `*_gm.png`) and photoreal mood art | **Stay here** — do not move maps into `notes/art/`. |

## Hard Limits

- **Check `notes/art/tokens/` first.** Before marking any NPC `*needs art*` or generating a new image, inspect `notes/art/tokens/` (and check for pre-existing tokens) so recurring characters are never duplicated.
- **No proper names in image prompts.** Image models don't know campaign names and proper nouns only add noise; describe age, ancestry, clothing, livery, lighting, and expression from canon instead.
- **Match existing campaign livery and visual style.** Inspect 1–2 existing tokens in `notes/art/tokens/` before generating a new batch (e.g., guard tabards, top-down marsh captives, painterly brushwork) so the table reads as one cohesive set.
- **Canon only for established details.** Pull visual facts from `notes/statblocks/`, `docs/npcs/`, and reviewed session summaries. Mark invented filler as art direction in the prompt log, never as canon.
- **Keep raw portraits borderless; stamp deterministically.** Prompt for square 1:1 borderless portraits with centered margins (no frame, no text, no watermark), then run `scripts/stamp_token.py` so every token shares the exact `1254 × 1254` circular ring and transparent corners.
- **Never auto-generate unasked.** Only generate art when the GM asks. During `/gm-session-prep`, link existing tokens from `notes/art/tokens/` and mark missing ones `*needs art*`.

## Steps

1. **Audit what is needed.**
   - Read the session prep's **Table setup — tokens and maps** table and list every `*needs art*` row.
   - Check `<campaign>/notes/art/tokens/` for any already-existing tokens that match and link them instead of regenerating.
   - Visually inspect 1–2 existing tokens in `<campaign>/notes/art/tokens/` to anchor brushwork, lighting, and faction livery.
2. **Gather canon visual facts.**
   - Read the stat block (`notes/statblocks/<slug>.md`), relevant scene files, and any prior prompt file in `notes/art/prompts/` for each missing subject.
   - Decide how many distinct variants are needed (e.g., named squad members get individual tokens; unnamed multi-copy foes get distinguishable variants like bald/bearded/scarred so the GM can tell them apart on the VTT).
3. **Generate square 1:1 portraits** using the active harness's image-generation path:
   - **Antigravity:** fan out `image-generator` subagents (Nano Banana) in small parallel batches (~4–6 at a time to avoid burst 429 limits).
   - **Claude Code / Codex:** run `codex exec` with `image_generation` enabled, one prompt per subject.
   - **Shared prompt constraints:** square 1:1 painterly fantasy RPG portrait with visible oil-like brushwork, strong rim lighting, high-contrast silhouette readable at small VTT size, subject centered with clear margin around edges (so circular cropping won't clip horns/weapons/heads), **no border, no circular frame, no text, no watermark**.
4. **Visually inspect every raw output** (read the generated image) for likeness, canon accuracy, clipped heads/weapons, or stray text/borders. Re-roll any defective image before stamping.
5. **Stamp to Roll20 circular PNGs** using the bundled script (matching `1254 × 1254` RGBA, `outer_r=574`, `inner_r=536`, `#282018` 38 px ring, 4× supersampled anti-aliasing, transparent outside):
   ```bash
   python3 gm-assistant/skills/gm-token-art/scripts/stamp_token.py \
       <raw-input.jpg> <campaign>/notes/art/tokens/<slug>.png
   ```
   Or batch-stamp from a JSON/TSV manifest (`--manifest`):
   ```bash
   python3 gm-assistant/skills/gm-token-art/scripts/stamp_token.py \
       --manifest <pairs.tsv> --out-dir <campaign>/notes/art/tokens
   ```
   Visually inspect a sample of the stamped PNGs to verify framing inside the circle.
6. **Record prompts and link in the prep.**
   - Save the batch's prompts and spec to `<campaign>/notes/art/prompts/token_prompts_chNN.md`.
   - Replace every `*needs art*` cell in the prep's Table Setup checklist with relative links `../art/tokens/<slug>.png`.
   - If the campaign uses mneme (`.mneme/corpus.yaml`), add the new prompt `.md` file under `prep.files` and verify with `mneme corpus check <campaign>`.
   - Verify every linked token PNG exists and is `1254 × 1254`.

## Output

- Circular VTT tokens: `<campaign>/notes/art/tokens/<slug>.png` (`1254 × 1254` RGBA PNG, `#282018` circular ring, transparent outside).
- Prompt log: `<campaign>/notes/art/prompts/token_prompts_chNN.md`.
- Updated prep table links: `../art/tokens/<slug>.png` (zero broken links, zero remaining `*needs art*` rows for the generated batch).

## What this skill is NOT for

- Battle maps or photoreal overhead mood art (use `gm-map-art`; those stay in `notes/location_maps/`).
- Writing session prep or stat blocks (use `gm-session-prep` and `gm-statblock`).
