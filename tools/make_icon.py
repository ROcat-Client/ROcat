"""ROcat app icon: a minimal cat face (happy ^ ^ eyes, heart nose, whiskers) on blue-black.
Writes assets/ROcat.ico (16-256 px) and assets/ROcat-512.png. Also writes two
alternate icons made from the logo pictures (assets/alt-*.ico)."""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path("assets")
S = 1024
ICO_SIZES = [(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (96, 96), (128, 128), (256, 256)]


def gradient(size, c1, c2):
    g = Image.new("RGB", (size, size))
    px = g.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * size)
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    return g


def rounded_mask(size, r):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=255)
    return m


def cat_head(d, cx, cy, r, fill):
    # ears
    d.polygon([(cx - r * .92, cy - r * .1), (cx - r * .82, cy - r * 1.32), (cx - r * .18, cy - r * .82)], fill=fill)
    d.polygon([(cx + r * .92, cy - r * .1), (cx + r * .82, cy - r * 1.32), (cx + r * .18, cy - r * .82)], fill=fill)
    d.ellipse([cx - r, cy - r * .92, cx + r, cy + r * .92], fill=fill)


def cat_face(simple=False, bare=False):
    """Flat, minimal cat face on blue-black: two eyes, a nose, whiskers.
    simple=True draws thicker lines for 16-32 px."""
    W = 1024
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bg = Image.new("RGB", (W, W))
    px = bg.load()
    top, bot = (22, 36, 80), (8, 12, 28)
    for y in range(W):
        t = y / W
        row = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = row
    img.paste(bg, (0, 0), rounded_mask(W, int(W * .23)))
    d = ImageDraw.Draw(img)
    c = (196, 220, 255, 255)
    k = 1.35 if simple else 1.0
    if bare:
        return _whiskers(img, d, c, k)
    # happy closed eyes ( ^ ^ ), drawn as round-capped arcs
    ey, er, ew = W * .5, W * .07 * k, W * .03 * k
    for sx in (-1, 1):
        cx = W / 2 + sx * W * .17
        for i in range(91):
            a = math.radians(200 + 140 * i / 90)
            x, y = cx + er * math.cos(a), ey + er * math.sin(a)
            d.ellipse([x - ew / 2, y - ew / 2, x + ew / 2, y + ew / 2], fill=c)
    # small heart nose
    hx, hy, hs = W / 2, W * .595, W * .034 * k
    d.ellipse([hx - hs, hy - hs * .8, hx, hy + hs * .2], fill=c)
    d.ellipse([hx, hy - hs * .8, hx + hs, hy + hs * .2], fill=c)
    d.polygon([(hx - hs * .95, hy - hs * .15), (hx + hs * .95, hy - hs * .15), (hx, hy + hs * .95)], fill=c)
    return _whiskers(img, d, c, k)


def _whiskers(img, d, c, k):
    W = img.width
    ny = W * .6
    lw = int(W * .018 * k)
    for sx in (-1, 1):
        for oy, tilt in ((-.015, -.035), (.045, .025)):
            x0, y0 = W / 2 + sx * W * .2, ny + W * oy
            x1, y1 = W / 2 + sx * W * .38, ny + W * oy + W * tilt
            d.line([(x0, y0), (x1, y1)], fill=c, width=lw)
            for x, y in ((x0, y0), (x1, y1)):
                d.ellipse([x - lw / 2, y - lw / 2, x + lw / 2, y + lw / 2], fill=c)
    return img


def main_icon():
    return cat_face()


def write_ico(path, big, small):
    """ICO with PNG entries: detailed art for 48 px and up, bold art below."""
    import io, struct
    sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
    blobs = []
    for n in sizes:
        src = small if n <= 32 else big
        b = io.BytesIO()
        src.resize((n, n), Image.LANCZOS).save(b, "PNG")
        blobs.append((n, b.getvalue()))
    out = bytearray(struct.pack("<HHH", 0, 1, len(blobs)))
    off = 6 + 16 * len(blobs)
    for n, data in blobs:
        out += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), off)
        off += len(data)
    for _, data in blobs:
        out += data
    Path(path).write_bytes(bytes(out))


def photo_icon(src, crop=None, tint_bg=None):
    im = Image.open(src).convert("RGBA")
    if crop:
        im = im.crop(crop)
    side = min(im.size)
    im = im.crop(((im.width - side) // 2, (im.height - side) // 2, (im.width + side) // 2, (im.height + side) // 2)).resize((S, S), Image.LANCZOS)
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = Image.new("RGBA", (S, S), tint_bg or (0, 0, 0, 0))
    bg.alpha_composite(im)
    base.paste(bg, (0, 0), rounded_mask(S, 230))
    return base


def save(img, name):
    OUT.mkdir(exist_ok=True)
    img.resize((512, 512), Image.LANCZOS).save(OUT / f"{name}-512.png")
    img.save(OUT / f"{name}.ico", sizes=ICO_SIZES)


if __name__ == "__main__":
    big, small = cat_face(), cat_face(simple=True)
    big.resize((512, 512), Image.LANCZOS).save(OUT / "ROcat-512.png")
    write_ico(OUT / "ROcat.ico", big, small)
    big.resize((512, 512), Image.LANCZOS).save("ui/img/app-icon.png")
    big.resize((256, 256), Image.LANCZOS).save("docs/logo.png")
    save(photo_icon("ui/img/kitten.png", tint_bg=(255, 228, 240, 255)), "alt-kitten")
    save(photo_icon("ui/img/angels.jpg"), "alt-angels")
    print("icons written")
