"""Logo AI Automod : « VI » remonté au-dessus du trait (src/logo-source.png = résultat de « 1@60 »).
Usage : python src/raise_vi.py src/logo-source-original.png <dossier de sortie> 1@60

1. Le fond (puce + pattes de circuit) est reconstruit derrière les lettres grâce à sa symétrie (quarts de tour,
   puis miroirs) : on obtient la puce complète.
2. Les lettres avec leur halo (sans les bouts de circuit qui transparaissaient dedans), le trait et « AUTOMOD »
   sont reposés, le « VI » réduit. Comme sur l'original, les circuits s'arrêtent avant le halo (zone noire)."""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import distance_transform_edt as edt

SRC, OUT = sys.argv[1], sys.argv[2]
# « 0.8 » = VI réduit à 80 % (groupe recentré) ; « 1@50 » = VI d'origine remonté de 50 px, trait et texte en place
SCALES = [(float(x.split("@")[0]), float(x.split("@")[1]) if "@" in x else None) for x in sys.argv[3:]] or [(0.8, None)]
KNOCK = 40                                   # zone noire de l'original entre le halo et les circuits (px)

a = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float64)
mx = a.max(2); sat = mx - a.min(2)
glow = sat >= 1                              # lettres + halo coloré
white = (mx > 40) & ((sat < 1) | ((np.arange(2000)[:, None] >= 1338) & (sat < 60)))   # trait + « AUTOMOD »
hole = (edt(~glow) <= KNOCK + 8) | (edt(~white) <= 7)

def T(img, k):
    r = np.rot90(img, k % 4)
    return r[:, ::-1] if k >= 4 else r

B = np.where(hole, 0, mx)
left = hole.copy()
for group in ((1, 2, 3), (4, 5, 6, 7)):
    acc = np.zeros(B.shape); n = np.zeros(B.shape)
    for k in group:
        img, h = T(B, k), T(hole, k)
        ok = left & ~h
        acc[ok] += img[ok]; n[ok] += 1
    f = n > 0
    B[f] = acc[f] / n[f]
    left &= ~f
B[left] = 0
B[hole & (B < 9)] = 0
# comme sur l'original, les circuits n'atteignent pas le centre : la partie reconstruite s'estompe en 45 px
B *= np.clip(1 - edt(hole) / 45, 0, 1)
Image.fromarray(B.clip(0, 255).astype(np.uint8)).save(f"{OUT}/fond.png")
print("pixels sans symétrique visible :", int(left.sum()))

# Lettres + halo : on retire le gris des circuits qui transparaissait dans le halo pâle
g = np.clip(mx - (mx - a.min(2)) / 0.71, 0, 30) * (mx < 100)
G = np.clip(a - g[..., None], 0, 255)
G[(edt(~white) <= 4) | (np.arange(2000)[:, None] >= 1338)] = 0     # jamais de morceau du trait d'origine
Ga = G.max(2) / 255
Gc = np.where(Ga[..., None] > 0, G / np.maximum(Ga, 1e-6)[..., None], 0)
vi_layer = Image.fromarray(np.dstack([Gc, Ga * 255]).clip(0, 255).astype(np.uint8), "RGBA")
txt_a = np.clip((mx - 30) / 225, 0, 1) * white
tx_layer = Image.fromarray(np.dstack([np.full_like(a, 255), txt_a * 255]).clip(0, 255).astype(np.uint8), "RGBA")

VI_BOX = (406, 534, 1560, 1303)              # lettres colorées (sans halo)
TXT_BOX = (540, 1344, 1460, 1475)            # trait + « AUTOMOD »
M = 90
vi = vi_layer.crop((VI_BOX[0] - M, VI_BOX[1] - M, VI_BOX[2] + M, VI_BOX[3] + M))
txt = tx_layer.crop((TXT_BOX[0] - 6, TXT_BOX[1] - 6, TXT_BOX[2] + 6, TXT_BOX[3] + 6))
gap = TXT_BOX[1] - VI_BOX[3]
center_y = (VI_BOX[1] + TXT_BOX[3]) / 2
vi_cx = (VI_BOX[0] + VI_BOX[2]) / 2

for s, dy in SCALES:
    vh = (VI_BOX[3] - VI_BOX[1]) * s
    top = center_y - (vh + gap + (TXT_BOX[3] - TXT_BOX[1])) / 2
    if dy is not None:                       # le trait et « AUTOMOD » ne bougent pas, seul le VI monte
        top = TXT_BOX[1] - gap - vh - dy
    v = vi.resize((round(vi.width * s), round(vi.height * s)), Image.LANCZOS)
    cx = 1000 + (vi_cx - 1000) * s
    vpos = (round(cx - (vi_cx - VI_BOX[0] + M) * s), round(top - M * s))
    tpos = (TXT_BOX[0] - 6, TXT_BOX[1] - 6) if dy is not None else (TXT_BOX[0] - 6, round(top + vh + gap - 6))
    # zone noire autour des nouvelles lettres (comme l'original) et autour du trait + texte
    zone = np.zeros((2000, 2000), bool)
    va = np.asarray(v)[..., 3] > 2
    zone[vpos[1]:vpos[1] + va.shape[0], vpos[0]:vpos[0] + va.shape[1]] |= va
    near_v = edt(~zone) <= KNOCK * s
    tz = np.zeros((2000, 2000), bool); tz[tpos[1]:tpos[1] + txt.height, tpos[0]:tpos[0] + txt.width] = True
    tz &= np.asarray(Image.new("L", (1, 1)))[0, 0] == 0  # garde la forme
    near_t = np.zeros_like(tz)
    tw = np.asarray(txt)[..., 3] > 40
    near_t[tpos[1]:tpos[1] + tw.shape[0], tpos[0]:tpos[0] + tw.shape[1]] = tw
    near_t = edt(~near_t) <= 10
    # le trait : une bande sans circuit juste au-dessus et au-dessous
    ly = tpos[1] + 6
    near_t[ly - 14:ly + 28, TXT_BOX[0]:TXT_BOX[2]] = True
    if dy is not None:                       # espace propre entre le bas des lettres et le trait
        near_t[round(top + vh):ly + 28, TXT_BOX[0] - 20:TXT_BOX[2] + 20] = True
    mask = np.asarray(Image.fromarray(((near_v | near_t) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))) / 255
    bg = Image.fromarray(np.repeat((B * (1 - mask))[..., None], 3, 2).clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    bg.alpha_composite(v, vpos)
    bg.alpha_composite(txt, tpos)
    name = f"logo-{round(s * 100)}" + (f"-haut{round(dy)}" if dy is not None else "")
    bg.convert("RGB").save(f"{OUT}/{name}.png", optimize=True)
    print("ok", s)
