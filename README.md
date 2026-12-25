# dbd-assets

Dead by Daylight vocabulary data and icon/art assets.

- `data/` — vocabulary: `entities/` (canonical records, incl. killer/survivor outfits), `i18n/<lang>/`, `aliases/` (community nicknames and abbreviations; other languages in `aliases/<lang>/`)
- `images/` — WebP and PNG masters laid out by slug (see `docs/naming.md`). `images/ui/` holds generic UI art.
- `scripts/` — `validate.py`, `build_index.py`
- `dist/` — generated indexes (records plus translated `names`) + manifest (git-ignored)

Slug is the only ID and doubles as file/folder name. Start with `docs/naming.md`.

## Copyright and asset usage

This unofficial project supports the Dead by Daylight fan community. It is
independent of Behaviour Interactive Inc. and has no affiliation, endorsement,
or sponsorship from the company.

Dead by Daylight artwork, icons, screenshots, logos, and other game content
belong to Behaviour Interactive Inc. or their respective rights holders.
This repository collects materials for reference and non-commercial fan
projects. **The maintainers grant no permission to copy, modify, redistribute,
or commercially use third-party materials.**

Before reusing an asset, check the applicable rights and licenses for your
intended use. Review Behaviour's [Terms of Use](https://www.bhvr.com/terms-of-use/)
and [Fan-Created Content Guidelines](https://www.bhvr.com/fan-created-content/).
Content licensed from other rights holders may require separate permission.

## License

The [MIT License](scripts/LICENSE) covers only the original Python source code
in `scripts/`. It excludes images, data, translations, and generated indexes.
See [NOTICE.md](NOTICE.md) for credits, source records, and third-party terms.

## Rights holder requests

To request a correction or removal, please [open a GitHub issue](https://github.com/shenapse/dbd-assets/issues/new)
with the affected file paths and a description of your concern. Issues are
public, so please omit private information. We will review requests promptly
and correct or remove material as appropriate.
