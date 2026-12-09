"""Racik outfit harian dari item banyak toko: skor, undian berbobot, cooldown, keragaman."""
import json, math, random, re, os, sys, hashlib, datetime, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from prompts import build as build_prompts

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, DOCS = ROOT / "data", ROOT / "docs"
S = json.loads((ROOT / "config/settings.json").read_text())
W, CD, KR = S["bobot"], S["cooldown"], S["keragaman"]
TODAY = datetime.date.today()
TOP, BOTTOM = set(S["kategori_atasan"]), set(S["kategori_bawahan"])


def words(name):
    return set(re.findall(r"[a-z0-9]+", name.lower()))


def load(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def days_ago(iso):
    try:
        return (TODAY - datetime.date.fromisoformat(iso)).days
    except Exception:
        return 9999


def main():
    wish = (os.environ.get("KEINGINAN") or "").strip() or (ROOT / "config/keinginan.txt").read_text().strip()
    salt = os.environ.get("RUN_SALT", "")
    rng = random.Random(f"{TODAY}-{salt}-{wish}")

    items = load(DATA / "items.json", [])
    used = load(DATA / "used.json", {"item": {}, "motif": {}, "kombinasi": {}, "tema": {}, "twist": {}})

    # --- kecepatan favorit dari riwayat ---
    hist = sorted((DATA / "history").glob("*.json"))
    prev, prev_days = None, None
    for h in reversed(hist):
        d = days_ago(h.stem)
        if d >= 1:
            prev, prev_days = json.loads(h.read_text()), d
            break

    wish_words = {w for w in words(wish) if len(w) > 2}
    motif_set, color_set = set(S["motif"]), set(S["warna"])
    motif_use_count = {}
    for m, ds in used["motif"].items():
        motif_use_count[m] = len(ds) if isinstance(ds, list) else 1

    pool = []
    for it in items:
        w = words(it["name"])
        it["motifs"] = sorted(w & motif_set)
        it["colors"] = [c for c in re.findall(r"[a-z]+", it["name"].lower()) if c in color_set]
        age = max(days_ago(it["created"]), 1)
        if prev and str(it["id"]) in prev and it.get("seen") == str(TODAY):
            vel = max(it["fav"] - prev[str(it["id"])], 0) / prev_days
        else:
            vel = it["fav"] / age
        last = used["item"].get(str(it["id"]))
        if last and days_ago(last) < CD["item_hari"]:
            continue
        base = W["kecepatan_fav"] * math.log1p(vel)
        if age <= W["hari_item_baru"]:
            base += W["bonus_item_baru"]
        rare = [m for m in it["motifs"] if motif_use_count.get(m, 0) <= 1]
        if rare:
            base += W["bonus_motif_jarang"]
        if wish_words & w:
            base += W["bonus_keinginan"]
        it["base"], it["vel"], it["age"], it["_w"] = base, vel, age, w
        pool.append(it)

    # motif yang dipakai kemarin tidak boleh dipakai lagi hari ini
    blocked_motif = {m for m, ds in used["motif"].items()
                     if any(days_ago(d) <= CD["motif_hari_berturut"] for d in (ds if isinstance(ds, list) else [ds]))}

    themes = [t for t in S["tema"] if days_ago(used["tema"].get(t["nama"], "1900-01-01")) >= CD["tema_hari"]] or S["tema"]
    twists = [t for t in S["twist"] if days_ago(used["twist"].get(t, "1900-01-01")) >= CD["twist_hari"]] or S["twist"]
    rng.shuffle(themes)
    rng.shuffle(twists)

    n = S["jumlah_outfit"]
    MODES = S["campuran_mode"]
    store_count, motif_count, topcat_count = {}, {}, {}
    taken, outfits = set(), []
    n_stores = len({i["store_id"] for i in pool})
    min_stores = min(KR["min_toko_per_outfit"], n_stores)

    def pick(cands, mode, theme, exclude_stores=(), need=None):
        out = []
        for it in cands:
            if it["id"] in taken or it["store_id"] in exclude_stores:
                continue
            if store_count.get(it["store_id"], 0) >= KR["maks_bahan_per_toko_per_batch"] and n_stores > 4:
                continue
            if need and not need(it):
                continue
            if mode == "kejutan":
                wgt = 1.0 + (2.0 if it["age"] <= 21 else 0) + (1.5 if it["fav"] < 50 else 0)
            elif mode == "populer":
                wgt = 1.0 + math.log1p(it["fav"]) ** 2
            elif mode == "terbaru":
                wgt = math.exp(-it["age"] / 15)
            elif mode == "acak":
                wgt = 1.0
            else:  # tren = kecepatan naik
                wgt = math.exp(min(it["base"], 12) / 2.5)
            if theme["kata"] and set(theme["kata"]) & it["_w"]:
                wgt *= 1 + W["bonus_tema"]
            out.append((it, wgt))
        if not out:
            return None
        tot = sum(w for _, w in out)
        r = rng.uniform(0, tot)
        for it, w in out:
            r -= w
            if r <= 0:
                return it
        return out[-1][0]

    def take(it):
        taken.add(it["id"])
        store_count[it["store_id"]] = store_count.get(it["store_id"], 0) + 1

    tops = [i for i in pool if i["cat"] in TOP]
    bottoms = [i for i in pool if i["cat"] in BOTTOM]
    attempts = 0
    while len(outfits) < n and attempts < 1500:
        attempts += 1
        mode = rng.choices(list(MODES), weights=list(MODES.values()))[0]
        theme = themes[len(outfits) % len(themes)]
        twist = twists[len(outfits) % len(twists)]
        A = pick([t for t in tops if topcat_count.get(t["cat"], 0) < KR["maks_kategori_atasan_sama"]], mode, theme)
        if not A:
            break
        def motif_ok(i):
            ms = [m for m in i["motifs"] if m not in blocked_motif and motif_count.get(m, 0) < KR["maks_motif_sama_per_batch"]]
            return bool(ms) and not set(ms) <= set(A["motifs"])
        used_st = {A["store_id"]}
        B = pick(pool, mode, theme, used_st if n_stores > 1 else (), motif_ok) or pick(pool, mode, theme, (), motif_ok)
        if not B:
            continue
        used_st.add(B["store_id"])
        def detail_ok(i):
            return i["id"] != B["id"] and bool(set(i["motifs"]) - set(A["motifs"]) - set(B["motifs"]))
        C = pick(pool, mode, theme, used_st if n_stores > 2 else (), detail_ok) or pick(pool, mode, theme, used_st, lambda i: i["id"] != B["id"])
        if not C:
            continue
        used_st.add(C["store_id"])
        D = pick(bottoms, mode, theme, used_st if n_stores > 3 else ()) or pick(bottoms, mode, theme)
        if not D:
            continue
        parts = [A, B, C, D]
        if len({p["id"] for p in parts}) < 4 or len({p["store_id"] for p in parts}) < min_stores:
            continue
        combo = hashlib.md5("-".join(sorted(str(p["id"]) for p in parts[:3])).encode()).hexdigest()[:10]
        if combo in used["kombinasi"] and days_ago(used["kombinasi"][combo]) < CD["kombinasi_hari"]:
            continue
        for p in parts:
            take(p)
        topcat_count[A["cat"]] = topcat_count.get(A["cat"], 0) + 1
        bm = [m for m in B["motifs"] if m not in blocked_motif and m not in A["motifs"]][:2]
        for m in bm:
            motif_count[m] = motif_count.get(m, 0) + 1
        cm = [m for m in C["motifs"] if m not in A["motifs"] and m not in bm][:2]
        prompt, prompt_mesh = "", ""  # diisi setelah dict outfit lengkap (lihat bawah)
        # ID harus selalu dibaca Google Sheets sebagai teks: wajib ada huruf A-D/F
        # (contoh buruk: "6507E7" -> angka 6,5e10, "030263" -> 30263)
        oid, k = "", 0
        while not re.search(r"[A-DF]", oid):
            oid = hashlib.md5(f"{TODAY}{salt}{combo}{k or ''}".encode()).hexdigest()[:6].upper(); k += 1
        outfits.append({
            "id": oid, "mode": mode,
            "tema": theme["nama"], "twist": twist, "motif": bm, "detail": cm,
            "resep": f"{A['cat']} ala {A['store']} + motif {', '.join(bm) or '-'} + detail {', '.join(cm) or C['cat'].lower()} + {D['cat']}",
            "bahan": [dict(peran=r, **{k: p[k] for k in ("id", "name", "cat", "store", "store_id", "fav", "price", "created")})
                      for r, p in zip(["A · Siluet atasan", "B · Motif/detail", "C · Detail tambahan", "D · Bawahan"], parts)],
            "prompt": prompt, "prompt_mesh": prompt_mesh, "kombinasi": combo,
        })
        outfits[-1]["prompt"], outfits[-1]["prompt_mesh"] = build_prompts(S, outfits[-1], wish)
        used["kombinasi"][combo] = str(TODAY)
        used["tema"][theme["nama"]] = str(TODAY)
        used["twist"][twist] = str(TODAY)
        for p in parts:
            used["item"][str(p["id"])] = str(TODAY)
        for m in bm:
            used["motif"].setdefault(m, [])
            if not isinstance(used["motif"][m], list):
                used["motif"][m] = [used["motif"][m]]
            used["motif"][m] = (used["motif"][m] + [str(TODAY)])[-20:]

    # buang catatan lama
    used["kombinasi"] = {k: v for k, v in used["kombinasi"].items() if days_ago(v) < 90}
    used["item"] = {k: v for k, v in used["item"].items() if days_ago(v) < 60}
    (DATA / "used.json").write_text(json.dumps(used, ensure_ascii=False))

    tag = f"{TODAY}" + (f"-{salt[-4:]}" if salt else "")
    batch = {"tanggal": str(TODAY), "tag": tag, "keinginan": wish, "jumlah_item": len(items),
             "jumlah_toko": len({i['store_id'] for i in items}), "outfits": outfits}
    (DOCS / "data").mkdir(parents=True, exist_ok=True)
    (DOCS / "data" / f"{tag}.json").write_text(json.dumps(batch, ensure_ascii=False, indent=1))
    idx_p = DOCS / "data" / "index.json"
    idx = load(idx_p, [])
    idx = [x for x in idx if x != tag] + [tag]
    idx_p.write_text(json.dumps(idx[-120:]))
    # ringkasan toko untuk dashboard
    stores = {}
    for i in items:
        s = stores.setdefault(i["store_id"], {"id": i["store_id"], "nama": i["store"], "item": 0, "fav": 0})
        s["item"] += 1
        s["fav"] += i["fav"]
    (DOCS / "data" / "stores.json").write_text(json.dumps(sorted(stores.values(), key=lambda s: -s["fav"]), ensure_ascii=False))
    print(f"{len(outfits)} outfit dibuat -> {tag}")
    os.environ["BATCH_TAG"] = tag
    (DATA / "last_tag.txt").write_text(tag)


if __name__ == "__main__":
    main()
