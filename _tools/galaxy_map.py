"""Render a stylised DOMINION galaxy map from the province map. Usage: python galaxy_map.py OUT.jpg [labels.json]"""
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
COL = {  # brighter, more saturated than the data colours
    "geo_kayra": (235, 64, 52), "geo_kimeria": (240, 170, 60), "geo_vasilis": (70, 140, 255),
    "geo_hayberdia": (60, 210, 140), "geo_anahrat": (175, 100, 255), "geo_bitinya": (120, 125, 140)}

src = np.asarray(Image.open(D + "province_map.png").convert("RGB")).astype(np.int32)
H, W, _ = src.shape
key = (src[..., 0] << 16) | (src[..., 1] << 8) | src[..., 2]
P = np.full((H, W), -1, np.int32)
R = np.full((H, W), -1, np.int32)
for i, p in enumerate(prov):
    c = int(p["idColor"][1:], 16)
    m = key == c
    P[m] = i
    R[m] = REG.index(root(p["geoRegion"]))
# unmatched pixels (antialiasing): nearest labelled pixel
miss = P < 0
if miss.any():
    idx = nd.distance_transform_edt(miss, return_distances=False, return_indices=True)
    P = P[idx[0], idx[1]]; R = R[idx[0], idx[1]]
# smooth jagged edges a little with a majority filter on regions
R = nd.median_filter(R, size=5)
P = nd.median_filter(P, size=5)

def noise(scale, octaves=5, seed=0):
    g = np.random.default_rng(seed)
    out = np.zeros((H, W)); amp = 1.0; tot = 0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        small = g.random((H // s + 2, W // s + 2))
        up = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W + 2 * s, H + 2 * s), Image.BICUBIC), float)[:H, :W] / 255
        out += up * amp; tot += amp; amp *= 0.5
    return out / tot

# ---- background: deep space with faint nebula
n1 = noise(380, 6, 1); n2 = noise(160, 5, 2)
neb = np.clip((n1 - 0.45) * 2.2, 0, 1) ** 1.6
img = np.zeros((H, W, 3))
img += np.array([4, 6, 12])
img += neb[..., None] * np.array([30, 26, 60]) + np.clip(n2 - 0.5, 0, 1)[..., None] * np.array([18, 22, 40])

# ---- galaxy disc: soft elliptical body, bright core and spiral dust lanes
yy, xx = np.mgrid[0:H, 0:W]
cx, cy = W * 0.5, H * 0.55
ex = (xx - cx) / (W * 0.50); ey = (yy - cy) / (H * 0.62)
gr = np.sqrt(ex ** 2 + ey ** 2) + 1e-6
th = np.arctan2(ey, ex)
disc = np.clip(1.15 - gr, 0, 1) ** 1.3
arms = 0.5 + 0.5 * np.cos(2 * (th - 2.6 * np.log(gr + 0.05)) + 1.6 * noise(140, 4, 9))
dust = disc * (0.35 + 0.65 * arms) * (0.6 + 0.8 * noise(60, 5, 11))
img += dust[..., None] * np.array([46, 40, 58])
core = np.exp(-(gr / 0.16) ** 2)

# ---- territory: colour strongest near the border, fading inward, textured by noise
border = np.zeros((H, W), bool)
border[:, 1:] |= R[:, 1:] != R[:, :-1]; border[1:, :] |= R[1:, :] != R[:-1, :]
pborder = np.zeros((H, W), bool)
pborder[:, 1:] |= P[:, 1:] != P[:, :-1]; pborder[1:, :] |= P[1:, :] != P[:-1, :]
pborder &= ~nd.binary_dilation(border, iterations=2)
dist = nd.distance_transform_edt(~border)
tex = 0.65 + 0.7 * noise(90, 5, 3)
colmap = np.zeros((H, W, 3))
for i, r in enumerate(REG):
    colmap[R == i] = COL[r]
unclaimed = R == REG.index("geo_bitinya")
rim = np.clip(1.4 - gr, 0.6, 1)
alpha = (0.12 + 0.17 * np.exp(-dist / 45.0)) * tex * rim
alpha[unclaimed] *= 0.35
img = img * (1 - alpha[..., None]) + colmap * alpha[..., None] + colmap * (alpha[..., None] * 0.25)
img += core[..., None] * np.array([255, 220, 175]) * 0.75 + np.exp(-(gr / 0.33) ** 2)[..., None] * np.array([80, 66, 58]) * 0.7

# ---- stars (drawn before borders so lines stay crisp)
def blur(a, s):
    return nd.gaussian_filter(a, s)
stars = np.zeros((H, W))
n = 9000
ys = rng.integers(0, H, n); xs = rng.integers(0, W, n)
stars[ys, xs] = rng.random(n) ** 3 * 1.0
big = np.zeros((H, W))
m = 90
ys2 = rng.integers(0, H, m); xs2 = rng.integers(0, W, m)
big[ys2, xs2] = 1
halo = blur(big, 2.5) * 30 + blur(big, 0.8) * 4
dense = (rng.random((H, W)) < 0.012 * disc + 0.002) * rng.random((H, W)) * 0.45
st = np.clip(stars + halo + dense, 0, 1.2)
img += st[..., None] * np.array([235, 235, 255])

# ---- borders: region lines glow in their colour, province lines are faint
bl = border.astype(float) * np.clip(1.45 - gr, 0.75, 1)
glow_wide = blur(bl, 7) * 7.0
glow = blur(bl, 1.7) * 2.2
core = blur(bl, 0.6)
bright = np.clip(colmap * 1.25 + 30, 0, 255)
img += (glow_wide * 0.35)[..., None] * bright * 0.6
img = img * (1 - np.clip(glow, 0, 1)[..., None] * 0.7) + np.clip(glow, 0, 1)[..., None] * bright * 0.95
img += np.clip(core, 0, 1)[..., None] * np.array([255, 240, 210]) * 0.35
pb = blur(pborder.astype(float), 0.8)
img = img * (1 - pb[..., None] * 0.35) + pb[..., None] * bright * 0.35

# ---- vignette and grade
v = 1 - 0.55 * (((xx - W / 2) / (W / 1.7)) ** 2 + ((yy - H / 2) / (H / 1.3)) ** 2)
img *= np.clip(v, 0.35, 1)[..., None]
img = np.clip(img, 0, 255).astype(np.uint8)
out = Image.fromarray(img)
out = out.resize((1600, 720), Image.LANCZOS)
out.save(sys.argv[1], quality=86, optimize=True, progressive=True)

# province label positions (non-placeholder), in percent
if len(sys.argv) > 2:
    labs = {}
    for i, p in enumerate(prov):
        if p["placeholder"]:
            continue
        ys_, xs_ = np.nonzero(P == i)
        if len(xs_) == 0:
            continue
        # point deepest inside the province
        dm = nd.distance_transform_edt(np.pad(P == i, 1))[1:-1, 1:-1]
        y, x = np.unravel_index(np.argmax(dm), dm.shape)
        labs[p["id"]] = [round(100 * x / W, 1), round(100 * y / H, 1), p["name"]]
    for i, r in enumerate(REG):
        dm = nd.distance_transform_edt(np.pad(R == i, 1))[1:-1, 1:-1]
        y, x = np.unravel_index(np.argmax(dm), dm.shape)
        labs[r] = [round(100 * x / W, 1), round(100 * y / H, 1), geo[r]["name"]]
    json.dump(labs, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("ok")
