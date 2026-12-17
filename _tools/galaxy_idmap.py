"""Build the click map for the DOMINION galaxy guide.
Writes img/dominion/worlds/idmap.png (red channel = province index + 1, 1200x540)
and prints the province list (name, region, label position) as JSON for the pages.
Run from the repo root: python -I _tools/galaxy_idmap.py"""
import json
import numpy as np
from PIL import Image
from scipy import ndimage as nd

D = r"C:/Users/kayaf/UnrealProjects/GalacticRealms/Hikaye/GalaksiVerisi/"
prov = json.load(open(D + "provinces.json", encoding="utf-8"))["provinces"]
geo = {g["id"]: g for g in json.load(open(D + "geo_regions.json", encoding="utf-8"))["regions"]}
pol = {p["id"]: p for p in json.load(open(D + "polities.json", encoding="utf-8"))["polities"]}
REG = ["geo_kayra", "geo_kimeria", "geo_vasilis", "geo_hayberdia", "geo_anahrat", "geo_bitinya"]

def root(gid):
    while geo[gid]["parent"]:
        gid = geo[gid]["parent"]
    return gid

src = np.asarray(Image.open(D + "province_map.png").convert("RGB")).astype(np.int32)
H, W, _ = src.shape
key = (src[..., 0] << 16) | (src[..., 1] << 8) | src[..., 2]
P = np.full((H, W), -1, np.int32)
for i, p in enumerate(prov):
    P[key == int(p["idColor"][1:], 16)] = i
miss = P < 0
if miss.any():
    idx = nd.distance_transform_edt(miss, return_distances=False, return_indices=True)
    P = P[idx[0], idx[1]]
# same edge smoothing as galaxy_map.py, so the click map matches the drawn borders
def smooth_labels(L, n, sigma):
    best = np.full(L.shape, -1.0); out = L.copy()
    for k in range(n):
        s = nd.gaussian_filter((L == k).astype(np.float32), sigma)
        better = s > best
        out[better] = k; best[better] = s[better]
    return out
P = smooth_labels(P, len(prov), 16)

# provinces shown as one area on the site map (same list in galaxy_map.py)
MERGE = {"prov_sardes": "prov_kambird"}   # both are Sardes holdings: one area, one label
ids = [p["id"] for p in prov]
for a, b in MERGE.items():
    P[P == ids.index(a)] = ids.index(b)
keep = [i for i, p in enumerate(prov) if p["id"] not in MERGE]
remap = np.full(len(prov), -1, np.int32)
remap[keep] = np.arange(len(keep))

small = np.asarray(Image.fromarray((remap[P] + 1).astype(np.uint8)).resize((1200, 540), Image.NEAREST))
rgb = np.zeros((540, 1200, 3), np.uint8); rgb[..., 0] = small
Image.fromarray(rgb).save("img/dominion/worlds/idmap.png", optimize=True)

out = []
for i in keep:
    p = prov[i]
    dm = nd.distance_transform_edt(np.pad(P == i, 1))[1:-1, 1:-1]
    y, x = np.unravel_index(np.argmax(dm), dm.shape)
    owner = pol.get(p["owner"], {})
    out.append({"n": owner.get("name", p["name"]), "r": REG.index(root(p["geoRegion"])),
                "x": round(100 * x / W, 1), "y": round(100 * y / H, 1),
                "ph": bool(p["placeholder"] or owner.get("placeholder"))})
print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
