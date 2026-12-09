"""Builds every bundled mod asset + ui/mods/catalog.json. Run from repo root:
    python tools/make_assets.py
Needs: pillow, numpy, fonttools, ffmpeg (for sounds)."""
import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import make_cursors  # noqa
import make_skies  # noqa

ROOT = Path("ui/mods")
SR = 44100


# ================================================================ sounds (original synth)
def env(n, a=.005, r=.25, sus=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    return e * np.exp(-t / r) if sus is None else e


def tone(freqs, dur, shape="sine", harm=None):
    """freqs: array of instantaneous frequency (Hz) of length n, or float"""
    n = int(SR * dur)
    f = np.full(n, freqs) if np.isscalar(freqs) else np.asarray(freqs)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if harm:
        return sum(a * np.sin(ph * (k + 1)) for k, a in enumerate(harm))
    if shape == "square":
        return np.sign(np.sin(ph)) * .5
    if shape == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    return np.sin(ph)


def glide(f0, f1, dur, curve=1.0):
    n = int(SR * dur)
    t = np.linspace(0, 1, n) ** curve
    return f0 * (f1 / f0) ** t


def s_mew():
    d = .42
    n = int(SR * d)
    t = np.linspace(0, 1, n)
    f = 620 + 520 * np.sin(np.pi * np.clip(t * 1.25, 0, 1)) ** 1.3 - 180 * t
    f = f * (1 + .012 * np.sin(2 * np.pi * 7 * t * d))
    x = tone(f, d, harm=[1, .55, .35, .22, .12, .07])
    a = np.minimum(1, t / .08) * np.clip((1 - t) / .35, 0, 1) ** 1.4
    return x * a * .55


def s_pop():
    d = .14
    x = tone(glide(900, 260, d, .5), d) * env(int(SR * d), .002, .04)
    return x * .8


def s_bubble():
    d = .22
    x = tone(glide(300, 1150, d, .7), d) * env(int(SR * d), .004, .09)
    return x * .7


def s_chime():
    d = 1.1
    n = int(SR * d)
    x = sum(a * np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / SR / dec)
            for f, a, dec in ((1318.5, 1, .55), (1975.5, .5, .35), (2637, .3, .25), (3951, .15, .15)))
    return x * env(n, .003, 10) * .35


def s_boing():
    d = .45
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 180 + 260 * np.exp(-t * 6) * (1 + .5 * np.sin(2 * np.pi * 14 * t))
    return tone(f, d, "tri") * env(n, .003, .18) * .7


def s_blip():
    parts = []
    for f in (988, 784, 659, 523, 392):
        d = .075
        parts.append(tone(f, d, "square") * env(int(SR * d), .001, .06))
    return np.concatenate(parts) * .35


def s_blip_up():
    parts = []
    for f in (523, 784, 1047):
        d = .06
        parts.append(tone(f, d, "square") * env(int(SR * d), .001, .05))
    return np.concatenate(parts) * .3


def s_sparkle():
    parts = []
    for i, f in enumerate((1568, 2093, 2637, 3136, 4186)):
        d = .09
        parts.append(np.sin(2 * np.pi * f * np.arange(int(SR * d)) / SR) * env(int(SR * d), .002, .07) * (1 - i * .1))
    tail = s_chime()[:int(SR * .3)] * .5
    return np.concatenate(parts + [tail]) * .55


def s_soft():
    d = .25
    n = int(SR * d)
    x = tone(glide(170, 70, d, .6), d) * env(n, .004, .09)
    noise = np.random.default_rng(3).normal(size=n) * env(n, .001, .02) * .2
    return (x + noise) * .8


def s_glitch():
    rng = np.random.default_rng(9)
    parts = []
    for _ in range(9):
        d = rng.uniform(.02, .05)
        f = rng.choice([110, 220, 440, 880, 1760])
        parts.append(tone(f, d, "square") * (rng.random() * .6 + .4))
    return np.concatenate(parts) * env(sum(len(p) for p in parts), .001, .2) * .35


def s_boo():
    d = .9
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 260 + 90 * np.sin(2 * np.pi * 5.5 * t) - 120 * t
    x = tone(f, d, harm=[1, .4, .25, .1])
    a = np.minimum(1, t / .15) * np.clip((d - t) / .4, 0, 1)
    return x * a * .5


def s_jingle():
    parts = []
    for f in (1568, 1976, 2349, 3136):
        dd = .12
        n = int(SR * dd)
        x = sum(np.sin(2 * np.pi * f * k * np.arange(n) / SR) * a for k, a in ((1, 1), (2.76, .3), (5.4, .12)))
        parts.append(x * env(n, .002, .09))
    shake = np.random.default_rng(4).normal(size=int(SR * .25)) * env(int(SR * .25), .002, .06) * .15
    return np.concatenate(parts + [shake]) * .4


def s_hop():
    d = .16
    return tone(glide(500, 1300, d, .4), d) * env(int(SR * d), .003, .06) * .7


# ---- lo-fi pack: soft keys, warm and a little dusty
def _crackle(n, amt=.04, seed=5):
    r = np.random.default_rng(seed)
    x = r.normal(size=n) * .006
    pops = r.random(n) > .9993
    return x + pops * r.normal(size=n) * amt


def _keys(freqs, dur, decay=.6):
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / decay) * (1 + .3 * np.sin(2 * np.pi * f * 2 * t)) for f in freqs)
    return x * np.minimum(1, t / .01) / len(freqs)


def s_lofi_chord():
    x = _keys([261.6, 311.1, 392.0, 466.2], 1.4, .7)
    x = x + _crackle(len(x))
    return np.convolve(x, np.ones(6) / 6, "same") * .8


def s_lofi_tap():
    x = _keys([523.3, 784.0], .35, .12)
    return np.convolve(x + _crackle(len(x), .02, 7), np.ones(5) / 5, "same") * .8


def s_lofi_drop():
    d = .7
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (330 - 140 * t) * t) * np.exp(-t / .3)
    return np.convolve(x + _crackle(n, .03, 9), np.ones(7) / 7, "same") * .7


def s_vinyl_pop():
    n = int(SR * .18)
    r = np.random.default_rng(11)
    x = r.normal(size=n) * env(n, .0005, .012) + np.sin(2 * np.pi * 180 * np.arange(n) / SR) * env(n, .001, .04) * .5
    return np.convolve(x, np.ones(4) / 4, "same") * .8


# ---- retro pack: 8-bit
def s_coin():
    a = tone(988, .07, "square") * env(int(SR * .07), .001, 1)
    b = tone(1319, .28, "square") * env(int(SR * .28), .001, .12)
    return np.concatenate([a, b]) * .3


def s_8bit_jump():
    d = .18
    return tone(glide(260, 820, d, .8), d, "square") * env(int(SR * d), .002, .1) * .3


def s_8bit_fall():
    d = .9
    n = int(SR * d)
    t = np.arange(n) / SR
    f = 880 * (1 - t / d) ** 1.4 + 70 + 25 * np.sin(2 * np.pi * 14 * t)
    return tone(f, d, "square") * env(n, .002, .5) * .28


def s_power_down():
    parts = []
    for f in (784, 659, 523, 440, 349, 262, 196):
        dd = .06
        parts.append(tone(f, dd, "tri") * env(int(SR * dd), .001, .05))
    return np.concatenate(parts) * .5


def s_laser():
    d = .25
    return tone(glide(1800, 220, d, .5), d, "square") * env(int(SR * d), .001, .12) * .26


def s_silent():
    return np.zeros(int(SR * .05))


SOUNDS = [
    # id, name, vibe, fn, usable for
    ("mew", "Mew", "cute", s_mew, ("death", "jump")),
    ("pop", "Pop", "cute", s_pop, ("death", "jump")),
    ("bubble", "Bubble", "cute", s_bubble, ("death", "jump")),
    ("chime", "Chime", "cute", s_chime, ("death",)),
    ("sparkle", "Sparkle", "cute", s_sparkle, ("death", "jump")),
    ("boing", "Boing", "cute", s_boing, ("death", "jump")),
    ("blip", "Game over", "clean", s_blip, ("death",)),
    ("blip_up", "Blip", "clean", s_blip_up, ("jump",)),
    ("soft", "Soft thud", "clean", s_soft, ("death", "jump")),
    ("glitch", "Glitch", "clean", s_glitch, ("death",)),
    ("boo", "Boo", "season", s_boo, ("death",)),
    ("jingle", "Jingle", "season", s_jingle, ("death", "jump")),
    ("hop", "Hop", "season", s_hop, ("jump",)),
    ("lofi_chord", "Lo-fi chord", "lofi", s_lofi_chord, ("death",)),
    ("lofi_drop", "Lo-fi drop", "lofi", s_lofi_drop, ("death",)),
    ("lofi_tap", "Lo-fi tap", "lofi", s_lofi_tap, ("jump",)),
    ("vinyl_pop", "Vinyl pop", "lofi", s_vinyl_pop, ("death", "jump")),
    ("coin", "Coin", "retro", s_coin, ("jump",)),
    ("8bit_jump", "8-bit jump", "retro", s_8bit_jump, ("jump",)),
    ("8bit_fall", "8-bit fall", "retro", s_8bit_fall, ("death",)),
    ("power_down", "Power down", "retro", s_power_down, ("death",)),
    ("laser", "Laser", "retro", s_laser, ("death", "jump")),
    ("silent", "Silent", "clean", s_silent, ("death", "jump")),
]


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def build_sounds():
    out = ROOT / "sounds"
    out.mkdir(parents=True, exist_ok=True)
    cat = []
    with tempfile.TemporaryDirectory() as td:
        for sid, name, vibe, fn, uses in SOUNDS:
            x = fn()
            x = np.concatenate([np.zeros(int(SR * .01)), x, np.zeros(int(SR * .05))])
            wav = Path(td) / f"{sid}.wav"
            write_wav(wav, x)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "5", str(out / f"{sid}.ogg")], check=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libmp3lame", "-q:a", "3", str(out / f"{sid}.mp3")], check=True)
            cat.append({"id": sid, "name": name, "vibe": vibe, "uses": list(uses), "src": f"mods/sounds/{sid}.mp3"})
    return cat


# ================================================================ fonts (SIL OFL)
FONT_SRC = Path("/tmp/fontdl")
LOCAL = Path("/usr/share/fonts/truetype/google-fonts")
FONTS = [
    # id, name, vibe, file, variable axes
    ("fredoka", "Fredoka", "cute", FONT_SRC / "Fredoka%5Bwdth,wght%5D.ttf", {"wght": 600, "wdth": 100}),
    ("comfortaa", "Comfortaa", "cute", FONT_SRC / "Comfortaa%5Bwght%5D.ttf", {"wght": 700}),
    ("quicksand", "Quicksand", "cute", FONT_SRC / "Quicksand%5Bwght%5D.ttf", {"wght": 700}),
    ("baloo", "Baloo 2", "cute", FONT_SRC / "Baloo2%5Bwght%5D.ttf", {"wght": 700}),
    ("nunito", "Nunito", "cute", FONT_SRC / "Nunito%5Bwght%5D.ttf", {"wght": 800}),
    ("sniglet", "Sniglet", "cute", FONT_SRC / "Sniglet-Regular.ttf", None),
    ("delius", "Delius", "cute", FONT_SRC / "Delius-Regular.ttf", None),
    ("pacifico", "Pacifico", "cute", FONT_SRC / "Pacifico-Regular.ttf", None),
    ("inter", "Inter", "clean", FONT_SRC / "Inter%5Bopsz,wght%5D.ttf", {"wght": 600, "opsz": 14}),
    ("poppins", "Poppins", "clean", LOCAL / "Poppins-Bold.ttf", None),
    ("spacegrotesk", "Space Grotesk", "clean", FONT_SRC / "SpaceGrotesk%5Bwght%5D.ttf", {"wght": 600}),
    ("jetbrains", "JetBrains Mono", "clean", FONT_SRC / "JetBrainsMono%5Bwght%5D.ttf", {"wght": 600}),
    ("orbitron", "Orbitron", "clean", FONT_SRC / "Orbitron%5Bwght%5D.ttf", {"wght": 700}),
    ("pressstart", "Press Start 2P", "clean", FONT_SRC / "PressStart2P-Regular.ttf", None),
    ("creepster", "Creepster", "season", FONT_SRC / "Creepster-Regular.ttf", None),
    ("hennypenny", "Henny Penny", "season", FONT_SRC / "HennyPenny-Regular.ttf", None),
    ("berkshire", "Berkshire Swash", "season", FONT_SRC / "BerkshireSwash-Regular.ttf", None),
]

OFL_NOTE = """These fonts are licensed under the SIL Open Font License 1.1 (https://openfontlicense.org).
Fredoka, Comfortaa, Quicksand, Baloo 2, Nunito, Sniglet, Delius, Pacifico, Inter, Poppins,
Space Grotesk, JetBrains Mono, Orbitron, Press Start 2P, Creepster, Henny Penny and
Berkshire Swash are by their respective authors and were
obtained from the Google Fonts repository (github.com/google/fonts). Variable fonts were instanced
to a single static weight; no other changes were made.
"""


def build_fonts():
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    out = ROOT / "fonts"
    out.mkdir(parents=True, exist_ok=True)
    cat = []
    for fid, name, vibe, src, axes in FONTS:
        f = TTFont(str(src))
        if axes:
            f = instancer.instantiateVariableFont(f, axes)
        f.save(str(out / f"{fid}.ttf"))
        cat.append({"id": fid, "name": name, "vibe": vibe, "file": f"mods/fonts/{fid}.ttf"})
    (out / "OFL-NOTICE.txt").write_text(OFL_NOTE)
    return cat


# ================================================================ visuals on/off images
def scene(w=240, h=135, sky_top="#5f9fe0", sky_bot="#cfe5fa", gray=False, grass=True, jaggy=False, quality=1.0):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    def hx(c):
        return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    for y in range(int(h * .62)):
        t = y / (h * .62)
        a, b = hx(sky_top), hx(sky_bot)
        col = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
        if gray:
            col = (150, 152, 158)
        d.line([(0, y), (w, y)], fill=col)
    if not gray:
        for cx, cy, r in ((50, 26, 12), (64, 22, 15), (80, 27, 11), (170, 36, 9), (182, 32, 12), (195, 37, 9)):
            d.ellipse([cx - r, cy - r * .7, cx + r, cy + r * .7], fill=(255, 255, 255))
    gy = int(h * .62)
    d.rectangle([0, gy, w, h], fill=(86, 160, 84))
    # a block "house"
    d.polygon([(130, gy + 6), (176, gy - 4), (176, gy + 34), (130, gy + 44)], fill=(214, 120, 96))
    d.polygon([(176, gy - 4), (205, gy + 4), (205, gy + 38), (176, gy + 34)], fill=(170, 90, 74))
    d.polygon([(126, gy + 7), (170, gy - 24), (209, gy + 4), (176, gy - 6)], fill=(90, 92, 120))
    if grass:
        rng = np.random.default_rng(2)
        for _ in range(420):
            x = rng.uniform(0, w)
            y = rng.uniform(gy + 2, h)
            if 128 < x < 210 and y < gy + 46:
                continue
            l = 2 + (y - gy) / (h - gy) * 6
            d.line([(x, y), (x + rng.uniform(-1.5, 1.5), y - l)], fill=(60 + int(rng.random() * 40), 140 + int(rng.random() * 50), 60), width=1)
    # a diagonal pole to show anti-aliasing
    if jaggy:
        small = Image.new("RGB", (w // 4, h // 4))
        img2 = img.resize((w // 4, h // 4), Image.NEAREST)
        d2 = ImageDraw.Draw(img2)
        d2.line([(4, h // 4 - 2), (24, 6)], fill=(240, 240, 240), width=1)
        img = img2.resize((w, h), Image.NEAREST)
    else:
        big = img.resize((w * 4, h * 4), Image.NEAREST)
        d3 = ImageDraw.Draw(big)
        d3.line([(16 * 4 // 1, (h - 8) * 4), (96 * 4, 24 * 4)], fill=(240, 240, 240), width=16)
        img = big.resize((w, h), Image.LANCZOS)
    if quality < 1:
        img = img.resize((int(w * quality), int(h * quality)), Image.BILINEAR).resize((w, h), Image.NEAREST)
    return img


def build_visuals():
    out = ROOT / "visuals"
    out.mkdir(parents=True, exist_ok=True)
    pairs = {
        "graysky": (scene(), scene(gray=True)),
        "grass": (scene(grass=False), scene(grass=True)),
        "msaa": (scene(jaggy=True), scene()),
        "quality": (scene(quality=.35, grass=False), scene()),
    }
    for k, (off, on) in pairs.items():
        off.save(out / f"{k}_off.jpg", quality=90)
        on.save(out / f"{k}_on.jpg", quality=90)


# ================================================================ catalog
def _look(i, name, vibe, sky, cursor, shift, font, death, jump, quality="pretty", fullscreen=False):
    return {"id": i, "name": name, "vibe": vibe, "sky": sky, "cursor": cursor, "shiftlock": shift, "font": font,
            "death": death, "jump": jump,
            "visuals": {"quality": quality, "graySky": False, "grass": "default", "fullscreen": fullscreen, "api": "auto"}}


BUILTIN_LOOKS = [
    _look("cutecore", "Cutecore", "cute", "cotton_candy", "paw-pink", "sl-heart-pink", "fredoka", "mew", "bubble"),
    _look("kittynight", "Kitty Night", "cute", "kitty_night", "kitty-lavender", "sl-kitty-lavender", "comfortaa", "chime", "pop"),
    _look("strawberry", "Strawberry Milk", "cute", "strawberry_milk", "heart-rose", "sl-dot-pink", "quicksand", "sparkle", "boing"),
    _look("meow", "=^.^=", "cute", "lavender_dream", "meow-pink", "sl-meow-pink", "nunito", "mew", "pop"),
    _look("midnight", "Midnight", "clean", "midnight", "pointer-sky", "sl-gap-sky", "inter", "blip", "", fullscreen=True),
    _look("frost", "Frost", "clean", "frost", "arrow-white", "sl-plus-white", "spacegrotesk", "soft", "", quality="ultra"),
    _look("void", "Void", "clean", "void", "ring-white", "sl-dot-white", "orbitron", "glitch", "blip_up", quality="default", fullscreen=True),
    _look("halloween", "Spooky", "season", "halloween", "pumpkin-classic", "sl-ghost-classic", "creepster", "boo", "pop"),
    _look("easter", "Springtime", "season", "easter", "bunny-classic", "sl-bunny-pastel", "hennypenny", "chime", "hop"),
    _look("christmas", "Cozy Christmas", "season", "christmas", "candycane-classic", "sl-snowflake-classic", "berkshire", "jingle", "jingle"),
]


def main():
    cur = make_cursors.build()
    skies = make_skies.build(full=True)
    sounds = build_sounds()
    fonts = build_fonts()
    build_visuals()
    catalog = {"skies": skies, "cursors": cur["cursors"], "shiftlock": cur["shiftlock"], "fonts": fonts,
               "sounds": sounds, "looks": BUILTIN_LOOKS, "cursorColors": cur["cursorColors"],
               "cursorShapes": cur["cursorShapes"], "shiftShapes": cur["shiftShapes"], "seasonVariants": cur["seasonVariants"]}
    (ROOT / "catalog.json").write_text(json.dumps(catalog, indent=1))
    print("catalog:", {k: len(v) for k, v in catalog.items()})


if __name__ == "__main__":
    main()
