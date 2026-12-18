"""Images du site, toutes tirées du vrai logo (src/logo-source.png, 2000 × 2000 sur fond noir ; « VI » remonté de
60 px au-dessus du trait par src/raise_vi.py, l'original est src/logo-source-original.png) :
- assets/bot-icon.png : le logo complet en 256 px (avatar du bot sur l'accueil) ;
- assets/logo-mark.png : les lettres « AI » seules, fond transparent (en-tête, pied de page, page 404) ;
- assets/logo.svg : la même chose en SVG (anciennes pages encore en cache) ;
- assets/favicon-32.png / favicon-64.png : les lettres sur fond noir (onglet du navigateur) ;
- assets/icon-192.png : le logo complet (raccourci sur téléphone, logo pour Google) ;
- assets/og-fr.png / og-en.png : aperçus de partage 1200 × 630.
Usage : python src/make_images.py"""
import base64
import io
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
SOURCE = os.path.join(ROOT, "src", "logo-source.png")
FONTS = r"C:\Windows\Fonts"
MARK_BOX = (372, 445, 1586, 1270)          # lettres « AI » et leur halo, sans le trait ni « AUTOMOD »
LOGO_BOX = (300, 330, 1700, 1650)          # lettres + trait + « AUTOMOD » + le début des circuits


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def gradient(w, h, stops, horizontal=True):
    """Dégradé linéaire entre plusieurs couleurs (stops = [(pos 0-1, (r, g, b)), …])."""
    n = w if horizontal else h
    t = np.linspace(0, 1, n)
    line = np.zeros((n, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = ((t[m] - p0) / max(1e-9, p1 - p0))[:, None]
        line[m] = np.array(c0) + (np.array(c1) - np.array(c0)) * k
    arr = np.repeat(line[None, :, :], h, 0) if horizontal else np.repeat(line[:, None, :], w, 1)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


GRAD = [(0, (143, 140, 240)), (.55, (228, 132, 200)), (1, (244, 183, 173))]


def unblack(img: Image.Image, drop_circuits: bool) -> Image.Image:
    """Le logo est dessiné sur du noir : on retrouve chaque couleur et sa transparence (le halo reste un halo).
    `drop_circuits` : retire les lignes de circuit (gris très sombre), illisibles en petit."""
    a = np.asarray(img.convert("RGB")).astype(np.float64)
    mx = a.max(2)
    alpha = mx / 255
    rgb = np.where(mx[..., None] > 0, a * 255 / np.maximum(mx, 1)[..., None], 0)
    if drop_circuits:
        sat = mx - a.min(2)
        alpha = np.where((mx <= 26) & (sat < 22), 0, alpha)
    out = np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def source() -> Image.Image:
    return Image.open(SOURCE).convert("RGB")


def mark(height: int) -> Image.Image:
    """Lettres « AI » seules, fond transparent, à la hauteur voulue."""
    m = unblack(source().crop(MARK_BOX), drop_circuits=True)
    w = round(m.width * height / m.height)
    return m.resize((w, height), Image.LANCZOS)


def on_black(size: int, fill: float = .86) -> Image.Image:
    """Les lettres centrées sur un carré noir (icône d'onglet)."""
    bg = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    m = unblack(source().crop(MARK_BOX), drop_circuits=True)
    w = round(size * fill)
    h = round(m.height * w / m.width)
    bg.alpha_composite(m.resize((w, h), Image.LANCZOS), ((size - w) // 2, (size - h) // 2))
    return bg.convert("RGB")


def svg_of(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {img.width} {img.height}"><image width="{img.width}" height="{img.height}" '
            f'href="data:image/png;base64,{data}" xlink:href="data:image/png;base64,{data}"/></svg>')


def icons():
    mark(96).save(os.path.join(A, "logo-mark.png"), optimize=True)
    with open(os.path.join(A, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(svg_of(mark(96)))
    on_black(32).save(os.path.join(A, "favicon-32.png"), optimize=True)
    on_black(64).save(os.path.join(A, "favicon-64.png"), optimize=True)
    # Google n'affiche que des icônes de 48 px ou d'un multiple de 48 (48, 96, 144…) : sans elles, il garde l'ancienne
    for n in (48, 96, 144):
        on_black(n).save(os.path.join(A, f"favicon-{n}.png"), optimize=True)
    # /favicon.ico à la racine : demandé par défaut par les navigateurs et les robots
    on_black(256).save(os.path.join(ROOT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    source().crop(LOGO_BOX).resize((192, 192), Image.LANCZOS).save(os.path.join(A, "icon-192.png"), optimize=True)
    source().resize((256, 256), Image.LANCZOS).save(os.path.join(A, "bot-icon.png"), optimize=True)


def og(lang):
    W, H = 1200, 630
    img = gradient(W, H, [(0, (22, 10, 36)), (1, (11, 6, 18))], horizontal=False).convert("RGBA")
    # Le logo complet à droite (circuits gardés, très discrets sur le fond)
    logo = unblack(source().crop(LOGO_BOX), drop_circuits=False).resize((470, 470), Image.LANCZOS)
    img.alpha_composite(logo, (W - 470 - 30, (H - 470) // 2))
    d = ImageDraw.Draw(img)
    lines = {"fr": ["Le bot de modération", "Discord qui fait la", "différence entre une", "vanne et une insulte"],
             "en": ["The Discord", "moderation bot that", "knows a joke", "from an insult"]}[lang]
    f1 = font("segoeuib.ttf", 52)
    y = 92
    for i, line in enumerate(lines):
        if i < 2:
            d.text((60, y), line, font=f1, fill=(255, 255, 255))
        else:                                  # fin de la phrase en dégradé (texte → masque)
            mask = Image.new("L", (W, 70), 0)
            ImageDraw.Draw(mask).text((60, 0), line, font=f1, fill=255)
            img.paste(gradient(W, 70, GRAD), (0, y), mask)
        y += 66
    tags = {"fr": ["Anti-raid · Anti-nuke · Captcha", "IA · Logs · Gratuit"],
            "en": ["Anti-raid · Anti-nuke · Captcha", "AI · Logs · Free"]}[lang]
    for i, t in enumerate(tags):
        d.text((60, 392 + i * 38), t, font=font("segoeui.ttf", 28), fill=(169, 155, 189))
    d.text((60, 520), "aiautomod.com", font=font("segoeuib.ttf", 30), fill=(228, 132, 200))
    img.convert("RGB").save(os.path.join(A, f"og-{lang}.png"), optimize=True)


if __name__ == "__main__":
    icons()
    og("fr")
    og("en")
    print("logo-mark.png, logo.svg, favicon-32.png, favicon-64.png, icon-192.png, og-fr.png, og-en.png")
