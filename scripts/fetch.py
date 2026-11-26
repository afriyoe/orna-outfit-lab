"""Ambil semua item dari toko-toko Roblox (API katalog publik, tanpa login)."""
import json, time, datetime, pathlib, urllib.request, urllib.parse, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
HIST = DATA / "history"
HIST.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "orna-outfit-lab/1.0", "Accept": "application/json"}


def get_json(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            print(f"   HTTP {e.code} (coba {i + 1})", flush=True)
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * (i + 1))
                continue
            raise
        except Exception as e:
            print(f"   error {type(e).__name__}: {e} (coba {i + 1})", flush=True)
            time.sleep(3 * (i + 1))
    raise RuntimeError("Gagal ambil: " + url)


def fetch_store(gid, label, cap=600):
    items, cursor = [], ""
    while True:
        q = {"Category": "All", "CreatorTargetId": gid, "CreatorType": "Group",
             "Limit": 30, "SortType": 3, "SalesTypeFilter": 1}
        if cursor:
            q["Cursor"] = cursor
        d = get_json("https://catalog.roblox.com/v1/search/items/details?" + urllib.parse.urlencode(q))
        for it in d.get("data", []):
            if it.get("itemType") != "Asset":
                continue
            tax = it.get("taxonomy") or []
            items.append({
                "id": it["id"],
                "name": it.get("name", ""),
                "cat": tax[-1]["taxonomyName"] if tax else str(it.get("assetType")),
                "price": it.get("lowestPrice") or it.get("price") or 0,
                "fav": it.get("favoriteCount", 0),
                "created": (it.get("itemCreatedUtc") or "")[:10],
                "store_id": gid,
                "store": it.get("creatorName") or label,
            })
        cursor = d.get("nextPageCursor")
        if not cursor or len(items) >= cap:
            break
        time.sleep(1.0)
    return items


def main():
    import os
    today = datetime.date.today().isoformat()
    if not os.environ.get("FORCE") and (HIST / f"{today}.json").exists() and (DATA / "items.json").exists():
        print("Data hari ini sudah ada, lewati pengambilan.")
        return
    global CAP
    CAP = json.loads((ROOT / "config/settings.json").read_text()).get("maks_item_per_toko", 600)
    cfg = json.loads((ROOT / "config/stores.json").read_text())
    all_items = []
    for s in cfg["toko"]:
        if s.get("nonaktif"):
            continue
        try:
            got = fetch_store(int(s["id"]), s.get("nama", ""), CAP)
            print(f"{s.get('nama', s['id'])}: {len(got)} item", flush=True)
            all_items += got
        except Exception as e:
            print(f"!! {s.get('nama', s['id'])} gagal: {e}")
        time.sleep(2)
    if not all_items:
        raise SystemExit("Tidak ada item yang berhasil diambil.")
    (DATA / "items.json").write_text(json.dumps(all_items, ensure_ascii=False))
    today = datetime.date.today().isoformat()
    (HIST / f"{today}.json").write_text(json.dumps({str(i["id"]): i["fav"] for i in all_items}))
    for old in sorted(HIST.glob("*.json"))[:-45]:
        old.unlink()
    print("Total:", len(all_items))


if __name__ == "__main__":
    main()
