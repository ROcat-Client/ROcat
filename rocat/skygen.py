"""Make-your-own sky: a gradient from your colours, with optional stars, clouds and a
glow. Same maths as the bundled skies (tools/make_skies.py), sized for quick use."""
import io

import numpy as np
from PIL import Image

FACE = 512
_rng = np.random.default_rng(7)
_perm = _rng.random((64, 64, 64))


def _hex(h):
    h = str(h).lstrip("#")
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        raise ValueError("Colours must look like #ff88cc")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def _ramp(t, cols):
    t = np.clip(t, 0, 1)[..., None]
    n = len(cols) - 1
    seg = np.minimum((t * n).astype(int), n - 1)
    k = t * n - seg
    c = np.array(cols)
    return c[seg[..., 0]] * (1 - k) + c[seg[..., 0] + 1] * k


def _vnoise(p):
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


def _fbm(d, scale=2.4, octaves=5):
    v, amp, tot, p = 0, 1, 0, d * scale + 10
    for _ in range(octaves):
        v = v + _vnoise(p) * amp
        tot += amp
        amp *= .5
        p = p * 2.03 + 3.1
    return v / tot


def _hash(c, salt):
    x = (c[..., 0] * 73856093) ^ (c[..., 1] * 19349663) ^ (c[..., 2] * 83492791) ^ salt
    x = (x ^ (x >> 13)) * 1274126177
    return ((x ^ (x >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def _stars(d, amount):
    c = np.floor(d * 260).astype(np.int64)
    h, b = _hash(c, 7919), _hash(c, 104730)
    return np.where(h > 1 - 0.0055 * amount, 0.35 + b ** 2 * 1.1, 0.0)


def _face_dirs(face, n=FACE):
    a = (np.arange(n) + .5) / n * 2 - 1
    u, v = np.meshgrid(a, -a)
    one = np.ones_like(u)
    m = {"ft": (u, v, -one), "bk": (-u, v, one), "rt": (one, v, u), "lf": (-one, v, -u),
         "up": (u, one, v), "dn": (u, -one, -v)}[face]
    d = np.stack(m, -1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def _pano_dirs(w=768, h=288):
    lon = (np.arange(w) + .5) / w * 2 * np.pi - np.pi
    lat = 1.25 - (np.arange(h) + .5) / h * 1.6
    LON, LAT = np.meshgrid(lon, lat)
    return np.stack([np.cos(LAT) * np.sin(LON), np.sin(LAT), -np.cos(LAT) * np.cos(LON)], -1)


def render(d, top, mid, horizon, stars=0.0, clouds=0.0, glow=0.0, ground=False):
    e = d[..., 1]
    b = _ramp((e + .2) / 1.2, [horizon, mid, top])
    if glow:
        ang = np.arccos(np.clip(d @ np.array([0, .05, -1]) / np.linalg.norm([0, .05, -1]), -1, 1))
        b = b + (np.clip(1 - ang / .7, 0, 1) ** 2.5)[..., None] * (horizon * .5 + .5) * glow * .6
    if clouds:
        c = _fbm(d * [1, 2.4, 1], 2.3)
        k = np.clip((c - (1 - .55 * clouds)) / .2, 0, 1) * np.clip((e + .05) / .12, 0, 1) * np.clip((.75 - e) / .3, 0, 1)
        b = b * (1 - k[..., None] * .9) + k[..., None] * .9
    if stars:
        b = b + (_stars(d, stars) * np.clip((e + .02) / .25, 0, 1))[..., None] * stars
    if ground:
        b = b * (1 - np.clip(-e / .02, 0, 1)[..., None] * .55)
    return Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8))


def make(top, mid, horizon, stars=0.0, clouds=0.0, glow=0.0, preview_only=False):
    """-> (faces {bk..up: png bytes} or None, preview jpg bytes)"""
    cols = [_hex(top), _hex(mid), _hex(horizon)]
    st, cl, gl = (max(0.0, min(1.0, float(x))) for x in (stars, clouds, glow))
    buf = io.BytesIO()
    render(_pano_dirs(), *cols, st, cl, gl, ground=True).save(buf, "JPEG", quality=88)
    if preview_only:
        return None, buf.getvalue()
    faces = {}
    for f in ("bk", "dn", "ft", "lf", "rt", "up"):
        fb = io.BytesIO()
        render(_face_dirs(f), *cols, st, cl, gl).save(fb, "PNG")
        faces[f] = fb.getvalue()
    return faces, buf.getvalue()
