"""Tulis ulang prompt di batch yang sudah ada memakai template terbaru (outfit & papan tetap)."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from prompts import build
S = json.loads((ROOT / "config/settings.json").read_text())
tags = json.loads((ROOT / "docs/data/index.json").read_text())
for tag in tags[-int(sys.argv[1]) if len(sys.argv) > 1 else -14:]:
    p = ROOT / "docs/data" / f"{tag}.json"
    if not p.exists():
        continue
    b = json.loads(p.read_text())
    for o in b["outfits"]:
        o["prompt"], o["prompt_mesh"] = build(S, o, b.get("keinginan", ""))
    p.write_text(json.dumps(b, ensure_ascii=False, indent=1))
    print("prompt diperbarui:", tag)
