"""ROcat cursor pack v2: simple, clean 'sticker' cursors in 12 colours.

Every shape is flat-filled with a soft outline so it reads on any background.
Roblox centres the cursor image on the mouse, so centred shapes sit on the
centre and arrows put their tip exactly at (32, 32).
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path("ui/mods/cursors")
OUT_SL = Path("ui/mods/shiftlock")
SS = 8
N = 64

COLORS = [  # id, name, fill
    ("pink", "Pink", (255, 126, 182)),
    ("rose", "Rose", (255, 92, 138)),
    ("peach", "Peach", (255, 171, 122)),
    ("butter", "Butter", (255, 214, 106)),
    ("mint", "Mint", (95, 224, 176)),
    ("sky", "Sky", (110, 195, 255)),
    ("blue", "Blue", (59, 130, 246)),
    ("lavender", "Lavender", (183, 156, 255)),
    ("purple", "Purple", (147, 81, 235)),
    ("white", "White", (255, 255, 255)),
    ("gray", "Gray", (154, 163, 181)),
    ("black", "Black", (27, 24, 32)),
]


def lum(c):
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255


def outline_for(c):
    return (42, 34, 48, 255) if lum(c) > 0.95 else (255, 255, 255, 255)


def detail_for(c):
    """Eyes/nose colour drawn on top of a filled shape."""
    return (255, 255, 255, 255) if lum(c) < 0.45 else (58, 36, 56, 255)


def P(x):
    return x * SS


def W(x):
    return max(1, int(round(x * SS)))


# ------------------------------------------------------------------ shapes
# Each shape draws itself as a mask (white) at a given grow amount (for the outline),
# plus optional details drawn after filling.

def _head(d, g, cx=32, cy=33, r=11):
    # rounded head with two soft ears
    d.polygon([(P(cx - r + 1 - g), P(cy - 2)), (P(cx - r + 2 - g * .4), P(cy - r - 6 - g * 1.3)), (P(cx - 3), P(cy - r + 1 - g))], fill=255)
    d.polygon([(P(cx + r - 1 + g), P(cy - 2)), (P(cx + r - 2 + g * .4), P(cy - r - 6 - g * 1.3)), (P(cx + 3), P(cy - r + 1 - g))], fill=255)
    d.ellipse([P(cx - r - g), P(cy - r + 1 - g), P(cx + r + g), P(cy + r - 1 + g)], fill=255)


def happy_eyes(d, col, cx=32, cy=33, w=2.1):
    for ex in (cx - 4.8, cx + 4.8):
        d.line([P(ex - 3), P(cy + 1.2), P(ex), P(cy - 1.8), P(ex + 3), P(cy + 1.2)], fill=col, width=W(w), joint="curve")


def nose(d, col, cx=32, cy=36):
    d.polygon([(P(cx - 1.5), P(cy)), (P(cx + 1.5), P(cy)), (P(cx), P(cy + 1.7))], fill=col)


def s_kitty(d, g, det=None):
    if not det:
        _head(d, g)
    else:
        happy_eyes(d, det)
        nose(d, det)


def s_kitty_sleepy(d, g, det=None):
    if not det:
        _head(d, g)
    else:
        for ex in (27.4, 36.6):
            d.line([P(ex - 2.8), P(33), P(ex + 2.8), P(33)], fill=det, width=W(2.1))
        nose(d, det)


def s_kitty_wink(d, g, det=None):
    if not det:
        _head(d, g)
    else:
        d.line([P(24.2), P(34.2), P(27.2), P(31.2), P(30.2), P(34.2)], fill=det, width=W(2.1), joint="curve")
        d.ellipse([P(34.6), P(30.4), P(39.2), P(35)], fill=det)
        nose(d, det)


def s_kitty_silhouette(d, g, det=None):
    _head(d, g)


def s_meow(d, g, det=None):
    """=^.^=  : happy eyes, a dot nose and whiskers, like the keyboard face."""
    w = 2.6 + g * 2
    for ex in (25.6, 38.4):                  # ^ ^
        d.line([P(ex - 4), P(34.5), P(ex), P(28.5), P(ex + 4), P(34.5)], fill=255, width=W(w), joint="curve")
    r = 1.8 + g                              # .
    d.ellipse([P(32 - r), P(36.5 - r), P(32 + r), P(36.5 + r)], fill=255)
    for sx in (-1, 1):                       # = =
        for yy in (29.5, 35):
            d.line([P(32 + sx * 15), P(yy), P(32 + sx * 20.5), P(yy)], fill=255, width=W(w))


def s_paw(d, g, det=None):
    d.ellipse([P(24 - g), P(31 - g), P(40 + g), P(44 + g)], fill=255)
    for cx, cy, r in ((22.5, 27, 3.6), (28.4, 22.6, 3.8), (35.6, 22.6, 3.8), (41.5, 27, 3.6)):
        d.ellipse([P(cx - r - g), P(cy - r - g), P(cx + r + g), P(cy + r + g)], fill=255)


def s_fish(d, g, det=None):
    if det:
        d.ellipse([P(23.4), P(29.6), P(26.2), P(32.4)], fill=det)
        return
    d.ellipse([P(19 - g), P(26 - g), P(39 + g), P(38 + g)], fill=255)
    d.polygon([(P(36), P(32)), (P(46 + g), P(25 - g)), (P(44 + g * .5), P(32)), (P(46 + g), P(39 + g))], fill=255)


def s_fishbone(d, g, det=None):
    w = 2 + g * 2
    d.line([P(22), P(32), P(42), P(32)], fill=255, width=W(w))
    for x in (27, 32, 37):
        d.line([P(x), P(26.5), P(x), P(37.5)], fill=255, width=W(w))
    d.ellipse([P(15 - g), P(27 - g), P(24 + g), P(37 + g)], fill=255)
    d.polygon([(P(41), P(32)), (P(48 + g), P(26 - g)), (P(48 + g), P(38 + g))], fill=255)


def s_yarn(d, g, det=None):
    if not det:
        d.ellipse([P(21 - g), P(21 - g), P(43 + g), P(43 + g)], fill=255)
    else:
        for a0, a1, box in ((200, 340, (22, 18, 40, 38)), (20, 160, (24, 27, 44, 47)), (250, 30, (16, 24, 36, 44))):
            d.arc([P(box[0]), P(box[1]), P(box[2]), P(box[3])], a0, a1, fill=det, width=W(1.6))


def s_treat(d, g, det=None):
    """A round cookie treat."""
    if not det:
        r = 10.5 + g
        d.ellipse([P(32 - r), P(32 - r), P(32 + r), P(32 + r)], fill=255)
    else:
        for x, y, r in ((27.5, 28.5, 1.7), (35.5, 27.5, 1.4), (37, 34.5, 1.8), (29, 36.5, 1.5), (32.5, 32, 1.2)):
            d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=det)


def s_heart(d, g, det=None):
    pts = []
    for i in range(160):
        t = i / 160 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        k = 0.7 + g * 0.06
        pts.append((P(32 + x * k), P(31.5 + y * k)))
    d.polygon(pts, fill=255)


def _star(d, g, points, r1, r2, rot=-math.pi / 2):
    pts = []
    for i in range(points * 2):
        r = (r1 if i % 2 == 0 else r2) + g
        a = rot + i * math.pi / points
        pts.append((P(32 + r * math.cos(a)), P(32 + r * math.sin(a))))
    d.polygon(pts, fill=255)


def s_star(d, g, det=None):
    _star(d, g, 5, 12, 5.4)


def s_sparkle(d, g, det=None):
    _star(d, g, 4, 13, 3.4)


def s_arrow(d, g, det=None):
    # clean rounded arrow, tip at the centre
    pts = [(32, 32), (32, 50), (36.6, 45.8), (39.8, 52.6), (42.8, 51.2), (39.8, 44.6), (45.6, 44.2)]
    if g:
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        pts = [(x + (x - cx) / max(abs(x - cx) + abs(y - cy), 1) * g * 1.3, y + (y - cy) / max(abs(x - cx) + abs(y - cy), 1) * g * 1.3) for x, y in pts]
    d.polygon([(P(x), P(y)) for x, y in pts], fill=255)


def s_pointer(d, g, det=None):
    pts = [(32, 32), (32, 48.5), (37, 44), (44.5, 44)]
    if g:
        pts = [(32 - g * .5, 32 - g * 1.3), (32 - g * .5, 48.5 + g * 1.2), (37, 44.5 + g), (44.5 + g * 1.3, 44 + g * .4)]
    d.polygon([(P(x), P(y)) for x, y in pts], fill=255)


def s_dot(d, g, det=None):
    r = 4.2 + g
    d.ellipse([P(32 - r), P(32 - r), P(32 + r), P(32 + r)], fill=255)


def s_ring(d, g, det=None):
    r = 7
    d.ellipse([P(32 - r - g), P(32 - r - g), P(32 + r + g), P(32 + r + g)], outline=255, width=W(2.6 + g * 2))


def s_plus(d, g, det=None):
    w = 2.4 + g * 2
    d.line([P(32), P(23 - g), P(32), P(41 + g)], fill=255, width=W(w))
    d.line([P(23 - g), P(32), P(41 + g), P(32)], fill=255, width=W(w))


def s_gap(d, g, det=None):
    w = 2.4 + g * 2
    for x1, y1, x2, y2 in ((32, 22, 32, 28.5), (32, 35.5, 32, 42), (22, 32, 28.5, 32), (35.5, 32, 42, 32)):
        d.line([P(x1 - (g if x1 == x2 else 0) * 0), P(y1), P(x2), P(y2)], fill=255, width=W(w))
    d.ellipse([P(31 - g * .6), P(31 - g * .6), P(33 + g * .6), P(33 + g * .6)], fill=255)


def s_diamond(d, g, det=None):
    r = 6.5 + g * 1.4
    d.polygon([(P(32), P(32 - r)), (P(32 + r), P(32)), (P(32), P(32 + r)), (P(32 - r), P(32))], fill=255)


SHAPES = [
    # id, name, group, fn, has details
    ("kitty", "Kitty", "Cat faces", s_kitty, True),
    ("meow", "=^.^=", "Cat faces", s_meow, False),
    ("sleepy", "Sleepy", "Cat faces", s_kitty_sleepy, True),
    ("wink", "Wink", "Cat faces", s_kitty_wink, True),
    ("catshape", "Cat head", "Cat faces", s_kitty_silhouette, False),
    ("paw", "Paw", "Treats & toys", s_paw, False),
    ("fish", "Fish", "Treats & toys", s_fish, True),
    ("bone", "Fish bone", "Treats & toys", s_fishbone, False),
    ("treat", "Cookie", "Treats & toys", s_treat, True),
    ("yarn", "Yarn", "Treats & toys", s_yarn, True),
    ("heart", "Heart", "Treats & toys", s_heart, False),
    ("star", "Star", "Treats & toys", s_star, False),
    ("sparkle", "Sparkle", "Treats & toys", s_sparkle, False),
    ("arrow", "Arrow", "Classic", s_arrow, False),
    ("pointer", "Pointer", "Classic", s_pointer, False),
    ("dot", "Dot", "Crosshairs", s_dot, False),
    ("ring", "Ring", "Crosshairs", s_ring, False),
    ("plus", "Cross", "Crosshairs", s_plus, False),
    ("gap", "Gap", "Crosshairs", s_gap, False),
    ("diamond", "Diamond", "Crosshairs", s_diamond, False),
]
SHIFTLOCK_SHAPES = ["dot", "ring", "plus", "gap", "diamond", "kitty", "meow", "paw", "heart", "star", "sparkle", "fish"]


HD = 256  # preview size shown inside ROcat (the game file stays 64x64)


def finish(img):
    """Big supersampled drawing -> (64px game cursor, 256px crisp preview), both with a soft shadow."""
    out = []
    for size in (N, HD):
        k = size / N
        im = img.resize((size, size), Image.LANCZOS)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(1.4 * k)).point(lambda v: int(v * .35)))
        base = Image.new("RGBA", im.size, (0, 0, 0, 0))
        base.alpha_composite(sh, (0, max(1, round(k))))
        base.alpha_composite(im)
        out.append(base)
    return tuple(out)


def save_pair(pair, folder, iid):
    game, hd = pair
    game.save(folder / f"{iid}.png", optimize=True)
    (folder / "hd").mkdir(exist_ok=True)
    hd.save(folder / "hd" / f"{iid}.png", optimize=True)
    return f"mods/{folder.name}/hd/{iid}.png"


THIN = {"s_meow", "s_fishbone", "s_ring", "s_plus", "s_gap"}


def render(fn, color, has_det, scale=1.0, outline_w=1.7):
    if fn.__name__ in THIN:
        outline_w = min(outline_w, 0.75)
    big = N * SS
    fill = color + (255,)
    ol = outline_for(color)
    # outline mask (grown shape) and fill mask
    m_out = Image.new("L", (big, big), 0)
    fn(ImageDraw.Draw(m_out), outline_w)
    m_in = Image.new("L", (big, big), 0)
    fn(ImageDraw.Draw(m_in), 0)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    img.paste(Image.new("RGBA", (big, big), ol), (0, 0), m_out)
    img.paste(Image.new("RGBA", (big, big), fill), (0, 0), m_in)
    if has_det:
        fn(ImageDraw.Draw(img), 0, detail_for(color))
        # details may draw on the 'fill' mask area only; redraw outline ring is untouched
    if scale != 1.0:
        s = int(big * scale)
        small = img.resize((s, s), Image.LANCZOS)
        img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        img.alpha_composite(small, ((big - s) // 2, (big - s) // 2))
    return finish(img)


# ================================================================== seasonal (multi-colour)
def _poly(d, pts, col):
    d.polygon([(P(x), P(y)) for x, y in pts], fill=col)


def _ell(d, x0, y0, x1, y1, col, g=0):
    d.ellipse([P(x0 - g), P(y0 - g), P(x1 + g), P(y1 + g)], fill=col)


def z_pumpkin(d, g, c):
    m = c is None
    body, rib, stem, face = (255,) * 4 if m else (c["body"], c["rib"], c["stem"], c["face"])
    d.rounded_rectangle([P(30.4 - g), P(19 - g), P(33.6 + g), P(26)], radius=P(1), fill=stem)
    _ell(d, 19, 24, 35, 43, body, g)
    _ell(d, 29, 24, 45, 43, body, g)
    _ell(d, 24, 23.5, 40, 43.5, body, g)
    if not m:
        d.line([P(32), P(25), P(32), P(42.5)], fill=rib, width=W(1.2))
        _poly(d, [(25.5, 32), (29, 32), (27.25, 28.6)], face)
        _poly(d, [(35, 32), (38.5, 32), (36.75, 28.6)], face)
        d.line([P(26), P(36.5), P(29), P(38.6), P(32), P(36.6), P(35), P(38.6), P(38), P(36.5)], fill=face, width=W(1.6), joint="curve")


def z_ghost(d, g, c):
    m = c is None
    body, eye = (255, 255) if m else (c["body"], c["eye"])
    pts = [(22 - g, 46 + g), (22 - g, 31)]
    for i in range(41):
        a = math.pi + i / 40 * math.pi
        pts.append((32 + (10 + g) * math.cos(a), 31 + (11 + g) * math.sin(a)))
    pts += [(42 + g, 46 + g), (38.6, 42.6), (35.3, 46 + g), (32, 42.6), (28.7, 46 + g), (25.4, 42.6)]
    _poly(d, pts, body)
    if not m:
        _ell(d, 26.4, 28.6, 29.6, 33.4, eye)
        _ell(d, 34.4, 28.6, 37.6, 33.4, eye)
        _ell(d, 30.6, 35.4, 33.4, 38.6, eye)


def z_bat(d, g, c):
    col = 255 if c is None else c["body"]
    pts = [(32, 27), (34.5, 24), (35.5, 28), (40, 26), (48 + g, 25 - g), (46, 32), (43, 31), (41, 36), (37, 33),
           (32, 40 + g), (27, 33), (23, 36), (21, 31), (18, 32), (16 - g, 25 - g), (24, 26), (28.5, 28), (29.5, 24)]
    if g:
        cx, cy = 32, 30
        pts = [(x + (x - cx) * g * .09, y + (y - cy) * g * .12) for x, y in pts]
    _poly(d, pts, col)
    if c is not None:
        _ell(d, 29.6, 28.6, 31.2, 30.2, c["eye"])
        _ell(d, 32.8, 28.6, 34.4, 30.2, c["eye"])


def z_candycorn(d, g, c):
    m = c is None
    pts = [(32, 19 - g * 1.6), (42 + g, 43 + g * .6), (22 - g, 43 + g * .6)]
    if m:
        _poly(d, pts, 255)
        d.rounded_rectangle([P(22 - g), P(38), P(42 + g), P(44.5 + g)], radius=P(3 + g), fill=255)
        return
    _poly(d, pts, c["top"])
    _poly(d, [(27.2, 31.4), (36.8, 31.4), (41.2, 41.6), (22.8, 41.6)], c["mid"])
    d.rounded_rectangle([P(22), P(38), P(42), P(44.5)], radius=P(3), fill=c["base"])


def z_witchhat(d, g, c):
    m = c is None
    hat, band = (255, 255) if m else (c["hat"], c["band"])
    _poly(d, [(33 + g * .4, 17 - g * 1.6), (40 + g, 39), (24 - g, 39)], hat)
    d.ellipse([P(16 - g), P(36 - g), P(48 + g), P(44 + g)], fill=hat)
    if not m:
        _poly(d, [(25.7, 34), (38.4, 34), (39.2, 37.4), (24.8, 37.4)], band)


def z_egg(d, g, c):
    m = c is None
    if m:
        d.ellipse([P(23 - g), P(19 - g), P(41 + g), P(45 + g)], fill=255)
        return
    d.ellipse([P(23), P(19), P(41), P(45)], fill=c["body"])
    zz = [(23.6, 32), (26, 29.4), (28.6, 32), (31.2, 29.4), (33.8, 32), (36.4, 29.4), (39, 32), (40.6, 30.4)]
    d.line([(P(x), P(y)) for x, y in zz], fill=c["band"], width=W(2), joint="curve")
    for x, y in ((28, 38), (32, 40.5), (36, 38), (32, 24.5)):
        _ell(d, x - 1.2, y - 1.2, x + 1.2, y + 1.2, c["dot"])


def z_bunny(d, g, c):
    m = c is None
    head, inner, eye = (255, 255, 255) if m else (c["head"], c["inner"], c["eye"])
    for x0 in (24.5, 33.5):
        d.rounded_rectangle([P(x0 - g), P(13 - g), P(x0 + 6 + g), P(32)], radius=P(3 + g), fill=head)
    _ell(d, 21, 26, 43, 45, head, g)
    if not m:
        for x0 in (26, 35):
            d.rounded_rectangle([P(x0), P(15.5), P(x0 + 3), P(27)], radius=P(1.5), fill=inner)
        _ell(d, 26.3, 33.2, 29.1, 36, eye)
        _ell(d, 34.9, 33.2, 37.7, 36, eye)
        _poly(d, [(30.6, 37.8), (33.4, 37.8), (32, 39.4)], inner)


def z_chick(d, g, c):
    m = c is None
    body, beak, eye = (255, 255, 255) if m else (c["body"], c["beak"], c["eye"])
    _ell(d, 21, 22, 43, 44, body, g)
    _poly(d, [(29.5, 19 - g), (31.5, 23), (33.5, 18.5 - g), (34, 23.5)], body)
    if not m:
        _ell(d, 26.4, 29.4, 29.2, 32.2, eye)
        _ell(d, 34.8, 29.4, 37.6, 32.2, eye)
        _poly(d, [(29.6, 33.4), (34.4, 33.4), (32, 36.6)], beak)
        _ell(d, 22.6, 33.6, 26.4, 36.4, c["cheek"])
        _ell(d, 37.6, 33.6, 41.4, 36.4, c["cheek"])


def z_carrot(d, g, c):
    m = c is None
    body, leaf = (255, 255) if m else (c["body"], c["leaf"])
    for dx, top in ((-3, 14), (0, 12.5), (3, 14)):
        d.ellipse([P(30.4 + dx - g), P(top - g), P(33.6 + dx + g), P(25)], fill=leaf)
    _poly(d, [(25 - g, 23 - g * .3), (39 + g, 23 - g * .3), (32.6, 48 + g * 1.5), (31.4, 48 + g * 1.5)], body)
    d.ellipse([P(25 - g), P(20.5 - g), P(39 + g), P(26.5)], fill=body)
    if not m:
        for y in (30, 36):
            d.line([P(28.5), P(y), P(31.5), P(y)], fill=c["line"], width=W(1.3))


def z_tree(d, g, c):
    m = c is None
    tree, trunk, star = (255, 255, 255) if m else (c["tree"], c["trunk"], c["star"])
    d.rectangle([P(30 - g), P(40), P(34 + g), P(47 + g)], fill=trunk)
    for top, bot, half in ((19, 30, 7.5), (24, 36, 10), (29, 42, 12.5)):
        _poly(d, [(32, top - g * 1.5), (32 + half + g, bot + g * .5), (32 - half - g, bot + g * .5)], tree)
    if not m:
        _star_at(d, 32, 18.4, 3.6, 1.5, star)
        for x, y, col in ((29, 29, "b1"), (35.5, 33, "b2"), (28, 38, "b2"), (36.5, 39, "b1")):
            _ell(d, x - 1.3, y - 1.3, x + 1.3, y + 1.3, c[col])


def _star_at(d, cx, cy, r1, r2, col):
    pts = []
    for i in range(10):
        r = r1 if i % 2 == 0 else r2
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((P(cx + r * math.cos(a)), P(cy + r * math.sin(a))))
    d.polygon(pts, fill=col)


def z_candycane(d, g, c):
    m = c is None
    w = 4.6 + g * 2
    path = [(P(36), P(46)), (P(36), P(26))]
    if m:
        d.line(path, fill=255, width=W(w))
        d.arc([P(24 - g), P(18.6 - g), P(36 + g), P(31 + g)], 180, 360, fill=255, width=W(w))
        d.ellipse([P(26 - 2.3 - g), P(24.8 - 2.3 - g), P(26 + 2.3 + g), P(24.8 + 2.3 + g)], fill=255)
        d.ellipse([P(36 - 2.3 - g), P(46 - 2.3 - g), P(36 + 2.3 + g), P(46 + 2.3 + g)], fill=255)
        return
    d.line(path, fill=c["base"], width=W(w))
    d.arc([P(26 - 2.3), P(20.9), P(36 + 2.3), P(29.1)], 180, 360, fill=c["base"], width=W(w))
    d.arc([P(24), P(18.6), P(36), P(31)], 180, 360, fill=c["base"], width=W(w))
    for y in (29, 34.5, 40, 45):
        d.line([P(33.7), P(y + 1.6), P(38.3), P(y - 1.6)], fill=c["stripe"], width=W(1.8))
    for a in (200, 250, 300):
        x = 30 + 6 * math.cos(math.radians(a)); y = 24.8 + 6.2 * math.sin(math.radians(a))
        _ell(d, x - 1.2, y - 1.2, x + 1.2, y + 1.2, c["stripe"])


def z_snowflake(d, g, c):
    col = 255 if c is None else c["flake"]
    w = 2 + g * 2
    for k in range(6):
        a = math.radians(k * 60 - 90)
        x2, y2 = 32 + 12 * math.cos(a), 32 + 12 * math.sin(a)
        d.line([P(32), P(32), P(x2), P(y2)], fill=col, width=W(w))
        for t, l in ((.55, 4), (.8, 3)):
            bx, by = 32 + 12 * t * math.cos(a), 32 + 12 * t * math.sin(a)
            for s2 in (-1, 1):
                b = a + s2 * math.radians(40)
                d.line([P(bx), P(by), P(bx + l * math.cos(b)), P(by + l * math.sin(b))], fill=col, width=W(w * .85))
    r = 2.2 + g
    d.ellipse([P(32 - r), P(32 - r), P(32 + r), P(32 + r)], fill=col)


def z_gift(d, g, c):
    m = c is None
    box, rib = (255, 255) if m else (c["box"], c["ribbon"])
    d.rounded_rectangle([P(21 - g), P(28 - g), P(43 + g), P(46 + g)], radius=P(2.5 + g), fill=box)
    for sx in (-1, 1):
        d.ellipse([P(32 + sx * 5 - 4.4 - g), P(21 - g), P(32 + sx * 5 + 4.4 + g), P(29 + g)], fill=rib if not m else 255)
    if not m:
        d.rectangle([P(30), P(28), P(34), P(46)], fill=rib)
        d.rectangle([P(21), P(33.2), P(43), P(36.8)], fill=rib)
        for sx in (-1, 1):
            _ell(d, 32 + sx * 5 - 1.7, 23.3, 32 + sx * 5 + 1.7, 26.7, box)


def z_ornament(d, g, c):
    m = c is None
    ball, cap = (255, 255) if m else (c["ball"], c["cap"])
    d.rounded_rectangle([P(29 - g), P(19 - g), P(35 + g), P(25)], radius=P(1.2), fill=cap)
    _ell(d, 21, 23, 43, 45, ball, g)
    if not m:
        d.arc([P(22), P(28), P(42), P(38)], 10, 170, fill=c["shine"], width=W(1.6))
        _ell(d, 25.5, 27, 29.5, 31, c["shine"])


def z_santahat(d, g, c):
    m = c is None
    hat, fur = (255, 255) if m else (c["hat"], c["fur"])
    _poly(d, [(22 - g, 38), (31, 19 - g), (40, 21 - g * .5), (46 + g, 33 + g), (42 + g, 38)], hat)
    d.rounded_rectangle([P(18 - g), P(36 - g), P(45 + g), P(44 + g)], radius=P(4 + g), fill=fur)
    _ell(d, 43, 30, 50, 37, fur, g)


SEASONAL = [
    # id, name, group, fn, {variant: palette}
    ("pumpkin", "Pumpkin", "Halloween", z_pumpkin, {
        "classic": {"body": (255, 140, 40), "rib": (214, 98, 20), "stem": (78, 138, 60), "face": (40, 22, 14)},
        "pastel": {"body": (255, 196, 150), "rib": (240, 160, 120), "stem": (150, 200, 150), "face": (110, 60, 80)}}),
    ("ghost", "Ghost", "Halloween", z_ghost, {
        "classic": {"body": (250, 250, 255), "eye": (30, 26, 40)},
        "pastel": {"body": (232, 220, 255), "eye": (110, 80, 150)}}),
    ("bat", "Bat", "Halloween", z_bat, {
        "classic": {"body": (34, 26, 44), "eye": (255, 196, 60)},
        "pastel": {"body": (176, 140, 230), "eye": (255, 255, 255)}}),
    ("candycorn", "Candy corn", "Halloween", z_candycorn, {
        "classic": {"top": (255, 255, 245), "mid": (255, 168, 40), "base": (255, 210, 60)},
        "pastel": {"top": (255, 255, 255), "mid": (255, 190, 210), "base": (200, 170, 255)}}),
    ("witchhat", "Witch hat", "Halloween", z_witchhat, {
        "classic": {"hat": (58, 34, 92), "band": (255, 150, 40)},
        "pastel": {"hat": (196, 160, 255), "band": (255, 160, 200)}}),
    ("egg", "Egg", "Easter", z_egg, {
        "classic": {"body": (255, 214, 120), "band": (110, 180, 255), "dot": (255, 120, 170)},
        "pastel": {"body": (200, 236, 255), "band": (255, 160, 200), "dot": (183, 156, 255)}}),
    ("bunny", "Bunny", "Easter", z_bunny, {
        "classic": {"head": (255, 255, 255), "inner": (255, 150, 190), "eye": (60, 40, 60)},
        "pastel": {"head": (255, 228, 240), "inner": (255, 140, 186), "eye": (110, 60, 90)}}),
    ("chick", "Chick", "Easter", z_chick, {
        "classic": {"body": (255, 220, 80), "beak": (255, 140, 40), "eye": (50, 34, 30), "cheek": (255, 160, 150)},
        "pastel": {"body": (255, 240, 170), "beak": (255, 180, 140), "eye": (110, 80, 70), "cheek": (255, 190, 210)}}),
    ("carrot", "Carrot", "Easter", z_carrot, {
        "classic": {"body": (255, 140, 50), "leaf": (90, 190, 100), "line": (214, 100, 30)},
        "pastel": {"body": (255, 190, 150), "leaf": (160, 226, 170), "line": (240, 150, 120)}}),
    ("tree", "Tree", "Christmas", z_tree, {
        "classic": {"tree": (40, 160, 90), "trunk": (130, 80, 50), "star": (255, 214, 80), "b1": (255, 70, 90), "b2": (110, 190, 255)},
        "pastel": {"tree": (150, 220, 190), "trunk": (200, 150, 130), "star": (255, 230, 140), "b1": (255, 150, 190), "b2": (190, 170, 255)}}),
    ("candycane", "Candy cane", "Christmas", z_candycane, {
        "classic": {"base": (255, 255, 255), "stripe": (230, 40, 60)},
        "pastel": {"base": (255, 255, 255), "stripe": (255, 130, 180)}}),
    ("snowflake", "Snowflake", "Christmas", z_snowflake, {
        "classic": {"flake": (230, 245, 255)},
        "pastel": {"flake": (150, 210, 255)}}),
    ("gift", "Gift", "Christmas", z_gift, {
        "classic": {"box": (230, 50, 70), "ribbon": (255, 214, 80)},
        "pastel": {"box": (255, 170, 200), "ribbon": (255, 255, 255)}}),
    ("ornament", "Ornament", "Christmas", z_ornament, {
        "classic": {"ball": (220, 40, 60), "cap": (255, 200, 70), "shine": (255, 170, 170)},
        "pastel": {"ball": (183, 156, 255), "cap": (255, 230, 160), "shine": (235, 225, 255)}}),
    ("santahat", "Santa hat", "Christmas", z_santahat, {
        "classic": {"hat": (225, 40, 55), "fur": (255, 255, 255)},
        "pastel": {"hat": (255, 140, 180), "fur": (255, 255, 255)}}),
]
VARIANTS = [("classic", "Classic"), ("pastel", "Pastel")]


def render_multi(fn, pal, scale=1.0, outline_w=1.7):
    big = N * SS
    m_out = Image.new("L", (big, big), 0)
    fn(ImageDraw.Draw(m_out), outline_w, None)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    img.paste(Image.new("RGBA", (big, big), (255, 255, 255, 255)), (0, 0), m_out)
    fn(ImageDraw.Draw(img), 0, pal)
    if scale != 1.0:
        s2 = int(big * scale)
        small = img.resize((s2, s2), Image.LANCZOS)
        img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        img.alpha_composite(small, ((big - s2) // 2, (big - s2) // 2))
    return finish(img)


def build():
    for d in (OUT, OUT_SL):
        d.mkdir(parents=True, exist_ok=True)
        for f in list(d.glob("*.png")) + list(d.glob("hd/*.png")):
            f.unlink()
    cat = {"cursorColors": [{"id": c, "name": n, "hex": "#%02x%02x%02x" % rgb} for c, n, rgb in COLORS],
           "cursorShapes": [], "shiftShapes": [], "cursors": [], "shiftlock": []}
    for sid, name, group, fn, det in SHAPES:
        cat["cursorShapes"].append({"id": sid, "name": name, "group": group})
        for cid, cname, rgb in COLORS:
            iid = f"{sid}-{cid}"
            img = save_pair(render(fn, rgb, det), OUT, iid)
            cat["cursors"].append({"id": iid, "shape": sid, "color": cid, "name": f"{name}", "img": img})
    for sid, name, group, fn, pals in SEASONAL:
        cat["cursorShapes"].append({"id": sid, "name": name, "group": group, "seasonal": True})
        for vid, vname in VARIANTS:
            iid = f"{sid}-{vid}"
            img = save_pair(render_multi(fn, pals[vid]), OUT, iid)
            cat["cursors"].append({"id": iid, "shape": sid, "color": vid, "name": f"{name}", "img": img})
            if sid in ("ghost", "pumpkin", "snowflake", "bunny", "candycorn", "ornament"):
                slid = f"sl-{sid}-{vid}"
                img = save_pair(render_multi(fn, pals[vid], scale=0.62, outline_w=2.2), OUT_SL, slid)
                cat["shiftlock"].append({"id": slid, "shape": sid, "color": vid, "name": name, "img": img})
        if sid in ("ghost", "pumpkin", "snowflake", "bunny", "candycorn", "ornament"):
            cat["shiftShapes"].append({"id": sid, "name": name, "group": group, "seasonal": True})
    cat["seasonVariants"] = [{"id": v, "name": n} for v, n in VARIANTS]
    by = {s[0]: s for s in SHAPES}
    for sid in SHIFTLOCK_SHAPES:
        _, name, group, fn, det = by[sid]
        cat["shiftShapes"].append({"id": sid, "name": name, "group": group})
        for cid, cname, rgb in COLORS:
            iid = f"sl-{sid}-{cid}"
            img = save_pair(render(fn, rgb, det, scale=0.62, outline_w=2.2), OUT_SL, iid)
            cat["shiftlock"].append({"id": iid, "shape": sid, "color": cid, "name": name, "img": img})
    # 'off' comparison: a plain generic pointer
    game, hd = render(s_arrow, (255, 255, 255), False)
    game.save(OUT / "_default_game.png")
    hd.save(OUT / "_default.png")
    return cat


if __name__ == "__main__":
    c = build()
    print(len(c["cursors"]), len(c["shiftlock"]))
