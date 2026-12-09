"""ROcat app icon: a cute cat face (ears, shiny eyes, nose, whiskers) on blue-black.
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


def cat_face(simple=False):
    """Blue-black rounded square with a cute cat face: ears, shiny eyes, nose, whiskers.
    simple=True is the bolder version used for 16-32 px."""
    W = 1024
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    # background: deep navy gradient with a soft blue glow in the middle
    bg = Image.new("RGB", (W, W))
    px = bg.load()
    top, bot = (21, 34, 78), (6, 9, 24)
    for y in range(W):
        t = y / W
        row = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = row
    glow = Image.new("L", (W, W), 0)
    ImageDraw.Draw(glow).ellipse([W * .14, W * .2, W * .86, W * .92], fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(W * .12))
    bg = Image.composite(Image.new("RGB", (W, W), (45, 110, 235)), bg, glow)
    img.paste(bg, (0, 0), rounded_mask(W, int(W * .23)))
    d = ImageDraw.Draw(img)
    # subtle rim
    d.rounded_rectangle([6, 6, W - 7, W - 7], radius=int(W * .225), outline=(120, 170, 255, 70), width=10)

    # ears: soft rounded triangles in the top corners
    ear, inner = (34, 58, 132, 255), (88, 140, 250, 255)
    def soft_tri(pts, fill, r):
        d.polygon(pts, fill=fill)
        d.line(pts + [pts[0]], fill=fill, width=int(r * 2), joint="curve")
        for x, y in pts:
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
    for sx in (1, -1):
        bx = W / 2 + sx * W * .31
        soft_tri([(bx - sx * W * .17, W * .33), (bx + sx * W * .06, W * .11), (bx + sx * W * .13, W * .37)], ear, W * .03)
        if not simple:
            soft_tri([(bx - sx * W * .08, W * .30), (bx + sx * W * .05, W * .18), (bx + sx * W * .09, W * .32)], inner, W * .015)

    ink = (205, 225, 255, 255)
    ey = W * .55
    # blush
    if not simple:
        blush = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        bd = ImageDraw.Draw(blush)
        for sx in (1, -1):
            cx = W / 2 + sx * W * .27
            bd.ellipse([cx - W * .085, ey + W * .09, cx + W * .085, ey + W * .15], fill=(120, 170, 255, 110))
        img.alpha_composite(blush.filter(ImageFilter.GaussianBlur(W * .018)))
        d = ImageDraw.Draw(img)
    # eyes: big shiny ovals with sparkles
    ew, eh = (W * .095, W * .125) if not simple else (W * .12, W * .15)
    for sx in (1, -1):
        cx = W / 2 + sx * W * .19
        d.ellipse([cx - ew, ey - eh, cx + ew, ey + eh], fill=ink)
        d.ellipse([cx - ew * .62, ey - eh * .74, cx + ew * .62, ey + eh * .7], fill=(18, 30, 70, 255))
        d.ellipse([cx - ew * .5, ey - eh * .62, cx + ew * .02, ey - eh * .14], fill=(255, 255, 255, 255))
        if not simple:
            d.ellipse([cx + ew * .12, ey + eh * .12, cx + ew * .38, ey + eh * .38], fill=(255, 255, 255, 230))
    # nose: small soft heart-ish triangle
    ny, nw = ey + W * .15, W * (.045 if not simple else .07)
    d.polygon([(W / 2 - nw, ny - nw * .5), (W / 2 + nw, ny - nw * .5), (W / 2, ny + nw * .62)], fill=(150, 190, 255, 255))
    d.ellipse([W / 2 - nw, ny - nw * .85, W / 2 - nw * .05, ny + nw * .05], fill=(150, 190, 255, 255))
    d.ellipse([W / 2 + nw * .05, ny - nw * .85, W / 2 + nw, ny + nw * .05], fill=(150, 190, 255, 255))
    # whiskers
    wc = (190, 215, 255, 235)
    lw = int(W * (.016 if not simple else .03))
    rows = [(0.0, -0.05), (0.04, 0.0), (0.08, 0.05)] if not simple else [(0.01, -0.03), (0.07, 0.04)]
    for sx in (1, -1):
        for oy, tilt in rows:
            x0, y0 = W / 2 + sx * W * (.30 if not simple else .27), ny + W * oy
            x1, y1 = W / 2 + sx * W * .46, ny + W * oy + W * tilt
            d.line([(x0, y0), (x1, y1)], fill=wc, width=lw)
            for (x, y) in ((x0, y0), (x1, y1)):
                d.ellipse([x - lw / 2, y - lw / 2, x + lw / 2, y + lw / 2], fill=wc)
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
