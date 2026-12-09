"""Strict checks for files people upload or share.

Rule: nothing a user gives ROcat is ever kept as-is. Images are decoded to raw
pixels and written out as a brand-new PNG, fonts are parsed and rebuilt from an
allowlist of tables, WAV audio is decoded and re-written. Anything that hides
inside a file (appended data, extra chunks, metadata, "polyglot" tricks) is
dropped on the way, so a shared look can only ever pass on clean pictures,
fonts and sounds. OGG/MP3 can't be re-encoded without extra tools, so they are
checked frame-by-frame instead and stripped of anything before/after the audio.
"""
import io
import struct
import wave

from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 40_000_000

IMAGE_FORMATS = {"PNG", "JPEG", "WEBP", "GIF", "BMP", "ICO"}
MAX_IMAGE = 8 * 1024 * 1024
MAX_FONT = 10 * 1024 * 1024
MAX_SOUND = 5 * 1024 * 1024


class BadFile(ValueError):
    pass


def _open_image(data, max_side=4096):
    if not data or len(data) > MAX_IMAGE:
        raise BadFile("Image is empty or larger than 8 MB")
    try:
        im = Image.open(io.BytesIO(data))
        im.verify()                                   # structural check
        im = Image.open(io.BytesIO(data))             # verify() leaves it unusable, reopen
        if im.format not in IMAGE_FORMATS:
            raise BadFile("Use a PNG, JPG, WEBP, GIF or BMP image")
        if max(im.size) > max_side:
            raise BadFile(f"Image is too large (max {max_side}px)")
        im.seek(0)                                    # animated files: first frame only
        im = ImageOps.exif_transpose(im) if im.format == "JPEG" else im
        im.load()
    except BadFile:
        raise
    except Exception:
        raise BadFile("That file isn't a valid image")
    return im


def _fresh_png(im):
    """Copy only the pixels into a new image and encode it; no metadata survives."""
    clean = Image.new("RGBA", im.size)
    clean.putdata(list(im.convert("RGBA").getdata()))
    buf = io.BytesIO()
    clean.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def clean_cursor(data, tip="center"):
    """-> (game_png 64x64, preview_png 256x256). Must look like a cursor: some
    transparency and something visible. tip='topleft' puts the image's top-left
    (an arrow's point) where Roblox puts the mouse (the centre)."""
    im = _open_image(data, 1024).convert("RGBA")
    a = im.getchannel("A")
    total = im.width * im.height
    hist = a.histogram()
    transparent = sum(hist[:16]) / total
    visible = sum(hist[64:]) / total
    if transparent < 0.08:
        raise BadFile("That doesn't look like a cursor: it needs a transparent background")
    if visible < 0.01:
        raise BadFile("That image is (almost) fully transparent")
    bbox = a.point(lambda v: 255 if v > 8 else 0).getbbox()
    im = im.crop(bbox)

    def place(canvas, box):
        c = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
        k = min(box / im.width, box / im.height, 1.0 if canvas == 64 else 4.0)
        sm = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        if tip == "topleft":
            c.alpha_composite(sm, (canvas // 2, canvas // 2))
        else:
            c.alpha_composite(sm, ((canvas - sm.width) // 2, (canvas - sm.height) // 2))
        return c

    game = place(64, 30 if tip == "topleft" else 48)
    hd = place(256, 120 if tip == "topleft" else 192)
    return _fresh_png(game), _fresh_png(hd)


def clean_sky_face(data):
    im = _open_image(data, 4096).convert("RGB").resize((512, 512), Image.LANCZOS)
    return _fresh_png(im)


def clean_image(data, size=None):
    im = _open_image(data, 4096)
    if size:
        im = im.convert("RGBA")
        im.thumbnail((size, size), Image.LANCZOS)
    return _fresh_png(im)


SAFE_FONT_TABLES = {"cmap", "head", "hhea", "hmtx", "maxp", "name", "OS/2", "post", "glyf", "loca", "CFF ",
                    "kern", "GPOS", "GSUB", "GDEF", "gasp", "prep", "fpgm", "cvt "}


def clean_font(data):
    """Parse the font and rebuild it with standard tables only. Returns TTF/OTF bytes."""
    if not data or len(data) > MAX_FONT:
        raise BadFile("Font is empty or larger than 10 MB")
    from fontTools.ttLib import TTFont
    try:
        f = TTFont(io.BytesIO(data), lazy=False, recalcBBoxes=False)
        tags = set(f.keys())
    except Exception:
        raise BadFile("That file isn't a valid font")
    if "fvar" in tags:
        raise BadFile("Variable fonts aren't supported, use a regular (static) font file")
    if "cmap" not in tags or not ({"glyf", "CFF "} & tags):
        raise BadFile("That font has no usable letters")
    for t in list(tags):
        if t not in SAFE_FONT_TABLES and t != "GlyphOrder":
            del f[t]
    try:
        f.getBestCmap()
        buf = io.BytesIO()
        f.save(buf)
    except Exception:
        raise BadFile("That font is damaged")
    out = buf.getvalue()
    if len(out) > MAX_FONT:
        raise BadFile("Font is too large")
    return out


def _clean_wav(data):
    try:
        with wave.open(io.BytesIO(data)) as w:
            if w.getsampwidth() not in (1, 2, 3, 4) or w.getnchannels() not in (1, 2) or not 8000 <= w.getframerate() <= 96000:
                raise BadFile("Unsupported WAV format")
            if w.getnframes() > w.getframerate() * 30:
                raise BadFile("Sound is longer than 30 seconds")
            frames = w.readframes(w.getnframes())
            params = w.getparams()
    except BadFile:
        raise
    except Exception:
        raise BadFile("That isn't a valid WAV file")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as o:
        o.setparams(params)
        o.writeframes(frames)
    return buf.getvalue(), "wav"


def _clean_ogg(data):
    """Walk every Ogg page; keep exactly the pages, drop anything else."""
    pos, out, vorbis = 0, bytearray(), False
    while pos < len(data):
        if data[pos:pos + 4] != b"OggS" or pos + 27 > len(data):
            if out:
                break                                    # trailing junk: cut it off
            raise BadFile("That isn't a valid OGG file")
        nseg = data[pos + 26]
        segs = data[pos + 27:pos + 27 + nseg]
        size = 27 + nseg + sum(segs)
        if pos + size > len(data):
            raise BadFile("That OGG file is cut off")
        page = data[pos:pos + size]
        if b"vorbis" in page[:80] or b"OpusHead" in page[:80]:
            vorbis = True
        out += page
        pos += size
    if not vorbis:
        raise BadFile("That OGG file has no Vorbis/Opus audio")
    return bytes(out), "ogg"


_MP3_BITRATES = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
_MP3_RATES = [44100, 48000, 32000, 0]


def _clean_mp3(data):
    """Skip an ID3 tag, then keep only a run of valid MPEG-1 Layer III frames."""
    pos = 0
    if data[:3] == b"ID3" and len(data) > 10:
        sz = (data[6] << 21) | (data[7] << 14) | (data[8] << 7) | data[9]
        pos = 10 + sz
    start, frames = pos, 0
    while pos + 4 <= len(data):
        h = struct.unpack(">I", data[pos:pos + 4])[0]
        if (h >> 21) & 0x7FF != 0x7FF:
            break
        version, layer = (h >> 19) & 3, (h >> 17) & 3
        br, sr, pad = _MP3_BITRATES[(h >> 12) & 15], _MP3_RATES[(h >> 10) & 3], (h >> 9) & 1
        if version != 3 or layer != 1 or not br or not sr:
            break
        flen = 144000 * br // sr + pad
        if flen < 4 or pos + flen > len(data):
            break
        pos += flen
        frames += 1
    if frames < 2:
        raise BadFile("That isn't a valid MP3 file")
    return data[start:pos], "mp3"


def clean_sound(data):
    """-> (bytes, ext)"""
    if not data or len(data) > MAX_SOUND:
        raise BadFile("Sound is empty or larger than 5 MB")
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return _clean_wav(data)
    if data[:4] == b"OggS":
        return _clean_ogg(data)
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return _clean_mp3(data)
    raise BadFile("Use an OGG, MP3 or WAV sound")
