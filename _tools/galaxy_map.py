"""Render the DOMINION galaxy as a political map. Usage: python -I _tools/galaxy_map.py img/dominion/worlds/galaxy_map.jpg

Like a world political atlas, but in space: flat region colours, each state a
slightly different shade, clear borders, unclaimed Bitinya hatched, and only a
faint, dim starfield behind. No glow, no core, no markers. Region shapes and
edge smoothing are identical to galaxy_map.py / galaxy_idmap.py, so clicks match."""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

D = r"C:/Users/kayaf/UnrealProjects/GalacticRealms/Hikaye/GalaksiVerisi/"
rng = np.random.default_rng(7)
prov = json.load(open(D + "provinces.json", encoding="utf-8"))["provinces"]
geo = {g["id"]: g for g in json.load(open(D + "geo_regions.json", encoding="utf-8"))["regions"]}

def root(gid):
    while geo[gid]["parent"]:
        gid = geo[gid]["parent"]
    return gid

REG = ["geo_kayra", "geo_kimeria", "geo_vasilis", "geo_hayberdia", "geo_anahrat", "geo_bitinya"]
# atlas colours: muted, distinct, readable on a dark page
COL = np.array([(150, 50, 48), (176, 132, 58), (54, 96, 156), (46, 124, 96), (108, 76, 146), (52, 55, 64)], float)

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

def smooth_labels(L, n, sigma):
    best = np.full(L.shape, -1.0); out = L.copy()
    for k in range(n):
        s = nd.gaussian_filter((L == k).astype(np.float32), sigma)
        better = s > best
        out[better] = k; best[better] = s[better]
    return out
P = smooth_labels(P, len(prov), 16)
MERGE = {"prov_sardes": "prov_kambird"}   # same list as galaxy_idmap.py: shown as one area
ids = [p["id"] for p in prov]
for a, b in MERGE.items():
    P[P == ids.index(a)] = ids.index(b)
regof = np.array([REG.index(root(p["geoRegion"])) for p in prov])
R = regof[P]
yy, xx = np.mgrid[0:H, 0:W]

# ---- each state gets its own shade of the region colour (like provinces on an atlas)
shade = np.zeros(len(prov))
for r in range(len(REG)):
    members = [i for i in range(len(prov)) if regof[i] == r]
    for k, i in enumerate(members):
        shade[i] = 0.0 if len(members) == 1 else (k / (len(members) - 1) - 0.5) * 0.22
# dark space underneath: near-black, a little cool, with a quiet starfield (no glow, no core)
space = np.zeros((H, W, 3)) + np.array([9, 11, 18])
stars = np.zeros((H, W))
n = 5000
stars[rng.integers(0, H, n), rng.integers(0, W, n)] = rng.random(n) ** 2.5
stars = np.clip(nd.gaussian_filter(stars, 0.8) * 7, 0, 1)
space += stars[..., None] * np.array([150, 155, 175])
# territory: muted colour laid over space like tinted glass, each state its own shade
fill = COL[R] * (1 + shade[P])[..., None]
a = np.full((H, W), 0.58)
unc = R == REG.index("geo_bitinya")
hatch = (((xx + yy) % 26) < 3).astype(float)
a[unc] = 0.10 + 0.22 * hatch[unc]
fill[unc] = np.array([120, 125, 140])
img = space * (1 - a[..., None]) + fill * a[..., None]

# ---- faint grain so the flat colour does not look plastic
grain = nd.gaussian_filter(rng.standard_normal((H, W)), 1.2)
img *= (1 + 0.03 * grain)[..., None]

# ---- inner shading: each region slightly darker toward its border (gives depth, like an atlas wash)
rb = np.zeros((H, W), bool)
rb[:, 1:] |= R[:, 1:] != R[:, :-1]; rb[1:, :] |= R[1:, :] != R[:-1, :]
dist = nd.distance_transform_edt(~rb)
img *= (0.86 + 0.14 * np.clip(dist / 40.0, 0, 1))[..., None]

# ---- borders: states thin and light, regions (great powers) strong and dark with a light edge
pb = np.zeros((H, W), bool)
pb[:, 1:] |= P[:, 1:] != P[:, :-1]; pb[1:, :] |= P[1:, :] != P[:-1, :]
pb &= ~nd.binary_dilation(rb, iterations=3)
pl = np.clip(nd.gaussian_filter(pb.astype(float), 0.9) * 2.2, 0, 1)
img = img * (1 - 0.45 * pl[..., None]) + pl[..., None] * np.array([235, 228, 210]) * 0.45
dark = np.clip(nd.gaussian_filter(rb.astype(float), 2.2) * 5.5, 0, 1)
img = img * (1 - 0.8 * dark[..., None]) + dark[..., None] * np.array([14, 14, 20]) * 0.8
lite = np.clip(nd.gaussian_filter(rb.astype(float), 0.8) * 2.4, 0, 1)
img = img * (1 - 0.55 * lite[..., None]) + lite[..., None] * np.array([240, 232, 214]) * 0.55

# ---- the galaxy's rim: territory dissolves into open space toward the corners, with a ragged edge,
# so the map reads as a galaxy rather than a continent cut off by the frame (no province is lost)
def noise(scale, octaves, seed):
    g = np.random.default_rng(seed); out = np.zeros((H, W)); amp = 1.0; tot = 0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        small = g.random((H // s + 2, W // s + 2))
        up = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W + 2 * s, H + 2 * s), Image.BICUBIC), float)[:H, :W] / 255
        out += up * amp; tot += amp; amp *= 0.5
    return out / tot
q = (np.abs(xx / W - 0.5) / 0.5) ** 5 + (np.abs(yy / H - 0.5) / 0.5) ** 5
fade = np.clip((q - 0.32) / 0.7 + (noise(160, 5, 21) - 0.5) * 1.0, 0, 1) ** 1.2
img = img * (1 - 0.82 * fade[..., None]) + space * 0.82 * fade[..., None]

# ---- soft vignette only at the very edge
v = 1 - 0.25 * (((xx - W / 2) / (W / 1.4)) ** 2 + ((yy - H / 2) / (H / 1.1)) ** 2)
img *= np.clip(v, 0.7, 1)[..., None]

# ---- capitals: small gold stars at their real positions (from settlements.json); Luvya, where the story begins, in white
from PIL import ImageDraw
sett = {s["id"]: s for s in json.load(open(D + "settlements.json", encoding="utf-8"))["settlements"]}
CAPS = [("set_kira", (240, 197, 106)), ("set_kranaza", (240, 197, 106)), ("set_aizanoi", (240, 197, 106)), ("set_luvya", (235, 240, 255))]
S = 2
lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
for sid, c in CAPS:
    X, Y = sett[sid]["x"] * W * S, sett[sid]["y"] * H * S
    r1, r2 = 15 * S, 4.5 * S
    pts = []
    for k in range(8):
        ang = -np.pi / 2 + k * np.pi / 4
        r = r1 if k % 2 == 0 else r2
        pts.append((X + r * np.cos(ang), Y + r * np.sin(ang)))
    dr.ellipse([X - 11 * S, Y - 11 * S, X + 11 * S, Y + 11 * S], fill=(8, 8, 12, 150))
    dr.polygon(pts, fill=c + (255,), outline=(20, 16, 10, 255))
lay = np.asarray(lay.resize((W, H), Image.LANCZOS)).astype(float)
al = lay[..., 3:4] / 255.0
img = img * (1 - al) + lay[..., :3] * al
out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((1600, 720), Image.LANCZOS)
out.save(sys.argv[1], quality=88, optimize=True, progressive=True)
print("ok")
