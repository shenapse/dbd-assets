# dbd-assets

Dead by Daylight vocabulary data and icon/art assets.

- `data/` — vocabulary: `entities/` (canonical records, incl. killer/survivor outfits), `i18n/<lang>/`, `aliases/` (killers, maps, killer/survivor perks)
- `images/` — WebP and PNG masters laid out by slug (see `docs/naming.md`). `images/ui/` holds generic UI art.
- `scripts/` — `validate.py`, `build_index.py`
- `dist/` — generated indexes (records plus translated `names`) + manifest (git-ignored)

Slug is the only ID and doubles as file/folder name. Start with `docs/naming.md`.
