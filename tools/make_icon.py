"""ROcat app icon: the cat-head "O" from the logo on a blue-to-pink gradient.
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


def main_icon():
    small = 256
    g = gradient(small, (59, 130, 246), (236, 72, 153)).resize((S, S), Image.BICUBIC)
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    base.paste(g, (0, 0), rounded_mask(S, 230))
    # soft top light
    gl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([-200, -520, S + 200, 430], fill=(255, 255, 255, 46))
    base.alpha_composite(Image.composite(gl, Image.new("RGBA", (S, S)), rounded_mask(S, 230)))
    # cat head with shadow
    head = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cat_head(ImageDraw.Draw(head), S / 2, S * .56, S * .3, (255, 255, 255, 255))
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh.putalpha(head.split()[3].filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .28)))
    base.alpha_composite(sh, (0, 18))
    base.alpha_composite(head)
    d = ImageDraw.Draw(base)
    face = (190, 80, 170, 255)
    cx, cy = S / 2, S * .56
    for ex in (cx - S * .115, cx + S * .115):        # happy ^ ^ eyes
        d.line([(ex - 52, cy + 14), (ex, cy - 34), (ex + 52, cy + 14)], fill=face, width=30, joint="curve")
        for px in (ex - 52, ex + 52):
            d.ellipse([px - 15, cy - 1, px + 15, cy + 29], fill=face)
        d.ellipse([ex - 15, cy - 49, ex + 15, cy - 19], fill=face)
    d.polygon([(cx - 26, cy + 58), (cx + 26, cy + 58), (cx, cy + 86)], fill=face)   # nose
    return base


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
    save(main_icon(), "ROcat")
    save(photo_icon("ui/img/kitten.png", tint_bg=(255, 228, 240, 255)), "alt-kitten")
    save(photo_icon("ui/img/angels.jpg"), "alt-angels")
    print("icons written")
