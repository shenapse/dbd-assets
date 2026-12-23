#!/usr/bin/env python3
"""Generate dist/index/*.json (entities merged with names) and dist/manifest.json (slug -> path, size, sha1)."""
import hashlib, json, os, sys, glob
sys.path.insert(0, os.path.dirname(__file__))
from lib.paths import ROOT
out = f"{ROOT}/dist"; os.makedirs(f"{out}/index", exist_ok=True)
for f in glob.glob(f"{ROOT}/data/entities/*.json"):
    n = os.path.basename(f)
    data = json.load(open(f, encoding="utf-8"))
    # names: {lang: translated name}; powers.json names the killer's power as power_names.
    for field, src in (("names", n), *((("power_names", "powers.json"),) if n == "killers.json" else ())):
        for i18n in sorted(glob.glob(f"{ROOT}/data/i18n/*/{src}")):
            lang = os.path.basename(os.path.dirname(i18n))
            for k, name in json.load(open(i18n, encoding="utf-8")).items():
                data[k].setdefault(field, {})[lang] = name
    if n == "items.json":
        for i18n in sorted(glob.glob(f"{ROOT}/data/i18n/*/item-variants.json")):
            lang = os.path.basename(os.path.dirname(i18n))
            for k, name in json.load(open(i18n, encoding="utf-8")).items():
                item, variant = k.split("/")
                data[item].setdefault("variant_names", {}).setdefault(variant, {})[lang] = name
    json.dump(data, open(f"{out}/index/{n}", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
man = {}
for p in sorted(p for ext in ("webp", "png") for p in glob.glob(f"{ROOT}/images/**/*.{ext}", recursive=True)):
    rel = os.path.relpath(p, f"{ROOT}/images"); b = open(p, "rb").read()
    man[rel] = {"size": len(b), "sha1": hashlib.sha1(b).hexdigest()}
json.dump(man, open(f"{out}/manifest.json", "w"), indent=1)
print(f"index: {len(glob.glob(out + '/index/*'))} files; manifest: {len(man)} images")
