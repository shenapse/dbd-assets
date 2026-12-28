# Naming rules

The **slug** is the only ID. It is also the file/folder name.

```
slug    := segment | segment "/" segment      # second form only for add-ons and outfits: <parent>/<leaf>
segment := [a-z0-9]+ ( "-" [a-z0-9]+ )*
```

- Source is the English display name: fold accents (NFKD), remove ™ ® ©, replace every other run of
  non-alphanumerics with `-`, lowercase, trim `-`. (`Bonnie's` -> `bonnie-s`, `Matias'` -> `matias`.)
  Implementation: `scripts/lib/slug.py`.
- A slug is **frozen** once created. Renames change `name`, not the slug or the file.
- Slugs are unique per type (killer perks, survivor perks, power add-ons, item add-ons are separate types).
- Add-on identity includes its parent: `the-nurse/pocket-watch` != `the-dark-lord/pocket-watch`. Same for outfits
  (`<character>/<leaf>`).

## Where things live

| Record | Data | Image |
|---|---|---|
| killer portrait | `data/entities/killers.json` | `images/killers/portrait/<slug>.webp` |
| killer icon (512×512) | (same killer slug) | `images/killers/icon/<slug>.webp` |
| killer power | (same killer slug) | `images/powers/<killer>/icon.webp` |
| power add-on `<killer>/<leaf>` | `data/entities/addons-power.json` | `images/powers/<killer>/addons/<leaf>.webp` |
| item | `data/entities/items.json` (variants nested as a field) | none (items have no representative icon) |
| item variant `<item>/<variant>` | `items.json -> variants` | `images/items/<item>/variants/<variant>.webp`; a variant whose slug equals the item slug (flashlight, toolbox, firecracker) is `images/items/<item>/icon.webp` instead |
| item add-on `<item>/<leaf>` | `data/entities/addons-item.json` | `images/items/<item>/addons/<leaf>.webp` |
| killer / survivor perk | `perks-killer.json` / `perks-survivor.json` | `images/perks/{killer,survivor}/<slug>.webp` |
| survivor | `survivors.json` | `images/survivors/portrait/<slug>.webp` |
| offering | `offerings.json` | `images/offerings/<slug>.webp` |
| map (optional icon) | `maps.json` | `images/maps/<slug>.webp` |
| outfit `<character>/<leaf>` | `outfits-killer.json` / `outfits-survivor.json` | none |
| realm (optional artwork) | `realms.json` | `images/realms/<slug>.webp` |
| empty-slot UI art | none (generic UI art, not a record) | `images/ui/empty-slot/<slot>.webp`, slot = `perk`\|`item`\|`addon`\|`offering`; fixed allow-list in `validate.py` |

Square killer icons use the same slugs as the tall portraits. See [killer icon sources](killer-icon-sources.json)
for the source revisions, original filenames, and SHA-256 checksums.

Item variants, item add-ons and offerings use either the WebP path above or an opaque PNG with
the same basename and a rarity background. The manifest lists the exact paths. Historical names
coexist with current ones. For example, `map/map` uses `images/items/map/icon.png`.
See [item and offering sources](item-offering-sources.json)
for the historical records, translations, icon URLs, and checksums.

Each map in `data/entities/maps.json` has a required `realm` field containing a slug from
`data/entities/realms.json`. For example, both Coal Tower variants use `the-macmillan-estate`.
The assignments follow the [realm and map list](https://deadbydaylight.wiki.gg/wiki/World)
and the [10.3.0 patch notes for Hartshorne Mall](https://support.deadbydaylight.com/hc/en-us/articles/55705675383956-10-3-0-Patch-Notes).

Map artwork import sources, dimensions, and SHA-256 checksums are recorded in `docs/map-image-sources.json`.

Character links: every killer and survivor has a `chapter` (slug from `chapters.json`; `base-game` for the launch roster),
and every killer has a `power` (English name). Character perks carry `killer` or `survivor` (parent slug); general perks
have neither. Links, power names and the translations added with them come from the
[DBD Playerstats API](https://dbd.tricky.lol/api) (10.3.2, fetched 2026-12-24), matched by game ID across locales. The API gives no pack for The Nurse or Bill; they are assigned by hand to
`the-last-breath-chapter` and `left-behind`.

Translations: `data/i18n/<lang>/<type>.json`, keyed by the same slugs (`item-variants` keyed `<item>/<variant>`,
`powers` keyed by killer slug).
A translation is a string, or `{"name", "aliases"}` when the record had other **official** names in that language. Those `aliases`
are names the game itself used (`決死の一撃` for `will-to-live`). Community nicknames do not go there.

Aliases/abbreviations: `data/aliases/<type>.json`, keyed by the same slugs:
`{"<slug>": {"aliases": [...], "abbreviations": [...]}}` (either field optional). Any translatable type can have a file; `item-variants`
is keyed `<item>/<variant>`. `abbreviations` are short capitalised tokens without spaces (`DS`, `CoH`); everything else (`Pebble`) is
an `aliases` entry. Only list terms that are widely used and mean one record of that type. Do not list a perk's own `name` or
`renamed_from` names as an alias: they already resolve. A name without its category prefix (`Ruin` for `Hex: Ruin`) is an alias.

Community nicknames in other languages: `data/aliases/<lang>/<type>.json`, in the same format (`デッハ` for `dead-hard`). `<lang>` must
have a `data/i18n/<lang>/` directory.

`validate.py` checks every alias file: keys must be slugs of that type, entries must be non-empty strings, and no alias may collide
(case/space/punctuation-insensitive: lowercase, strip `[\s\-_'.&"]`) with another record's name, former name or alias of the same type
(killer and survivor perks are separate types). Language files are also checked against the English aliases and that language's
translations, and must not repeat a record's own translated names.

## Outfits
Full cosmetic outfits (sets), one record per named set, in `outfits-killer.json` / `outfits-survivor.json`:
```json
"dwight-fairfield/eren-s-uniform": {
  "survivor": "dwight-fairfield", "name": "Eren's Uniform", "collection": "Attack on Titan Collection",
  "rarity": "very-rare", "pieces": {"head": "Vengeful Son", "legs": "Avenger's Pants", "torso": "Scout Pullover"}
}
```
- `killer` | `survivor` (required): parent slug, equal to the slug prefix. `name` (required): English set name.
- `collection` (optional): store/event collection name, verbatim from the source (older ones are ALL CAPS).
- `rarity` (optional): `common` `uncommon` `rare` `very-rare` `ultra-rare` `teachable` `legendary` `special-event`
  `artifact` `limited` `ascended` `visceral`.
- `pieces` (optional): `{slot: piece name}`, slot one of `head` `mask` `hair` `torso` `legs` `body` `weapon`
  `upper-body` `arms` `hands`.
- `variants` (optional, int >= 2): the set exists in that many recolors sharing one name (e.g. default "Dead-End Job");
  piece names are then the shared base name without the colour suffix.
- Loose pieces that belong to no set are not recorded. Curly quotes are normalised to `'`/`"`.
- Source and coverage: `docs/outfit-sources.json`. Outfits have no images.
- Japanese outfit names: `data/i18n/ja/outfits-killer.json` and `outfits-survivor.json`, using the same
  slug-to-string format as other translations. `docs/outfit-ja-sources.json` records source URLs,
  cosmetic ID matches, character-derived default labels, and untranslated slugs. Missing translations
  are omitted; consumers should fall back to the canonical English name. Piece and collection names
  are not translated by these files.

## Renamed perks and items
When BHVR renames a perk, `name` holds the current name and `renamed_from` lists every former one, **oldest first**, as
`{"slug", "name"}` pairs. The old image file is left untouched; `image_slug` points at it:
```json
"will-to-live": {
  "name": "Will to Live",
  "renamed_from": [{"slug": "decisive-strike", "name": "Decisive Strike"}],
  "image_slug": "decisive-strike"
}
```
- The image is `images/perks/<side>/<image_slug>.webp`, or `<slug>.webp` when `image_slug` is absent. Never derive the path
  from `renamed_from`.
- A perk renamed back to an earlier name lists that name too, and its entry's slug equals the record's own slug:
  `"babysitter"` has `renamed_from` `Babysitter` -> `Guardian`, with `image_slug` `guardian`. `surge` has `Surge` -> `Jolt` and no
  `image_slug`, as its file is `surge.webp`.
- The nine Stranger Things perks went through this: renamed in patch 5.3.0 when the license left, restored in 7.3.3
  ([per-perk change logs](https://deadbydaylight.wiki.gg/wiki/Babysitter)).
- `validate.py` errors if a former slug is another live record or is used by two records, if `image_slug` is not a former
  slug, or if two records claim one image.
Items and item variants use the same `renamed_from` list (`firecracker` was `Chinese Firecracker`). They have no `image_slug`,
and `validate.py` only uses their former names in the alias collision check.
Other record types do not support `renamed_from`.

## Scripts
- `scripts/validate.py` — slug format, referential integrity, image <-> record mapping, image dimensions (errors fail; known-gap missing images and images smaller than the per-category minimum warn). Run with `uv run python scripts/validate.py`.
- `scripts/build_index.py` — writes `dist/index/*.json` and `dist/manifest.json` (slug path, size, sha1). Generated, git-ignored.
