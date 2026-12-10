"""Generates ROcat's original skyboxes: 6 cube faces (PNG) + a panorama preview."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path("ui/mods/skies")
FACE = 512
rng = np.random.default_rng(7)


# ------------------------------------------------------------ helpers
def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def ramp(t, stops):
    """t: array 0..1, stops: [(pos, '#hex'), ...]"""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    pos = [p for p, _ in stops]
    cols = [hexc(c) for _, c in stops]
    for i in range(len(stops) - 1):
        a, b = pos[i], pos[i + 1]
        m = (t >= a) & (t <= b)
        k = ((t - a) / max(b - a, 1e-6))[..., None]
        out = np.where(m[..., None], cols[i] * (1 - k) + cols[i + 1] * k, out)
    return out


# value noise on the sphere (seamless because it is evaluated on 3D directions)
_perm = rng.random((64, 64, 64))


def vnoise(p):
    p = p % 64
    i = np.floor(p).astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    def g(dx, dy, dz):
        return _perm[(i[..., 0] + dx) % 64, (i[..., 1] + dy) % 64, (i[..., 2] + dz) % 64]
    x00 = g(0, 0, 0) * (1 - f[..., 0]) + g(1, 0, 0) * f[..., 0]
    x10 = g(0, 1, 0) * (1 - f[..., 0]) + g(1, 1, 0) * f[..., 0]
    x01 = g(0, 0, 1) * (1 - f[..., 0]) + g(1, 0, 1) * f[..., 0]
    x11 = g(0, 1, 1) * (1 - f[..., 0]) + g(1, 1, 1) * f[..., 0]
    y0 = x00 * (1 - f[..., 1]) + x10 * f[..., 1]
    y1 = x01 * (1 - f[..., 1]) + x11 * f[..., 1]
    return y0 * (1 - f[..., 2]) + y1 * f[..., 2]


def fbm(d, scale=3.0, octaves=5):
    v, amp, tot = 0, 1, 0
    p = d * scale + 10
    for _ in range(octaves):
        v = v + vnoise(p) * amp
        tot += amp
        amp *= .5
        p = p * 2.03 + 3.1
    return v / tot


def _hash(c, salt):
    x = (c[..., 0] * 73856093) ^ (c[..., 1] * 19349663) ^ (c[..., 2] * 83492791) ^ salt
    x = (x ^ (x >> 13)) * 1274126177
    return ((x ^ (x >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def stars(d, density=0.0025, size=1.0, seed=1):
    """Hashed star field on a 3D grid: fast, seamless across cube faces."""
    K = 260 / size
    c = np.floor(d * K).astype(np.int64)
    h = _hash(c, seed * 7919)
    thr = 1 - density * 2.2
    b = _hash(c, seed * 104729 + 1)
    return np.where(h > thr, 0.35 + b ** 2 * 1.1, 0.0)


def disc(d, direction, radius, soft=0.004):
    direction = np.array(direction, float)
    direction /= np.linalg.norm(direction)
    ang = np.arccos(np.clip(d @ direction, -1, 1))
    return np.clip((radius - ang) / soft, 0, 1), ang


# ------------------------------------------------------------ geometry
def face_dirs(face, n=FACE):
    a = (np.arange(n) + .5) / n * 2 - 1
    u, v = np.meshgrid(a, -a)          # v up
    one = np.ones_like(u)
    # Roblox: forward is -Z, up +Y
    m = {
        "ft": (u, v, -one), "bk": (-u, v, one),
        "rt": (one, v, u), "lf": (-one, v, -u),
        "up": (u, one, v), "dn": (u, -one, -v),
    }[face]
    d = np.stack(m, -1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def pano_dirs(w=768, h=288, vfov=(-0.35, 1.25)):
    lon = (np.arange(w) + .5) / w * 2 * np.pi - np.pi
    lat = vfov[1] - (np.arange(h) + .5) / h * (vfov[1] - vfov[0])
    LON, LAT = np.meshgrid(lon, lat)
    return np.stack([np.cos(LAT) * np.sin(LON), np.sin(LAT), -np.cos(LAT) * np.cos(LON)], -1)


# ------------------------------------------------------------ sky recipes (d -> rgb)
def elev(d):
    return d[..., 1]


def clouds_layer(d, col, amount=.55, scale=2.4, soft=.18, low=-0.05, high=.75, seed_shift=0):
    e = elev(d)
    c = fbm(d * [1, 2.4, 1] + seed_shift, scale)
    k = np.clip((c - (1 - amount)) / soft, 0, 1) * np.clip((e - low) / .12, 0, 1) * np.clip((high - e) / .3, 0, 1)
    return k[..., None], hexc(col)


def mix(base, layer):
    k, col = layer
    return base * (1 - k) + col * k


def add_stars(base, d, amt=1.0, tint="#ffffff", seed=1, density=.0025, size=1.0, horizon_fade=True):
    s = stars(d, density, size, seed)
    if horizon_fade:
        s = s * np.clip((elev(d) + .02) / .25, 0, 1)
    return base + s[..., None] * hexc(tint) * amt


def glow(base, d, direction, col, radius, power=2.0, amt=1.0):
    _, ang = disc(d, direction, 0)
    g = np.clip(1 - ang / radius, 0, 1) ** power
    return base + g[..., None] * hexc(col) * amt


def sky_cotton_candy(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#ffc9e3"), (.35, "#ffd6ec"), (.6, "#d8e4ff"), (1, "#a9c8ff")])
    b = mix(b, clouds_layer(d, "#ffffff", .5, 2.2))
    b = mix(b, clouds_layer(d, "#ffe0f0", .35, 3.4, low=-.1, high=.4, seed_shift=4))
    return b


def sky_strawberry_milk(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#fff1ea"), (.3, "#ffe2ea"), (.7, "#ffc4da"), (1, "#ffadcb")])
    b = mix(b, clouds_layer(d, "#fffaf6", .45, 2.0, soft=.25))
    return b


def sky_lavender_dream(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#fbe3ff"), (.35, "#e2d3ff"), (.75, "#b9a8f5"), (1, "#8f86e8")])
    b = mix(b, clouds_layer(d, "#f6efff", .4, 2.6, soft=.3))
    b = add_stars(b, d, .55, "#ffffff", seed=3, density=.0012, size=1.3)
    return b


def sky_sakura_dusk(d):
    e = elev(d)
    b = ramp((e + .15) / 1.15, [(0, "#ffb38a"), (.12, "#ff8fb1"), (.35, "#d872c8"), (.65, "#6c4bb8"), (1, "#2b2160")])
    b = glow(b, d, (0, .05, -1), "#ffd2a8", .5, 2.5, .6)
    b = mix(b, clouds_layer(d, "#ffb0cf", .3, 2.8, low=-.05, high=.3))
    b = add_stars(b, d, .8, "#fff0ff", seed=4, density=.0018)
    return b


def sky_kitty_night(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#3b1f5c"), (.3, "#2a1648"), (.7, "#160c2c"), (1, "#0b0618")])
    b = add_stars(b, d, 1.0, "#ffe8ff", seed=5)
    # crescent moon
    m1, _ = disc(d, (.4, .55, -.73), .085)
    m2, _ = disc(d, (.45, .58, -.69), .075)
    b = glow(b, d, (.4, .55, -.73), "#c9a8ff", .6, 3, .35)
    b = b * (1 - (m1 * (1 - m2))[..., None]) + (m1 * (1 - m2))[..., None] * hexc("#fff3fb")
    # a little cat constellation (head + ears + whisker stars), joined by faint lines
    cat = [(-.30, .55, -.78), (-.20, .62, -.76), (-.10, .55, -.82), (-.12, .43, -.89), (-.28, .43, -.85),
           (-.32, .66, -.68), (-.08, .67, -.74)]
    for p in cat:
        s, _ = disc(d, p, .006, .004)
        b = b + s[..., None] * hexc("#ffd6f2") * 1.2
        b = glow(b, d, p, "#ff9be0", .03, 2, .5)
    return b


def sky_bubblegum(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#ffd9c4"), (.3, "#ffb7d5"), (.7, "#ff8cc6"), (1, "#f670c0")])
    b = mix(b, clouds_layer(d, "#fff4fa", .42, 2.3))
    return b


def sky_midnight(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#16305c"), (.25, "#0d1f40"), (.6, "#081329"), (1, "#03070f")])
    b = add_stars(b, d, 1.1, "#e6f0ff", seed=6, density=.0035)
    b = glow(b, d, (0, -.05, -1), "#2b6cff", .6, 3, .25)
    return b


def sky_void(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#120b1c"), (.4, "#07050c"), (1, "#020104")])
    haze = fbm(d, 1.6)
    b = b + (np.clip(haze - .5, 0, 1) * .35)[..., None] * hexc("#5b2a9e")
    b = add_stars(b, d, .7, "#ffffff", seed=7, density=.0012, horizon_fade=False)
    return b


def sky_aurora(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#0b2a3a"), (.35, "#071a28"), (1, "#020812")])
    lon = np.arctan2(d[..., 0], -d[..., 2])
    wave = np.sin(lon * 3 + fbm(d, 2.0) * 6) * .08 + .32
    band = np.exp(-((e - wave) / .14) ** 2) * (0.5 + fbm(d * [1, 4, 1], 3) * .8)
    curtain = band * np.clip((e - wave + .25) / .25, 0, 1)
    streak = .55 + .45 * np.sin(lon * 40 + fbm(d, 4) * 8)
    curtain = curtain * streak
    b = b + curtain[..., None] * hexc("#3dffb5") * .7 + (band * np.clip((e - wave) / .2, 0, 1))[..., None] * hexc("#4a7dff") * .6
    b = add_stars(b, d, .8, "#e8fff8", seed=8)
    return b


def sky_frost(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#ffffff"), (.3, "#eef6ff"), (.7, "#c9e3ff"), (1, "#9cc8ff")])
    b = mix(b, clouds_layer(d, "#ffffff", .38, 2.0, soft=.3))
    b = glow(b, d, (.6, .35, -.7), "#ffffff", .7, 2.2, .35)
    return b


def sky_deep_ocean(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#5fb7ff"), (.3, "#2f7fe0"), (.7, "#1650a8"), (1, "#0a2a66")])
    b = mix(b, clouds_layer(d, "#dcecff", .3, 2.2, soft=.3, high=.5))
    return b


def sky_mono(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#d9dce3"), (.3, "#9097a6"), (.7, "#3a3f4b"), (1, "#121419")])
    b = mix(b, clouds_layer(d, "#c4c8d1", .3, 2.4, soft=.3, high=.5))
    return b


def sky_blue_hour(d):
    e = elev(d)
    b = ramp((e + .15) / 1.15, [(0, "#ff9e7a"), (.1, "#f6b8c8"), (.3, "#8fa8e8"), (.65, "#3d5bb0"), (1, "#141d4a")])
    b = glow(b, d, (0, 0, -1), "#ffc9a0", .5, 3, .45)
    b = add_stars(b, d, .5, "#ffffff", seed=9, density=.0015)
    return b


def sky_halloween(d):
    e = elev(d)
    b = ramp((e + .15) / 1.15, [(0, "#ff8a3d"), (.1, "#d9535f"), (.3, "#6b2c7a"), (.7, "#2a1240"), (1, "#0e0618")])
    b = add_stars(b, d, .7, "#ffe9c4", seed=11, density=.0016)
    moon, _ = disc(d, (-.25, .38, -.89), .11, .006)
    b = glow(b, d, (-.25, .38, -.89), "#ffb35c", .7, 2.4, .45)
    b = b * (1 - moon[..., None]) + moon[..., None] * hexc("#ffe2a8")
    # little bat silhouettes against the sky
    for p, sz in (((.1, .46, -.88), .018), ((.22, .52, -.82), .013), ((-.05, .55, -.83), .011), ((.3, .42, -.85), .01)):
        p = np.array(p) / np.linalg.norm(p)
        rel = d - p
        x = rel[..., 0] / sz
        y = -rel[..., 1] / sz
        wing = (np.abs(x) < 1.6) & (y > -0.35 + 0.25 * np.abs(x) ** 1.6 - 0.25) & (y < 0.25 - 0.15 * np.cos(x * 6) * (np.abs(x) > .3))
        body = (x ** 2 + (y * 1.3) ** 2) < .12
        m = (wing | body) & (np.abs(rel[..., 2]) < .2)
        b = np.where(m[..., None], hexc("#1a0b24"), b)
    return b


def sky_easter(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#fff6c9"), (.2, "#e4f7dc"), (.5, "#cdeaff"), (1, "#9fd0ff")])
    b = glow(b, d, (.3, .25, -.92), "#fff4c2", .6, 2.2, .45)
    b = mix(b, clouds_layer(d, "#ffffff", .5, 2.2))
    b = mix(b, clouds_layer(d, "#ffe9f4", .3, 3.2, low=-.1, high=.35, seed_shift=7))
    return b


def sky_christmas(d):
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#3a3f78"), (.25, "#1f2a5e"), (.6, "#0f1838"), (1, "#060a1c")])
    b = glow(b, d, (0, -.05, -1), "#ffb57a", .45, 3, .3)
    b = add_stars(b, d, .8, "#fff6e0", seed=12, density=.002)
    # falling snow: soft white flakes at all heights
    snow = stars(d * [1, 1.6, 1], .006, 1.6, 13)
    b = b + snow[..., None] * hexc("#ffffff") * .55
    return b


def sky_default_preview(d):
    """'Off' comparison image: an ordinary daytime sky (generic, not Roblox's art)."""
    e = elev(d)
    b = ramp((e + .2) / 1.2, [(0, "#e8f1fb"), (.4, "#a9cdf2"), (1, "#5f9fe0")])
    return mix(b, clouds_layer(d, "#ffffff", .42, 2.2))


SKIES = [
    ("cotton_candy", "Cotton Candy", "cute", sky_cotton_candy),
    ("strawberry_milk", "Strawberry Milk", "cute", sky_strawberry_milk),
    ("kitty_night", "Kitty Night", "cute", sky_kitty_night),
    ("sakura_dusk", "Sakura Dusk", "cute", sky_sakura_dusk),
    ("lavender_dream", "Lavender Dream", "cute", sky_lavender_dream),
    ("bubblegum", "Bubblegum", "cute", sky_bubblegum),
    ("midnight", "Midnight", "clean", sky_midnight),
    ("void", "Void", "clean", sky_void),
    ("aurora", "Aurora", "clean", sky_aurora),
    ("frost", "Frost", "clean", sky_frost),
    ("blue_hour", "Blue Hour", "clean", sky_blue_hour),
    ("deep_ocean", "Deep Blue", "clean", sky_deep_ocean),
    ("mono", "Monochrome", "clean", sky_mono),
    ("halloween", "Spooky Night", "season", sky_halloween),
    ("easter", "Spring Morning", "season", sky_easter),
    ("christmas", "Snowy Night", "season", sky_christmas),
]


def to_img(rgb):
    return Image.fromarray((np.clip(rgb, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8))


def ground(rgb, d):
    """Darken below the horizon in previews only (looks like a horizon line)."""
    e = elev(d)
    k = np.clip(-e / .02, 0, 1)[..., None]
    return rgb * (1 - k * .55)


def build(full=True):
    OUT.mkdir(parents=True, exist_ok=True)
    cat = []
    P = pano_dirs()
    HD = pano_dirs(1600, 600)          # sharp version for big views (fullscreen Play / Skies)
    for sid, name, vibe, fn in SKIES:
        dd = OUT / sid
        dd.mkdir(exist_ok=True)
        if full:
            for f in ("bk", "dn", "ft", "lf", "rt", "up"):
                to_img(fn(face_dirs(f))).save(dd / f"{f}.png", optimize=True)
        to_img(ground(fn(P), P)).save(dd / "preview.jpg", quality=88)
        to_img(ground(fn(HD), HD)).save(dd / "hd.jpg", quality=86)
        cat.append({"id": sid, "name": name, "vibe": vibe, "img": f"mods/skies/{sid}/preview.jpg", "hd": f"mods/skies/{sid}/hd.jpg"})
        print("sky", sid)
    to_img(ground(sky_default_preview(P), P)).save(OUT / "_default.jpg", quality=88)
    to_img(ground(sky_default_preview(HD), HD)).save(OUT / "_default_hd.jpg", quality=86)
    return cat


if __name__ == "__main__":
    import sys
    build(full="--preview" not in sys.argv)
