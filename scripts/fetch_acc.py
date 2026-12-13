"""Ambil aksesoris terlaris & terfavorit per slot dari katalog Roblox (tanpa item buatan Roblox)."""
import json, os, sys, time, datetime, pathlib, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fetch import get_json, DELAY  # pakai jeda & cadangan roproxy yang sama

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/acc_items.json"
C = json.loads((ROOT / "config/accessories.json").read_text())
# (urutan, rentang waktu, halaman): terlaris minggu ini, terlaris sepanjang masa, terfavorit sepanjang masa, terbaru
SORTS = [("terlaris", 2, 3, 3), ("terlaris", 2, 5, 1), ("populer", 1, 5, 2), ("terbaru", 3, 5, 1)]


def main():
    meta = ROOT / "data/acc_meta.json"
    if OUT.exists() and meta.exists() and not os.environ.get("FORCE"):
        last = json.loads(meta.read_text()).get("diambil", "")
        if last and (datetime.date.today() - datetime.date.fromisoformat(last)).days < 3:
            print(f"Daftar top aksesoris diambil {last} (< 3 hari), lewati. Centang 'ambil ulang' untuk memperbarui.")
            return
    old = {i["id"]: i for i in json.loads(OUT.read_text())} if OUT.exists() else {}
    items, today = {}, datetime.date.today().isoformat()
    for sl in C["slot"]:
        n0 = len(items)
        for kind, sort, agg, pages in SORTS:
            cursor = ""
            for _ in range(pages):
                q = {"Category": 11, "Subcategory": sl["sub"], "Limit": 30, "SalesTypeFilter": 1, "SortType": sort, "SortAggregation": agg}
                if cursor:
                    q["Cursor"] = cursor
                try:
                    d = get_json("/v1/search/items/details?" + urllib.parse.urlencode(q))
                except Exception as e:
                    print(f"!! {sl['nama']} {kind}: {e}")
                    break
                for rank, it in enumerate(d.get("data", [])):
                    if it.get("itemType") != "Asset" or it.get("creatorTargetId") == 1 or it.get("creatorName") == "Roblox":
                        continue
                    prev = items.get(it["id"])
                    rec = prev or {
                        "id": it["id"], "name": it.get("name", ""), "slot": sl["nama"],
                        "store": it.get("creatorName", ""), "store_id": it.get("creatorTargetId"),
                        "fav": it.get("favoriteCount", 0), "price": it.get("lowestPrice") or it.get("price") or 0,
                        "created": (it.get("itemCreatedUtc") or "")[:10], "cat": sl["nama"], "tags": [], "seen": today,
                    }
                    if kind not in rec["tags"]:
                        rec["tags"].append(kind)
                    items[it["id"]] = rec
                cursor = d.get("nextPageCursor")
                if not cursor:
                    break
                time.sleep(DELAY)
            time.sleep(DELAY)
        print(f"{sl['nama']}: {len(items) - n0} aksesoris", flush=True)
    if len(items) < 40:
        if old:
            print("Pengambilan terlalu sedikit, pakai data lama.")
            return
        raise SystemExit("Gagal mengambil data aksesoris.")
    OUT.write_text(json.dumps(list(items.values()), ensure_ascii=False))
    (ROOT / "data/acc_meta.json").write_text(json.dumps({"diambil": today, "jumlah": len(items)}))
    print("Total aksesoris:", len(items))


if __name__ == "__main__":
    main()
