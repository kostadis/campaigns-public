---
name: gm-wiki-sync
description: Publish newly added or updated campaign summaries, NPC dossiers, calendars, logs, comics, maps, sidekicks, and treasure from kostadis/campaigns into kostadis/campaigns-public, then sync them idempotently to Kanka (Interconnected Realms 443045, ToEE 443487, Hillsfar 443499), World Anvil (Interconnected Realms 028f1709-b199-4d8b-a1c9-fd8a8b295d76), and the live Player Dashboard on HostGator (https://adventures.kostadis.com). Invoke when the user says "push new content to kanka and worldanvil", "sync to kanka and world anvil", "publish updates to wikis", "update adventures.kostadis.com", or "/gm-wiki-sync".
---

# gm-wiki-sync

End-to-end publishing runbook for mirroring new session summaries, updated NPC dossiers, calendar events, and weekly player handouts from `kostadis/campaigns` → `kostadis/campaigns-public` → **Kanka**, **World Anvil**, and the **Player Dashboard** (`https://adventures.kostadis.com`).

## When to invoke

- "I just added more content, push it to Kanka and World Anvil"
- "sync to Kanka and World Anvil"
- "publish the new chapters / NPCs / calendar to the site"
- `/gm-wiki-sync`

## Repositories & Credentials

| Repo / Path | Role |
|---|---|
| `/home/antigravity/kostadis/campaigns` | Source of truth (summaries, `docs/npcs/`, `notes/handouts/player_calendar.json`, `docs/treasure/ledger.json`, `kanka/*.yaml`). |
| `/home/antigravity/campaigns-public` | Public mirror populated by `scripts/sync-from-campaigns.sh` + self-hosted portraits under `portraits/`. |
| `/home/antigravity/kostadis/CampaignGenerator` | Sync & deploy scripts (`kanka/sync-to-kanka.py`, `kanka/sync-calendar-to-kanka.py`, `worldanvil/sync-to-worldanvil.py`, `player-dashboard/build-dashboard.py`, `player-dashboard/deploy-hostgator.py`). |
| `~/.local/state/campaigns-public/` | Local idempotency state JSONs (outside git — **never commit**). |

**Required environment variables** (never print or log secrets):
- `KANKA_API_TOKEN`
- `WORLDANVIL_RAW_APP_KEY`
- `WORLDANVIL_RAW_AUTH_TOKEN`
- `HOSTGATOR_USER` and `HOSTGATOR_PASSWORD` (for FTPS deploy to `adventures.kostadis.com`)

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
  CAMPAIGNS_PUBLIC_DIR=/home/antigravity/campaigns-public \
    /home/antigravity/kostadis/CampaignGenerator/kanka/sync-to-kanka.py \
    --campaign-id 443045 \
    --campaigns todq,stormgiants,Phandalin,out-of-the-abyss \
    --config /home/antigravity/kostadis/campaigns/kanka/kanka-world.yaml
  ```
- **Temple of Elemental Evil (`443487` — `toee`):**
  ```bash
  CAMPAIGNS_PUBLIC_DIR=/home/antigravity/campaigns-public \
    /home/antigravity/kostadis/CampaignGenerator/kanka/sync-to-kanka.py \
    --campaign-id 443487 \
    --campaigns toee \
    --config /home/antigravity/kostadis/campaigns/kanka/kanka-toee.yaml
  ```
- **Hillsfar (`443499` — `Hillsfar`):**
  ```bash
  CAMPAIGNS_PUBLIC_DIR=/home/antigravity/campaigns-public \
    /home/antigravity/kostadis/CampaignGenerator/kanka/sync-to-kanka.py \
    --campaign-id 443499 \
    --campaigns Hillsfar \
    --config /home/antigravity/kostadis/campaigns/kanka/kanka-hillsfar.yaml
  ```

If any campaign's `player_calendar.json` or `docs/arcs/calendar.md` changed, also run `CampaignGenerator/kanka/sync-calendar-to-kanka.py` for that Kanka world. *(Never send a partial `PATCH` to Kanka `/calendars/{id}` — always let `sync-calendar-to-kanka.py` send the full month/weekday/leap-year payload.)*

### 4. Build and deploy Player Dashboard (`https://adventures.kostadis.com`)

Publishes player-safe summaries, quest logs, comic strips (`*comic*.png`), player maps (excluding `*_gm.*` and any map listed in `exclude_maps` or `<campaign>/notes/handouts/dashboard.yaml`), NPC sidekicks, treasure ledgers (`docs/treasure/ledger.json`), and interactive calendars (`player_calendar.html`):

```bash
rm -rf /tmp/player-dashboard-dist
/home/antigravity/kostadis/CampaignGenerator/player-dashboard/build-dashboard.py \
  --campaigns-repo /home/antigravity/kostadis/campaigns \
  --public-repo /home/antigravity/campaigns-public \
  --out /tmp/player-dashboard-dist

/home/antigravity/kostadis/CampaignGenerator/player-dashboard/deploy-hostgator.py \
  --dist /tmp/player-dashboard-dist \
  --host adventures.kostadis.com \
  --protocol ftps \
  --remote-dir /
```

> **Spoiler guardrail:** Before deploying, confirm no newly added `notes/location_maps/*player*.png` is unreleased to players; hold back unreleased maps via `<campaign>/notes/handouts/dashboard.yaml` (`exclude_maps: [...]`) or `CAMPAIGN_META[slug]["exclude_maps"]` in `build-dashboard.py`.

### 5. Commit, PR, and merge `campaigns-public`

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

### 6. Report concisely

Summarize:
- New/updated chapters and NPCs mirrored to `campaigns-public` (with PR link).
- What was created/updated in World Anvil, each touched Kanka world, and `https://adventures.kostadis.com`.
- Any newly added NPCs that still need portraits (if applicable).

## What this skill is NOT for

- Authoring or reviewing session summaries or NPC dossiers (those belong in `kostadis/campaigns` via `gm-session-prep` / `gm-npc-dossier-cleanup`).
- Updating `player_calendar.json` from `docs/arcs/calendar.md` (use `gm-player-calendar` first).
- Generating new NPC portrait art (use `CampaignGenerator/kanka/npc_wave_helper.py` or `gm-token-art`).
