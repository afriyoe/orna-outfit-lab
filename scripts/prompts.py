"""Bangun prompt warna & abu mesh dari bahan outfit (dipakai mix.py dan regen_prompts.py)."""
import re


def clean(name):
    name = re.sub(r"\b(Y2K|UGC|Kalcer|Streetwear|Roblox)\b", "", name, flags=re.I)
    return re.sub(r"\s{2,}", " ", name).strip(" -–|")


def build(S, o, wish=""):
    A, B, C, D = o["bahan"]
    motif = o.get("motif") or []
    detail = o.get("detail") or []
    f = dict(
        A=clean(A["name"]), B=clean(B["name"]), C=clean(C["name"]), D=clean(D["name"]),
        a_cat=A["cat"].lower(), d_cat=D["cat"].lower().replace("dresses & skirts", "skirt"),
        b_motif=f" ({', '.join(motif)})" if motif else "",
        c_detail=f" ({', '.join(detail)})" if detail else "",
        twist=o.get("twist", ""),
        tema=o.get("tema", ""),
        keinginan=f" Special request from the designer: {wish}." if wish else "",
    )
    return S["template_prompt_warna"].format(**f), S["template_prompt_mesh"].format(**f)
