---
name: gm-map-art
description: Turn a campaign's player battle map (PNG) into photorealistic overhead mood art with codex-cli image generation. Mood art only — no grid, layout approximate, never for tactical play. Invoke when the user says "photoreal version of the map", "make map art", "render the {location} map", or "/gm-map-art [map-png ...]".
---

# gm-map-art

Makes a photorealistic overhead render of an existing battle map, to show the players what a place looks like. Worked example: `out-of-the-abyss/notes/location_maps/mantol-derith-{west,east}-market_photoreal.png` (PR #877).

## Hard limits (learned, not guessed)

- **Mood art, not a battle map.** Image generation cannot hold a cell-level layout. A grid-aligned attempt (crop the 40×40 block, render, rescale to 70 px/square, overlay grid) drifted 1–3 squares, merged stalls, moved the stream, and turned markers into lamps. The GM ruled it a fail (2026-12-02). **Do not offer grid-aligned renders.** If exact photoreal battle maps are wanted, the textures belong in the map's own drawing script, not in image generation.
- **Player copies only as input.** Feed `*_player.png`, never `*_gm.png`: whatever is in the reference can leak into the art (tokens, hidden NPCs, secret doors).
- **No text in the image.** No grid, legend, labels, compass or names — and therefore no proper nouns to check against canon.

## Steps

1. **Find the map.** Usually `<campaign>/notes/location_maps/<name>_player.png`. Confirm the list with the GM if more than one candidate. Read the location note (`notes/locations/<name>.md`) for materials, lighting and mood words — use only what is player-visible.
2. **Check codex.** `codex --version`; `codex features list | grep image_generation` must say `true`.
3. **Render, in parallel, one codex run per map.** Pass the prompt on **stdin**: `-i` takes several values and swallows a positional prompt.
   ```bash
   cd <campaign>/notes/location_maps
   echo "$PROMPT" | codex exec -s workspace-write --skip-git-repo-check -C "$(pwd)" \
       -i <name>_player.png - > "$SCRATCH/codex-<name>.log" 2>&1 &
   # ...one per map, then: wait
   ```
   Prompt template (fill the bracketed parts from the location note):
   > Use your image generation tool. The attached image is a top-down tabletop battle map of [place], [one-line setting]. Generate a PHOTOREALISTIC overhead (straight-down, orthographic, drone-style) photograph of the same place, preserving the layout as closely as possible: the same footprint, [key features: paths, buildings, water, bridges, exits]. Render [feature → material list]. [Lighting and mood], no people. Do NOT include any grid, text, legend, labels, compass or UI — image only, landscape, as large/high-resolution as available. Save the result as <abs path>/<name>_photoreal.png and report the path. Do not modify any other file.
4. **Look at every output** (Read the PNG) next to its source. Report honestly what matches and what drifted (moved water, merged buildings, features it added). Check that nothing GM-only appeared.
5. **GM decides** whether to keep, re-roll, or drop each one. A re-roll is the same command with a note naming what to fix.
6. **Record and commit** (only when the GM says so): add a "Photoreal mood art (not to scale)" section to the location's map-key note naming the files, the source maps and the limits. One campaign per branch/PR (`<campaign>/...` prefix), per the repo's campaign-isolation rule.

## Output

`<name>_photoreal.png` beside the source map in `notes/location_maps/`. Typical size ~1536×1024, 3 MB. *(Character/monster VTT tokens belong flat in `notes/art/tokens/`, prompts in `notes/art/prompts/`, and cards in `notes/art/cards/` — keep maps in `notes/location_maps/`.)*
