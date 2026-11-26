"""Tambah toko dari teks berisi link komunitas Roblox (dipanggil dari workflow)."""
import json, re, sys, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
path = ROOT / "config/stores.json"
text = " ".join(sys.argv[1:])
ids = re.findall(r"(?:communities|groups)/(\d+)", text) + re.findall(r"(?<![/\d])(\d{5,})(?![\d/])", re.sub(r"(?:communities|groups)/\d+", "", text))
cfg = json.loads(path.read_text())
have = {int(t["id"]) for t in cfg["toko"]}
added = []
for gid in dict.fromkeys(int(i) for i in ids):
    if gid in have:
        continue
    name = str(gid)
    try:
        with urllib.request.urlopen(f"https://groups.roblox.com/v1/groups/{gid}", timeout=20) as r:
            name = json.load(r).get("name", name)
    except Exception:
        pass
    cfg["toko"].append({"id": gid, "nama": name})
    added.append(name)
path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
print("Ditambahkan:", ", ".join(added) or "(tidak ada yang baru)")
