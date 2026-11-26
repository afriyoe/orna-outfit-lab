"""Ambil item dari toko-toko Roblox (API katalog publik, tanpa login).

Hemat permintaan: tiap hari hanya item terbaru per toko; tiap toko di-refresh penuh
bergiliran (sekali seminggu). Kalau Roblox membalas 429 terus, pindah ke roproxy.
"""
import json, os, time, datetime, pathlib, urllib.request, urllib.parse, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
HIST = DATA / "history"
HIST.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 orna-outfit-lab/1.0", "Accept": "application/json"}
DELAY = float(os.environ.get("PAGE_DELAY", "1.0"))
HOSTS = ["catalog.roblox.com", "catalog.roproxy.com"]
state = {"host": 0, "streak": 0}


def get_json(path, tries=7):
    for i in range(tries):
        host = HOSTS[state["host"]]
        try:
            req = urllib.request.Request(f"https://{host}{path}", headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                state["streak"] = 0
                return json.load(r)
        except urllib.error.HTTPError as e:
            print(f"   HTTP {e.code} di {host} (coba {i + 1})", flush=True)
            if e.code == 429:
                state["streak"] += 1
                if state["streak"] >= 3 and state["host"] < len(HOSTS) - 1:
                    state["host"] += 1
                    state["streak"] = 0
                    print(f"   -> pindah ke {HOSTS[state['host']]}", flush=True)
                    continue
                wait = int(e.headers.get("Retry-After") or 0) or 15 * (i + 1)
                time.sleep(min(wait, 90))
                continue
            if e.code in (500, 502, 503, 504):
                time.sleep(5 * (i + 1))
                continue
            raise
        except Exception as e:
            print(f"   error {type(e).__name__}: {e} (coba {i + 1})", flush=True)
            time.sleep(4 * (i + 1))
    raise RuntimeError("Gagal ambil: " + path)


def fetch_store(gid, label, cap, known=None, max_pages=None):
    """known = set id yang sudah ada; mode terbaru berhenti setelah max_pages bila tak ada item baru."""
    items, cursor, pages = [], "", 0
    while True:
        q = {"Category": "All", "CreatorTargetId": gid, "CreatorType": "Group",
             "Limit": 30, "SortType": 3, "SalesTypeFilter": 1}
        if cursor:
            q["Cursor"] = cursor
        d = get_json("/v1/search/items/details?" + urllib.parse.urlencode(q))
        pages += 1
        fresh = 0
        for it in d.get("data", []):
            if it.get("itemType") != "Asset":
                continue
            tax = it.get("taxonomy") or []
            if known is not None and it["id"] not in known:
                fresh += 1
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
        if max_pages and pages >= max_pages and (known is None or fresh == 0):
            break
        time.sleep(DELAY)
    return items


def main():
    today = datetime.date.today()
    tstr = today.isoformat()
    force = bool(os.environ.get("FORCE"))
    if not force and (HIST / f"{tstr}.json").exists() and (DATA / "items.json").exists():
        print("Data hari ini sudah ada, lewati pengambilan.")
        return
    S = json.loads((ROOT / "config/settings.json").read_text())
    cap = S.get("maks_item_per_toko", 600)
    rot = S.get("refresh_penuh_tiap_hari", 7)
    cfg = json.loads((ROOT / "config/stores.json").read_text())
    old = json.loads((DATA / "items.json").read_text()) if (DATA / "items.json").exists() else []
    by_store = {}
    for it in old:
        by_store.setdefault(it["store_id"], {})[it["id"]] = it

    all_items, ok = [], 0
    for n, s in enumerate(cfg["toko"]):
        if s.get("nonaktif"):
            continue
        gid = int(s["id"])
        cache = by_store.get(gid, {})
        full = not cache or (today.toordinal() % rot) == (n % rot)
        try:
            got = fetch_store(gid, s.get("nama", ""), cap,
                              known=None if full else set(cache), max_pages=None if full else 2)
            for it in got:
                it["seen"] = tstr
            merged = {} if full else dict(cache)
            merged.update({it["id"]: it for it in got})
            items = sorted(merged.values(), key=lambda x: x["created"], reverse=True)[:cap]
            print(f"{s.get('nama', gid)}: {len(got)} diambil ({'penuh' if full else 'terbaru'}), total {len(items)}", flush=True)
            ok += 1
        except Exception as e:
            items = list(cache.values())
            print(f"!! {s.get('nama', gid)} gagal ({e}); pakai data lama {len(items)} item", flush=True)
        all_items += items
        time.sleep(DELAY * 2)
    if not all_items:
        raise SystemExit("Tidak ada item sama sekali.")
    (DATA / "items.json").write_text(json.dumps(all_items, ensure_ascii=False))
    if ok:
        (HIST / f"{tstr}.json").write_text(json.dumps({str(i["id"]): i["fav"] for i in all_items if i.get("seen") == tstr}))
    for f in sorted(HIST.glob("*.json"))[:-45]:
        f.unlink()
    print(f"Total {len(all_items)} item; toko berhasil {ok}")


if __name__ == "__main__":
    main()
