"""Render a stylised DOMINION galaxy map from the province map. Usage: python galaxy_map.py OUT.jpg [labels.json]

Look: a spiral galaxy seen from above, a soft dim core, thin region borders,
faint territory tints, star-system markers for every province and hyperlanes
between neighbours. Region shapes come unchanged from the game's province map,
so the click map (galaxy_idmap.py) stays valid."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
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
COL = {
    "geo_kayra": (235, 64, 52), "geo_kimeria": (240, 170, 60), "geo_vasilis": (70, 140, 255),
    "geo_hayberdia": (60, 210, 140), "geo_anahrat": (175, 100, 255), "geo_bitinya": (120, 125, 140)}

src = np.asarray(Image.open(D + "province_map.png").convert("RGB")).astype(np.int32)
H, W, _ = src.shape
key = (src[..., 0] << 16) | (src[..., 1] << 8) | src[..., 2]
P = np.full((H, W), -1, np.int32)
R = np.full((H, W), -1, np.int32)
for i, p in enumerate(prov):
    m = key == int(p["idColor"][1:], 16)
    P[m] = i
    R[m] = REG.index(root(p["geoRegion"]))
miss = P < 0
if miss.any():
    idx = nd.distance_transform_edt(miss, return_distances=False, return_indices=True)
    P = P[idx[0], idx[1]]; R = R[idx[0], idx[1]]
# smooth the jagged source edges: blur each label's mask and take the strongest (a few px shift at most)
def smooth_labels(L, n, sigma):
    best = np.full(L.shape, -1.0); out = L.copy()
    for k in range(n):
        s = nd.gaussian_filter((L == k).astype(np.float32), sigma)
        better = s > best
        out[better] = k; best[better] = s[better]
    return out
P = smooth_labels(P, len(prov), 16)   # same smoothing as galaxy_idmap.py, so clicks match the drawn borders
R = np.array([REG.index(root(p["geoRegion"])) for p in prov])[P]

def noise(scale, octaves=5, seed=0):
    g = np.random.default_rng(seed)
    out = np.zeros((H, W)); amp = 1.0; tot = 0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        small = g.random((H // s + 2, W // s + 2))
        up = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W + 2 * s, H + 2 * s), Image.BICUBIC), float)[:H, :W] / 255
        out += up * amp; tot += amp; amp *= 0.5
    return out / tot

def blur(a, s):
    return nd.gaussian_filter(a, s)

yy, xx = np.mgrid[0:H, 0:W]

# ---- deep space: near-black with a cold, faint nebula
n1 = noise(700, 6, 1); n2 = noise(260, 5, 2)
neb = np.clip((n1 - 0.48) * 2.4, 0, 1) ** 1.8
img = np.zeros((H, W, 3)) + np.array([3, 4, 9])
img += neb[..., None] * np.array([16, 18, 40]) + np.clip(n2 - 0.55, 0, 1)[..., None] * np.array([10, 14, 28])

# ---- spiral galaxy seen slightly tilted: two log-spiral arms with dust lanes
# the whole map IS the galaxy: the disc reaches the frame, arms sweep through every region
cx, cy = W * 0.5, H * 0.52
ex = (xx - cx) / (W * 0.60); ey = (yy - cy) / (H * 0.80)
gr = np.sqrt(ex ** 2 + ey ** 2) + 1e-6
th = np.arctan2(ey, ex)
warp = 1.1 * (noise(300, 4, 9) - 0.5)
phase = 2 * (th - 1.15 * np.log(gr + 0.06)) + warp
arm = (0.5 + 0.5 * np.cos(phase)) ** 3.2
lane = (0.5 + 0.5 * np.cos(phase - 0.6)) ** 8
disc = np.clip(1.25 - gr, 0, 1) ** 0.9
clump = 0.7 + 0.6 * noise(90, 5, 11)
glow = disc * (0.10 + 0.90 * arm) * clump
img += glow[..., None] * np.array([66, 62, 100])
img += (disc * arm * np.clip(noise(40, 4, 12) - 0.52, 0, 1) * 2.6)[..., None] * np.array([80, 95, 150])  # blue star clouds
img += (disc * arm * np.clip(noise(55, 4, 14) - 0.6, 0, 1) * 2.0)[..., None] * np.array([130, 60, 90])   # pink HII knots
img *= (1 - 0.5 * lane * disc * (0.5 + noise(60, 4, 13)))[..., None]

# ---- territory: barely-there tint, a little stronger along the inside of the border
border = np.zeros((H, W), bool)
border[:, 1:] |= R[:, 1:] != R[:, :-1]; border[1:, :] |= R[1:, :] != R[:-1, :]
pborder = np.zeros((H, W), bool)
pborder[:, 1:] |= P[:, 1:] != P[:, :-1]; pborder[1:, :] |= P[1:, :] != P[:-1, :]
pborder &= ~nd.binary_dilation(border, iterations=3)
dist = nd.distance_transform_edt(~border)
colmap = np.zeros((H, W, 3))
for i, r in enumerate(REG):
    colmap[R == i] = COL[r]
unclaimed = R == REG.index("geo_bitinya")
tex = 0.75 + 0.5 * noise(120, 4, 3)
alpha = (0.07 + 0.20 * np.exp(-dist / 34.0)) * tex
alpha[unclaimed] *= 0.25
img = img * (1 - alpha[..., None]) + colmap * alpha[..., None] * 1.1

# ---- core: a broad warm bulge that hides the arm roots, no tiny swirl, no spotlight
core = np.exp(-(gr / 0.06) ** 2)
bulge = np.exp(-(gr / 0.17) ** 2)
img = img * (1 - 0.6 * bulge[..., None]) + bulge[..., None] * np.array([120, 100, 78]) * 0.6
img += core[..., None] * np.array([255, 232, 190]) * 0.38

# ---- stars: field stars everywhere, many more along the arms
field = np.zeros((H, W))
n = 22000
ys = rng.integers(0, H, n); xs = rng.integers(0, W, n)
field[ys, xs] = rng.random(n) ** 4
dens = disc * (0.15 + arm) * 0.03
armstars = (rng.random((H, W)) < dens) * rng.random((H, W)) ** 2 * 0.7
big = np.zeros((H, W)); m = 70
big[rng.integers(0, H, m), rng.integers(0, W, m)] = 1
halo = blur(big, 3.0) * 26 + blur(big, 1.0) * 5
st = np.clip(blur(field + armstars, 0.6) * 2.2 + halo, 0, 1.2)
tint = np.where((rng.random((H, W)) < 0.3)[..., None], np.array([255, 225, 190]), np.array([220, 232, 255]))
img += st[..., None] * tint

# ---- province lines: faint dotted hairlines
pl = blur(pborder.astype(float), 0.9)
img = img * (1 - pl[..., None] * 0.25) + pl[..., None] * np.clip(colmap * 0.9 + 40, 0, 255) * 0.25

# ---- region borders: thin crisp line in the region colour, small glow
bright = np.clip(colmap * 1.15 + 25, 0, 255)
b = border.astype(float)
halo_b = np.clip(blur(b, 6.0) * 7.0, 0, 1)
line = np.clip(blur(b, 1.3) * 2.8, 0, 1)
img += halo_b[..., None] * bright * 0.22
img = img * (1 - line[..., None] * 0.85) + line[..., None] * bright * 0.85

# ---- vignette and grade
v = 1 - 0.5 * (((xx - W / 2) / (W / 1.6)) ** 2 + ((yy - H / 2) / (H / 1.25)) ** 2)
img *= np.clip(v, 0.4, 1)[..., None]
img = np.clip(img, 0, 255).astype(np.uint8)
base = Image.fromarray(img)

# ---- hyperlanes and star-system markers (vector layer, drawn at 2x then downscaled)
cent = {}
for i, p in enumerate(prov):
    mask = P == i
    if not mask.any():
        continue
    dm = nd.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
    y, x = np.unravel_index(np.argmax(dm), dm.shape)
    cent[i] = (x, y)
area = np.bincount(P.ravel(), minlength=len(prov))
huge = set(np.nonzero(area > 4 * np.median(area[area > 0]))[0])  # e.g. the single-province Kayra: no lane fan
pairs = set()
a, b2 = P[:, 1:], P[:, :-1]
for u, w in zip(a[a != b2], b2[a != b2]):
    pairs.add((min(u, w), max(u, w)))
a, b2 = P[1:, :], P[:-1, :]
for u, w in zip(a[a != b2], b2[a != b2]):
    pairs.add((min(u, w), max(u, w)))

S = 2
lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
dr = ImageDraw.Draw(lay)
for u, w in pairs:
    if u not in cent or w not in cent or u in huge or w in huge:
        continue
    (x1, y1), (x2, y2) = cent[u], cent[w]
    same = R[y1, x1] == R[y2, x2]
    c = COL[REG[R[y1, x1]]] if same else (175, 195, 235)
    dr.line([(x1 * S, y1 * S), (x2 * S, y2 * S)], fill=c + (85 if same else 40,), width=2 * S)
med = np.median(area[area > 0])
glowpts = np.zeros((H, W))
for i, (x, y) in cent.items():
    c = COL[REG[R[y, x]]]
    X, Y = x * S, y * S
    if prov[i]["placeholder"]:
        r = 4 * S
        dr.ellipse([X - r, Y - r, X + r, Y + r], fill=(215, 222, 240, 170))
        glowpts[y, x] = 0.6
    else:
        k = float(np.clip(np.sqrt(area[i] / med), 0.85, 1.7))   # bigger realms get bigger stars
        r1, r2 = 15 * k * S, 5.5 * k * S
        dr.ellipse([X - r1, Y - r1, X + r1, Y + r1], outline=c + (230,), width=int(2.5 * S))
        dr.ellipse([X - r2, Y - r2, X + r2, Y + r2], fill=(255, 248, 232, 255))
        glowpts[y, x] = 2.2 * k
lay = lay.resize((W, H), Image.LANCZOS)
mk = np.asarray(lay).astype(float)
sysglow = np.clip(blur(glowpts, 14) * 900, 0, 1)
basef = np.asarray(base).astype(float) + sysglow[..., None] * np.array([255, 225, 185]) * 0.30
al = mk[..., 3:4] / 255.0
outf = basef * (1 - al) + mk[..., :3] * al
out = Image.fromarray(np.clip(outf, 0, 255).astype(np.uint8))
out = out.resize((1600, 720), Image.LANCZOS)
out.save(sys.argv[1], quality=88, optimize=True, progressive=True)

# province label positions (non-placeholder), in percent
if len(sys.argv) > 2:
    labs = {}
    for i, p in enumerate(prov):
        if p["placeholder"] or i not in cent:
            continue
        x, y = cent[i]
        labs[p["id"]] = [round(100 * x / W, 1), round(100 * y / H, 1), p["name"]]
    for i, r in enumerate(REG):
        dm = nd.distance_transform_edt(np.pad(R == i, 1))[1:-1, 1:-1]
        y, x = np.unravel_index(np.argmax(dm), dm.shape)
        labs[r] = [round(100 * x / W, 1), round(100 * y / H, 1), geo[r]["name"]]
    json.dump(labs, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("ok")
