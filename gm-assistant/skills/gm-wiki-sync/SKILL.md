---
name: gm-wiki-sync
description: Publish newly added or updated campaign summaries, NPC dossiers, and calendars from kostadis/campaigns into kostadis/campaigns-public, then sync them idempotently to Kanka (Interconnected Realms 443045, ToEE 443487, Hillsfar 443499) and World Anvil (Interconnected Realms 028f1709-b199-4d8b-a1c9-fd8a8b295d76). Invoke when the user says "push new content to kanka and worldanvil", "sync to kanka and world anvil", "publish updates to wikis", or "/gm-wiki-sync".
---

# gm-wiki-sync

End-to-end publishing runbook for mirroring new session summaries, updated NPC dossiers, and calendar events from `kostadis/campaigns` → `kostadis/campaigns-public` → **Kanka** and **World Anvil**.

## When to invoke

- "I just added more content, push it to Kanka and World Anvil"
- "sync to Kanka and World Anvil"
- "publish the new chapters / NPCs to the wikis"
- `/gm-wiki-sync`

## Repositories & Credentials

| Repo / Path | Role |
|---|---|
| `/home/antigravity/kostadis/campaigns` | Source of truth (summaries, `docs/npcs/`, `notes/handouts/player_calendar.json`, `kanka/*.yaml`). |
| `/home/antigravity/campaigns-public` | Public mirror populated by `scripts/sync-from-campaigns.sh` + self-hosted portraits under `portraits/`. |
| `/home/antigravity/kostadis/CampaignGenerator` | Sync scripts (`kanka/sync-to-kanka.py`, `kanka/sync-calendar-to-kanka.py`, `worldanvil/sync-to-worldanvil.py`). |
| `~/.local/state/campaigns-public/` | Local idempotency state JSONs (outside git — **never commit**). |

**Required environment variables** (never print or log secrets):
- `KANKA_API_TOKEN`
- `WORLDANVIL_RAW_APP_KEY`
- `WORLDANVIL_RAW_AUTH_TOKEN`

> **Invocation rule:** Always execute `CampaignGenerator` sync scripts **directly** (they use `#!/usr/bin/env -S uv run --script` shebangs with inline PEP 723 dependencies) — never via `python3`.

> **Fresh-VM guardrail:** Before syncing in a brand-new VM without `~/.local/state/campaigns-public/*.json`, stop and verify or rebuild state from the APIs first so you never create duplicate entities.

## Steps

### 1. Pull latest `main` and mirror to `campaigns-public`

```bash
git -C /home/antigravity/kostadis/campaigns pull --ff-only origin main
git -C /home/antigravity/kostadis/CampaignGenerator pull --ff-only origin main
git -C /home/antigravity/campaigns-public pull --ff-only origin main

cd /home/antigravity/campaigns-public
./scripts/sync-from-campaigns.sh
git status -s
```

Review the `git status -s` output to see which campaigns have new/modified summaries or NPCs.

- If any newly added NPC shares a name or alias with an NPC in another campaign, check `kostadis/campaigns/kanka/kanka-world.yaml`:
  - Add different individuals with the same name to `disambiguate:`.
  - Add same individuals with different filenames/titles to `merge_into:`.

### 2. Sync to World Anvil (`Interconnected Realms`)

World ID: `028f1709-b199-4d8b-a1c9-fd8a8b295d76` (`https://www.worldanvil.com/w/interconnected-realms-kostadis`).

Always pass **all** interconnected campaigns together so shared NPCs combine their sections rather than overwriting, while unchanged articles and events `[skip]` automatically via content hash:

```bash
/home/antigravity/kostadis/CampaignGenerator/worldanvil/sync-to-worldanvil.py \
  --world-id 028f1709-b199-4d8b-a1c9-fd8a8b295d76 \
  --campaigns todq,stormgiants,out-of-the-abyss,Phandalin,original-group-toee,drow-empire,curse-of-strahd \
  --config /home/antigravity/kostadis/campaigns/kanka/kanka-world.yaml \
  --portrait-base-url https://raw.githubusercontent.com/kostadis/campaigns-public/worldanvil/interconnected-realms/portraits \
  --pacing 0.3
```

Key World Anvil invariants maintained by `sync-to-worldanvil.py`:
- **Chapters:** sequential `position` + zero-padded `Chapter 01`–`Chapter 09` titles, tagged `<Campaign>, chapter`.
- **NPCs:** keyed by frontmatter `subject` + `merge_into:`/`disambiguate:`, organized under `Characters → NPCs → <Campaign>` (plus `Cross-Campaign` for shared NPCs), top-right self-hosted portraits, clickable `@[Ch. N](report:UUID)` mentions.
- **Categories:** ordered chronologically (`Original ToEE` → `Drow Empire` → `Curse of Strahd` → `Tyranny of Dragons` → `Storm Giants` → `Out of the Abyss` → `Phandalin`).
- **Timelines:** Harptos DR (`History of the Interconnected Realms`), Greyhawk CY (`History of Oerth`, including `Original ToEE` 576 CY, `Drow Empire` 595–596 CY, and `Curse of Strahd` anchored in 598 CY), and standalone `Days in Barovia` (`Curse of Strahd` Day 1–28), with 1–4 importance (`1=Personal`, `2=Regional`, `3=National`, `4=Global`) and campaign tags.

### 3. Sync to Kanka

Run only the worlds whose campaigns had changes in Step 1 (or all three if unsure — unchanged entities skip cleanly):

- **Interconnected Realms (`443045` — `todq`, `stormgiants`, `Phandalin`, `out-of-the-abyss`):**
  ```bash
  /home/antigravity/kostadis/CampaignGenerator/kanka/sync-to-kanka.py \
    --campaign-id 443045 \
    --campaigns todq,stormgiants,Phandalin,out-of-the-abyss \
    --config /home/antigravity/kostadis/campaigns/kanka/kanka-world.yaml
  ```
- **Temple of Elemental Evil (`443487` — `toee`):**
  ```bash
  /home/antigravity/kostadis/CampaignGenerator/kanka/sync-to-kanka.py \
    --campaign-id 443487 \
    --campaigns toee \
    --config /home/antigravity/kostadis/campaigns/kanka/kanka-toee.yaml
  ```
- **Hillsfar (`443499` — `Hillsfar`):**
  ```bash
  /home/antigravity/kostadis/CampaignGenerator/kanka/sync-to-kanka.py \
    --campaign-id 443499 \
    --campaigns Hillsfar \
    --config /home/antigravity/kostadis/campaigns/kanka/kanka-hillsfar.yaml
  ```

If any campaign's `player_calendar.json` or `docs/arcs/calendar.md` changed, also run `CampaignGenerator/kanka/sync-calendar-to-kanka.py` for that Kanka world. *(Never send a partial `PATCH` to Kanka `/calendars/{id}` — always let `sync-calendar-to-kanka.py` send the full month/weekday/leap-year payload.)*

### 4. Commit, PR, and merge `campaigns-public`

Follow the feature-branch → PR → merge workflow (never push directly to `main`):

```bash
cd /home/antigravity/campaigns-public
git checkout -b sync/campaigns-$(date +%Y%m%d)
git add -A
git commit -m "Synced from campaigns @ $(git -C /home/antigravity/kostadis/campaigns rev-parse --short HEAD)"
git push -u origin HEAD
gh pr create --base main --title "Sync public summaries and NPCs from campaigns" --body "Mirrors latest summaries and NPC dossiers from kostadis/campaigns."
gh pr merge --merge --delete-branch
git checkout main && git pull origin main
```

> **Portrait URL safety:** Never delete the `worldanvil/interconnected-realms` branch in `campaigns-public` while World Anvil portrait URLs reference it.

### 5. Report concisely

Summarize:
- New/updated chapters and NPCs mirrored to `campaigns-public` (with PR link).
- What was created/updated in World Anvil and each touched Kanka world.
- Any newly added NPCs that still need portraits (if applicable).

## What this skill is NOT for

- Authoring or reviewing session summaries or NPC dossiers (those belong in `kostadis/campaigns` via `gm-session-prep` / `gm-npc-dossier-cleanup`).
- Updating `player_calendar.json` from `docs/arcs/calendar.md` (use `gm-player-calendar` first).
- Generating new NPC portrait art (use `CampaignGenerator/kanka/npc_wave_helper.py` or `gm-token-art`).
