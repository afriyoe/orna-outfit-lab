"""Racik 30 set aksesoris: tiap set = 4 aksesoris dari slot & kreator berbeda (dijalankan manual)."""
import json, math, os, random, re, hashlib, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, DOCS = ROOT / "data", ROOT / "docs"
C = json.loads((ROOT / "config/accessories.json").read_text())
S = json.loads((ROOT / "config/settings.json").read_text())   # pakai daftar tema & twist yang sama
TODAY = datetime.date.today()
LBL = "ABCD"


def days_ago(iso):
    try:
        return (TODAY - datetime.date.fromisoformat(iso)).days
    except Exception:
        return 9999


def main():
    wish = (os.environ.get("KEINGINAN") or "").strip()
    salt = os.environ.get("RUN_SALT", "") or str(random.random())
    rng = random.Random(f"aks-{TODAY}-{salt}-{wish}")
    items = json.loads((DATA / "acc_items.json").read_text())
    used_p = DATA / "acc_used.json"
    used = json.loads(used_p.read_text()) if used_p.exists() else {}
    wish_w = {w for w in re.findall(r"[a-z0-9]+", wish.lower()) if len(w) > 2}
    by_slot = {}
    for it in items:
        if days_ago(used.get(str(it["id"]), "1900-01-01")) < 7:
            continue
        by_slot.setdefault(it["slot"], []).append(it)
    slots = [s for s in C["slot"] if by_slot.get(s["nama"])]
    modes = C["mode"]

    def weight(it, mode):
        w = {"populer": 1 + math.log1p(it["fav"]) ** 2, "terlaris": 6.0 if "terlaris" in it["tags"] else 1.0,
             "terbaru": math.exp(-days_ago(it["created"]) / 30), "acak": 1.0}[mode]
        if wish_w and wish_w & set(re.findall(r"[a-z0-9]+", it["name"].lower())):
            w *= 8
        return w

    def pick(cands, mode):
        ws = [weight(c, mode) for c in cands]
        return rng.choices(cands, weights=ws)[0]

    sets, taken, combos = [], set(), set()
    themes, twists = S["tema"][:], S["twist"][:]
    rng.shuffle(themes); rng.shuffle(twists)
    tries = 0
    while len(sets) < C["jumlah_set"] and tries < 2000:
        tries += 1
        mode = rng.choices(list(modes), weights=list(modes.values()))[0]
        chosen = []
        pool_slots = slots[:]
        while len(chosen) < C["aksesoris_per_set"] and pool_slots:
            s = rng.choices(pool_slots, weights=[x["bobot"] for x in pool_slots])[0]
            pool_slots.remove(s); chosen.append(s)
        chosen.sort(key=lambda s: [x["nama"] for x in C["slot"]].index(s["nama"]))
        parts, creators = [], set()
        for s in chosen:
            cands = [i for i in by_slot[s["nama"]] if i["id"] not in taken and i["store_id"] not in creators] or [i for i in by_slot[s["nama"]] if i["id"] not in taken]
            if not cands:
                break
            p = pick(cands, mode); parts.append(p); creators.add(p["store_id"])
        if len(parts) < C["aksesoris_per_set"]:
            continue
        combo = "-".join(sorted(str(p["id"]) for p in parts))
        if combo in combos:
            continue
        combos.add(combo)
        for p in parts:
            taken.add(p["id"])
        theme, twist = themes[len(sets) % len(themes)], twists[len(sets) % len(twists)]
        oid, k = "", 0
        while not re.search(r"[A-DF]", oid):   # ID selalu teks di Google Sheets
            oid = hashlib.md5(f"aks{TODAY}{salt}{combo}{k or ''}".encode()).hexdigest()[:6].upper(); k += 1
        slot_txt = ", ".join(f"{LBL[i]} = {p['slot']}" for i, p in enumerate(parts))
        wtxt = f" Special request from the designer: {wish}." if wish else ""
        f = dict(slots=slot_txt, tema=theme["nama"], twist=twist, keinginan=wtxt)
        sets.append({
            "id": oid, "mode": mode, "tema": theme["nama"], "twist": twist,
            "resep": " + ".join(p["slot"] for p in parts),
            "bahan": [dict(peran=f"{LBL[i]} · {p['slot']}", **{k2: p[k2] for k2 in ("id", "name", "cat", "store", "store_id", "fav", "price", "created")})
                      for i, p in enumerate(parts)],
            "prompt": C["template_prompt_warna"].format(**f), "prompt_mesh": C["template_prompt_mesh"].format(**f),
        })
    for st in sets:
        for b in st["bahan"]:
            used[str(b["id"])] = str(TODAY)
    used = {k: v for k, v in used.items() if days_ago(v) < 30}
    used_p.write_text(json.dumps(used))
    tag = f"aks-{TODAY}-{hashlib.md5(salt.encode()).hexdigest()[:4]}"
    batch = {"tanggal": str(TODAY), "tag": tag, "jenis": "aksesoris", "keinginan": wish, "jumlah_item": len(items),
             "jumlah_toko": len({i['store_id'] for i in items}), "outfits": sets}
    (DOCS / "data" / f"{tag}.json").write_text(json.dumps(batch, ensure_ascii=False, indent=1))
    ip = DOCS / "data/acc_index.json"
    idx = json.loads(ip.read_text()) if ip.exists() else []
    ip.write_text(json.dumps((idx + [tag])[-60:]))
    (DATA / "last_acc_tag.txt").write_text(tag)
    print(f"{len(sets)} set aksesoris -> {tag}")


if __name__ == "__main__":
    main()
