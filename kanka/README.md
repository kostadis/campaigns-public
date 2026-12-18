# Kanka Publisher

Scripts for mirroring `campaigns-public` into **one interconnected Kanka world** (all 10 campaigns sharing a unified cast, nested campaign books, cross-campaign `@mentions`, and shared calendars).

## Files

- `kanka-world.yaml` — Campaign list, tag colors, chronological ordering (for posts on shared characters), player rosters, and same-name disambiguations.
- `sync-to-kanka.py` — Syncs Campaign Tags, nested Parent Journals + chapter summaries, unified Players/NPCs (with portrait uploads and per-campaign Posts on recurring figures), and Campaign Hub Notes.
- `sync-calendar-to-kanka.py` — Syncs GM-reviewed Harptos `player_calendar.json` files (from private `kostadis/campaigns`) onto a shared Kanka Calendar of Harptos as Events + multi-day Reminders.

## Setup

Create a Personal Access Token in Kanka (**Profile → API**) and export it (or save it to `~/.config/kanka/token` with `chmod 600`):

```bash
export KANKA_TOKEN="..."
kanka/sync-to-kanka.py --list-campaigns
```

## Usage

```bash
# Preview a sync without writing
kanka/sync-to-kanka.py --campaign-id 443045 --campaigns todq,stormgiants --dry-run

# Full sync of Tyranny of Dragons + Storm Giants (idempotent; safe to resume)
kanka/sync-to-kanka.py --campaign-id 443045 --campaigns todq,stormgiants \
  --scenes-as-post --link-mentions

# Sync with NPC portraits matched by <slug>.{webp,png,jpg}
kanka/sync-to-kanka.py --campaign-id 443045 --campaigns toee \
  --images-dir ../campaigns/toee/notes/art/tokens \
  --scenes-as-post --link-mentions

# Sync a Harptos player_calendar.json onto a shared Kanka Calendar
kanka/sync-calendar-to-kanka.py --campaign-id 443045 --calendar-id 36825 \
  --campaign stormgiants --campaign-title "Storm Giants" \
  --calendar-json ../campaigns/stormgiants/notes/handouts/player_calendar.json
```

## Notes

- **Idempotent & crash-safe:** State is stored outside the repo at `~/.local/state/campaigns-public/kanka-world-<id>.json` and `~/.local/state/campaigns-public/kanka-calendar-<id>.json`, saved after every write so interrupted runs resume cleanly and re-runs skip unchanged files via MD5.
- **Rate limits:** Kanka allows **30 req/min** on Free accounts and **90 req/min** on paid tiers. `sync-to-kanka.py` auto-detects your account’s `rate_limit` from `/profile` unless `--pacing` is specified.
- **Google Drive exclusion:** `kanka/` is listed in `EXCLUDE` in `scripts/sync-to-gdrive.py` so this directory is not mirrored to NotebookLM.
