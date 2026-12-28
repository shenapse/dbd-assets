#!/usr/bin/env python3
"""Checks: slug format, i18n/aliases keys exist, every image file maps to a record.
Missing images are warnings (known gaps); everything else is an error. Exit 1 on errors."""
import json, os, re, sys, glob
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from lib.slug import SLUG_RE
from lib.paths import ROOT

E_ = lambda n: json.load(open(f"{ROOT}/data/entities/{n}.json", encoding="utf-8"))
ent = {n: E_(n) for n in ("killers", "survivors", "perks-killer", "perks-survivor", "addons-power", "addons-item",
                          "items", "offerings", "maps", "realms", "chapters", "outfits-killer", "outfits-survivor")}
errors, warns = [], []

# slug format + parent references
for n, d in ent.items():
    for k in d:
        if not SLUG_RE.match(k): errors.append(f"{n}: bad slug {k!r}")
for k, v in ent["maps"].items():
    realm = v.get("realm")
    if not isinstance(realm, str) or realm not in ent["realms"]:
        errors.append(f"maps: {k}: missing or unknown realm {realm!r}")
for k, v in ent["addons-power"].items():
    if k.split("/")[0] != v["killer"] or v["killer"] not in ent["killers"]: errors.append(f"addons-power: bad parent {k}")
for k, v in ent["addons-item"].items():
    if k.split("/")[0] != v["item"] or v["item"] not in ent["items"]: errors.append(f"addons-item: bad parent {k}")

# character links: every killer and survivor has a chapter; every killer has a power; perk owners exist
for n in ("killers", "survivors"):
    for k, v in ent[n].items():
        if v.get("chapter") not in ent["chapters"]: errors.append(f"{n}: {k}: missing or unknown chapter {v.get('chapter')!r}")
for k, v in ent["killers"].items():
    if not isinstance(v.get("power"), str) or not v["power"].strip(): errors.append(f"killers: {k}: missing/blank power")
for side in ("killer", "survivor"):
    for k, v in ent[f"perks-{side}"].items():
        if side in v and v[side] not in ent[f"{side}s"]: errors.append(f"perks-{side}: {k}: unknown {side} {v[side]!r}")

# outfits: <character>/<leaf>, parent field matches prefix and exists; optional fields well-formed
OUTFIT_RARITIES = {"common", "uncommon", "rare", "very-rare", "ultra-rare", "teachable", "legendary", "special-event",
                   "artifact", "limited", "ascended", "visceral"}
OUTFIT_SLOTS = {"head", "mask", "hair", "torso", "legs", "body", "weapon", "upper-body", "arms", "hands"}
nonempty = lambda x: isinstance(x, str) and x.strip() == x and bool(x)
for side, parents in (("killer", ent["killers"]), ("survivor", ent["survivors"])):
    n = f"outfits-{side}"
    for k, v in ent[n].items():
        if "/" not in k or k.split("/")[0] != v.get(side) or v.get(side) not in parents: errors.append(f"{n}: bad parent {k}")
        if not nonempty(v.get("name")): errors.append(f"{n}: {k}: missing/blank name")
        extra = set(v) - {side, "name", "collection", "rarity", "pieces", "variants"}
        if extra: errors.append(f"{n}: {k}: unknown fields {sorted(extra)}")
        if "collection" in v and not nonempty(v["collection"]): errors.append(f"{n}: {k}: blank collection")
        if "rarity" in v and v["rarity"] not in OUTFIT_RARITIES: errors.append(f"{n}: {k}: unknown rarity {v['rarity']!r}")
        if "variants" in v and not (isinstance(v["variants"], int) and v["variants"] >= 2): errors.append(f"{n}: {k}: variants must be an int >= 2")
        pcs = v.get("pieces", {})
        if not isinstance(pcs, dict): errors.append(f"{n}: {k}: pieces must be an object"); continue
        for slot, pn in pcs.items():
            if slot not in OUTFIT_SLOTS: errors.append(f"{n}: {k}: unknown piece slot {slot!r}")
            if not nonempty(pn): errors.append(f"{n}: {k}: blank piece name in slot {slot!r}")

# i18n / aliases keys
valid = dict(ent); valid["powers"] = ent["killers"]; valid["item-variants"] = {f"{t}/{v}": 1 for t, i in ent["items"].items() for v in i["variants"]}
for f in glob.glob(f"{ROOT}/data/i18n/*/*.json"):
    n = os.path.basename(f)[:-5]
    for k in json.load(open(f, encoding="utf-8")):
        if n not in valid or k not in valid[n]: errors.append(f"{os.path.relpath(f, ROOT)}: unknown key {k}")

# aliases/abbreviations: data/aliases/<type>.json (English) and data/aliases/<lang>/<type>.json (nicknames in that language).
# Known keys, non-empty strings, and no alias may equal (normalized) another record's name, former name or alias of the
# same type. A language file is also checked against the English names and aliases and that language's translations.
norm = lambda s: re.sub(r"[\s\-_'.&\"]+", "", s.lower())
names = {n: {k: [v["name"], *(r["name"] for r in v.get("renamed_from", []) if isinstance(r, dict) and r.get("name"))]
             for k, v in d.items()} for n, d in ent.items()}
names["powers"] = {k: [v["power"]] for k, v in ent["killers"].items() if isinstance(v.get("power"), str)}
names["item-variants"] = {f"{t}/{s}": [v["name"], *(r["name"] for r in v.get("renamed_from", []))] for t, i in ent["items"].items() for s, v in i["variants"].items()}
def load_aliases(f, n):
    """Return {slug: [alias, ...]} with the well-formed entries; report the others."""
    rel, out = os.path.relpath(f, ROOT), {}
    for k, d in json.load(open(f, encoding="utf-8")).items():
        if k not in valid[n]: errors.append(f"{rel}: unknown key {k}"); continue
        if not isinstance(d, dict): errors.append(f"{rel}: {k}: expected an object"); continue
        for field, vals in d.items():
            if field not in ("aliases", "abbreviations") or not isinstance(vals, list):
                errors.append(f"{rel}: {k}: expected only list fields 'aliases'/'abbreviations', got {field!r}"); continue
            for a in vals:
                if not isinstance(a, str) or not norm(a): errors.append(f"{rel}: {k}: empty/non-string {field} entry {a!r}"); continue
                out.setdefault(k, []).append(a)
    return out
def check_collisions(rel, n, name_sets, alias_sets):
    owner, aliased = {}, set()
    for sets, is_alias in ((name_sets, False), (alias_sets, True)):
        for d in sets:
            for k, vals in d.items():
                for a in vals:
                    owner.setdefault(norm(a), set()).add(k)
                    if is_alias: aliased.add(norm(a))
    # Two add-ons or outfits may share a name, so only perk names must be unique without an alias involved.
    for a, ks in sorted(owner.items()):
        if len(ks) > 1 and (a in aliased or n.startswith("perks-")):
            errors.append(f"{rel}: '{a}' is claimed by multiple {'perks' if n.startswith('perks-') else 'records'}: {sorted(ks)}")
english = {}
for f in sorted(glob.glob(f"{ROOT}/data/aliases/*.json")):
    n, rel = os.path.basename(f)[:-5], os.path.relpath(f, ROOT)
    if n not in valid: errors.append(f"{rel}: unknown type {n!r}"); continue
    english[n] = load_aliases(f, n)
    check_collisions(rel, n, [names[n]], [english[n]])
for f in sorted(glob.glob(f"{ROOT}/data/aliases/*/*.json")):
    n, lang, rel = os.path.basename(f)[:-5], os.path.basename(os.path.dirname(f)), os.path.relpath(f, ROOT)
    if n not in valid: errors.append(f"{rel}: unknown type {n!r}"); continue
    if not os.path.isdir(f"{ROOT}/data/i18n/{lang}"): errors.append(f"{rel}: unknown language {lang!r}"); continue
    tf, translated = f"{ROOT}/data/i18n/{lang}/{n}.json", {}
    if os.path.exists(tf):
        for k, t in json.load(open(tf, encoding="utf-8")).items():
            translated[k] = [t] if isinstance(t, str) else [t["name"], *t.get("aliases", [])]
    own = load_aliases(f, n)
    for k, vals in own.items():
        known = {norm(a) for a in translated.get(k, [])}
        for a in vals:
            if norm(a) in known: errors.append(f"{rel}: {k}: {a!r} is already a name in data/i18n/{lang}/{n}.json")
    check_collisions(rel, n, [names[n], translated], [english.get(n, {}), own])

# images <-> records
expected = {}
def exp(path, label):
    # Item and offering icons can have one opaque PNG in place of a WebP.
    if path.startswith(("items/", "offerings/")):
        png = os.path.splitext(path)[0] + ".png"
        if os.path.isfile(f"{ROOT}/images/{png}"):
            path = png
    expected[path] = label
# renamed_from lists a perk's former names, oldest first. A renamed perk keeps its old file: "image_slug" names it
# (a former slug); without it the image is stored under the record's own slug.
for side in ("killer", "survivor"):
    recs, former = ent[f"perks-{side}"], {}
    for k, v in recs.items():
        history = v.get("renamed_from", [])
        if not isinstance(history, list) or ("renamed_from" in v and not history):
            errors.append(f"perks-{side}: {k}: renamed_from must be a non-empty list"); history = []
        slugs, names = [], []
        for r in history:
            old, nm = (r.get("slug"), r.get("name")) if isinstance(r, dict) else (None, None)
            if not (isinstance(old, str) and SLUG_RE.match(old) and nonempty(nm)):
                errors.append(f"perks-{side}: {k}: renamed_from entries need valid 'slug' and 'name'"); continue
            # own slug is allowed: the perk was renamed back to an earlier name
            if old != k and old in recs: errors.append(f"perks-{side}: {k}: renamed_from slug '{old}' is also a live record")
            if former.setdefault(old, k) != k: errors.append(f"perks-{side}: {k}: renamed_from slug '{old}' is also used by '{former[old]}'")
            slugs.append(old); names.append(nm)
        chain = names + [v.get("name")]
        if any(a == b for a, b in zip(chain, chain[1:])): errors.append(f"perks-{side}: {k}: consecutive names in renamed_from/name must differ")
        image = v.get("image_slug", k)
        if "image_slug" in v and (image == k or image not in slugs):
            errors.append(f"perks-{side}: {k}: image_slug must be a former slug from renamed_from"); image = k
        path = f"perks/{side}/{image}.webp"
        if path in expected: errors.append(f"perks-{side}: {k}: image {path} is already claimed by '{expected[path]}'")
        exp(path, k if image == k else f"{k} (renamed from {image})")
for k in ent["offerings"]: exp(f"offerings/{k}.webp", k)
for k in ent["survivors"]: exp(f"survivors/portrait/{k}.webp", k)
for k in ent["killers"]:
    exp(f"killers/portrait/{k}.webp", k)
    exp(f"killers/icon/{k}.webp", k)
    exp(f"powers/{k}/icon.webp", k)
# Map icons and realm artwork are optional; validate any that are provided.
for kind in ("maps", "realms"):
    for k in ent[kind]:
        path = f"{kind}/{k}.webp"
        if os.path.isfile(f"{ROOT}/images/{path}"): exp(path, k)
for k in ent["addons-power"]: p, l = k.split("/"); exp(f"powers/{p}/addons/{l}.webp", k)
for t, v in ent["items"].items():
    # An item has no representative icon of its own. Only the variant sharing the item's slug (flashlight, toolbox,
    # firecracker) is stored as icon.webp; every other variant (incl. the uncommon one, e.g. artisan-s-fog-vial,
    # dull-key, scribbled-map, first-aid-kit) lives in variants/.
    for vs in v["variants"]:
        if vs == t: exp(f"items/{t}/icon.webp", f"{t}/{vs}")
        else: exp(f"items/{t}/variants/{vs}.webp", f"{t}/{vs}")
for k in ent["addons-item"]: p, l = k.split("/"); exp(f"items/{p}/addons/{l}.webp", k)
have = {os.path.relpath(p, f"{ROOT}/images") for p in glob.glob(f"{ROOT}/images/**/*", recursive=True) if os.path.isfile(p)}
# Generic UI art (not records): fixed allow-list, must exist, nothing else allowed under ui/.
UI_IMAGES = {f"ui/empty-slot/{s}.webp" for s in ("perk", "item", "addon", "offering")}
for p in sorted(UI_IMAGES - have): errors.append(f"images/{p}: expected UI image is missing")
for p in sorted(have - set(expected)):
    if p in UI_IMAGES: continue
    errors.append(f"images/{p}: " + ("unexpected file under images/ui/ (allow-list in scripts/validate.py)" if p.startswith("ui/") else "no data record"))
# Categories where record <-> image must match both ways: perks, power add-ons, items (+variants), item add-ons, offerings.
STRICT = ("perks/", "offerings/", "items/")
is_strict = lambda p: p.startswith(STRICT) or (p.startswith("powers/") and "/addons/" in p)
allow_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "known_missing_images.txt")
allow = set()
if os.path.exists(allow_f):
    allow = {l.strip() for l in open(allow_f, encoding="utf-8") if l.strip() and not l.startswith("#")}
missing = set()
for p in sorted(set(expected) - have):
    missing.add(p)
    if not is_strict(p): warns.append(f"missing image: {p}")
    elif p not in allow:
        errors.append(f"images/{p}: record '{expected[p]}' exists in data/ but has no image file. "
                      f"Add the image, or remove the record. (Known gaps: scripts/known_missing_images.txt)")
for p in sorted(allow - missing):
    errors.append(f"scripts/known_missing_images.txt: '{p}' is listed but is no longer missing (or has no record); remove the line")
for p in sorted(allow & missing): warns.append(f"missing image (known gap): {p}")

# image dimensions (warnings only): larger is fine; warn only if width or height is below the minimum.
# Minimums sit just under what the bulk of each category uses, so trimmed/cropped art does not trigger.
# First matching rule wins.
MIN_SIZES = [(r"^perks/", (256, 256)), (r"^offerings/", (256, 256)), (r"^powers/", (256, 256)), (r"^items/", (256, 256)),
             (r"^killers/icon/", (512, 512)), (r"^(killers/portrait|survivors/portrait)/", (400, 800))]
for p in sorted(have):
    want = next((sz for rx, sz in MIN_SIZES if re.match(rx, p)), None)
    if want is None or not p.endswith((".webp", ".png")): continue
    with Image.open(f"{ROOT}/images/{p}") as im:
        got = im.size
        if p.endswith(".png") and (im.format != "PNG" or im.convert("RGBA").getchannel("A").getextrema() != (255, 255)):
            errors.append(f"images/{p}: expected an opaque PNG")
    if got[0] < want[0] or got[1] < want[1]:
        warns.append(f"image too small: images/{p} is {got[0]}x{got[1]}, minimum {want[0]}x{want[1]}")

print(f"{len(errors)} errors, {len(warns)} warnings")
for e in errors: print("ERROR", e)
for w in warns: print("warn ", w)
sys.exit(1 if errors else 0)
