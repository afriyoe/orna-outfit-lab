"""Buat papan referensi (gabungan 4 thumbnail berlabel) untuk tiap outfit."""
import json, io, time, pathlib, urllib.request
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
UA = {"User-Agent": "orna-outfit-lab/1.0"}
TILE, PAD, LBL = 420, 18, 64
BG, CARD, INK = (232, 228, 245), (250, 249, 255), (24, 22, 32)
ACCENT = [(255, 92, 168), (125, 92, 255), (40, 180, 160), (255, 150, 40)]


def font(size, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default(size=size)


def get(url, raw=False):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except Exception:
            time.sleep(3 * (i + 1))
    return None


def thumbs(ids):
    out = {}
    ids = list(dict.fromkeys(ids))
    for k in range(0, len(ids), 50):
        chunk = ids[k:k + 50]
        for _ in range(3):
            d = get("https://thumbnails.roblox.com/v1/assets?size=420x420&format=Png&assetIds=" + ",".join(map(str, chunk)))
            pend = False
            for t in (d or {}).get("data", []):
                if t.get("state") == "Completed" and t.get("imageUrl"):
                    out[t["targetId"]] = t["imageUrl"]
                else:
                    pend = True
            if not pend:
                break
            time.sleep(4)
    return out


def fit(text, f, maxw, draw):
    while draw.textlength(text, font=f) > maxw and len(text) > 4:
        text = text[:-2]
    return text if draw.textlength(text, font=f) <= maxw else text[:-1] + "…"


def board(o, urls, path):
    W = PAD + 2 * (TILE + PAD)
    H = PAD + 2 * (TILE + LBL + PAD)
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    f1, f2 = font(20), font(16, False)
    for n, b in enumerate(o["bahan"]):
        x = PAD + (n % 2) * (TILE + PAD)
        y = PAD + (n // 2) * (TILE + LBL + PAD)
        dr.rounded_rectangle([x, y, x + TILE, y + TILE + LBL], 18, fill=CARD)
        raw = get(urls[b["id"]], raw=True) if b["id"] in urls else None
        if raw:
            t = Image.open(io.BytesIO(raw)).convert("RGBA").resize((TILE - 20, TILE - 20))
            im.paste(t, (x + 10, y + 10), t)
        else:
            dr.text((x + 30, y + TILE // 2), "(thumbnail belum tersedia)", fill=INK, font=f2)
        ly = y + TILE
        dr.rounded_rectangle([x + 10, ly - 4, x + 52, ly + 34], 10, fill=ACCENT[n])
        dr.text((x + 22, ly + 1), "ABCD"[n], fill="white", font=font(24))
        dr.text((x + 62, ly), fit(b["peran"].split("·")[1].strip().upper(), f1, TILE - 72, dr), fill=INK, font=f1)
        dr.text((x + 62, ly + 26), fit(b["store"], f2, TILE - 72, dr), fill=(90, 86, 110), font=f2)
    im.save(path, "JPEG", quality=80, optimize=True, progressive=True)


def main():
    import sys
    tag = sys.argv[1] if len(sys.argv) > 1 else (ROOT / "data/last_tag.txt").read_text().strip()
    batch = json.loads((DOCS / "data" / f"{tag}.json").read_text())
    urls = thumbs([b["id"] for o in batch["outfits"] for b in o["bahan"]])
    out = DOCS / "boards" / tag
    out.mkdir(parents=True, exist_ok=True)
    for o in batch["outfits"]:
        board(o, urls, out / f"{o['id']}.jpg")
        o["board"] = f"boards/{tag}/{o['id']}.jpg"
        for b in o["bahan"]:
            b["thumb"] = urls.get(b["id"], "")
    (DOCS / "data" / f"{tag}.json").write_text(json.dumps(batch, ensure_ascii=False, indent=1))
    # hapus papan yang sudah > 21 batch
    keep = set(json.loads((DOCS / "data/index.json").read_text())[-21:])
    ai = DOCS / "data/acc_index.json"
    if ai.exists():
        keep |= set(json.loads(ai.read_text())[-21:])
    for d in (DOCS / "boards").iterdir():
        if d.is_dir() and d.name not in keep:
            for f in d.iterdir():
                f.unlink()
            d.rmdir()
    print("Papan referensi:", len(batch["outfits"]))


if __name__ == "__main__":
    main()
