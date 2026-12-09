"""Client mods: writes a "look" (sky, cursors, font, sounds) into a Roblox version
folder, and puts every original file back afterwards.

How it stays safe
  * Before a file is changed for the first time, the original is copied to
    %APPDATA%/ROcat/backups/<version>/... (or recorded as "did not exist").
  * Every apply first restores everything to vanilla, then writes the new look,
    so switching looks never stacks changes.
  * Roblox replaces the whole version folder when it updates, so backups are
    kept per version.
"""
import base64
import io
import json
import shutil
import struct
import uuid
from pathlib import Path

from PIL import Image

from . import optimize

import re

FACES = ("bk", "dn", "ft", "lf", "rt", "up")
MAX_IMPORT = 25 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000      # refuse "decompression bomb" images

# Candidate locations; a candidate is used if it already exists (else all are written).
CURSOR_TARGETS = {
    "arrow": ["content/textures/Cursors/KeyboardMouse/ArrowCursor.png",
              "content/textures/KeyboardMouse/Cursors/ArrowCursor.png",
              "content/textures/ArrowCursor.png"],
    "arrowFar": ["content/textures/Cursors/KeyboardMouse/ArrowFarCursor.png",
                 "content/textures/KeyboardMouse/Cursors/ArrowFarCursor.png",
                 "content/textures/ArrowFarCursor.png"],
}
SHIFTLOCK_TARGETS = ["content/textures/MouseLockedCursor.png"]
SKY_DIRS = ["PlatformContent/pc/textures/sky", "content/textures/sky", "content/sky"]
SOUND_TARGETS = {"death": ["content/sounds/ouch.ogg"], "jump": ["content/sounds/action_jump.mp3"]}
FONT_FILE = "content/fonts/RoCatFont.ttf"
FONT_FAMILIES = "content/fonts/families"

QUALITY = {
    "performance": {"DFIntDebugFRMQualityLevelOverride": 3, "FIntDebugForceMSAASamples": 0},
    "pretty": {"DFIntDebugFRMQualityLevelOverride": 18, "FIntDebugForceMSAASamples": 4,
               "DFFlagTextureQualityOverrideEnabled": True, "DFIntTextureQualityOverride": 3},
    "ultra": {"DFIntDebugFRMQualityLevelOverride": 21, "FIntDebugForceMSAASamples": 8,
              "DFFlagTextureQualityOverrideEnabled": True, "DFIntTextureQualityOverride": 3},
}


def look_flags(look):
    """Fast flags from a look's Visuals settings (allowlisted flags only)."""
    if not look:
        return {}
    v = look.get("visuals") or {}
    f = dict(QUALITY.get(v.get("quality", "default"), {}))
    if v.get("graySky"):
        f["FFlagDebugSkyGray"] = True
    g = v.get("grass", "default")
    if g == "off":
        f.update(FIntFRMMinGrassDistance=0, FIntFRMMaxGrassDistance=0)
    elif g == "max":
        f.update(FIntFRMMinGrassDistance=0, FIntFRMMaxGrassDistance=300)
    if v.get("fullscreen"):
        f["FFlagHandleAltEnterFullscreenManually"] = False
    if v.get("api") in optimize.API:
        f[optimize.API[v["api"]]] = True
    return {k: optimize._fmt(val) for k, val in f.items()}


# ------------------------------------------------------------------ texture writers
def _dds_bgra(img):
    img = img.convert("RGBA")
    w, h = img.size
    r, g, b, a = img.split()
    data = Image.merge("RGBA", (b, g, r, a)).tobytes()
    hdr = struct.pack("<4sIIIIIII44sIIIIIIIIIIIII", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x8, h, w,
                      w * 4, 0, 1, b"\0" * 44,
                      32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000,
                      0x1000, 0, 0, 0, 0)
    return hdr + data


def _ktx1_rgba(img):
    img = img.convert("RGBA")
    w, h = img.size
    data = img.tobytes()
    ident = bytes([0xAB, 0x4B, 0x54, 0x58, 0x20, 0x31, 0x31, 0xBB, 0x0D, 0x0A, 0x1A, 0x0A])
    hdr = ident + struct.pack("<13I", 0x04030201, 0x1401, 1, 0x1908, 0x8058, 0x1908, w, h, 0, 0, 1, 1, 0)
    return hdr + struct.pack("<I", len(data)) + data


def encode_like(original_bytes, img):
    """Write the sky face in the same container the original .tex uses."""
    head = original_bytes[:12] if original_bytes else b""
    if head.startswith(b"DDS "):
        return _dds_bgra(img)
    if head[:1] == b"\xab" and b"KTX" in head:
        return _ktx1_rgba(img)
    if head.startswith(b"\x89PNG"):
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()
    return None  # unknown format: leave the sky alone


# ------------------------------------------------------------------ manager
class ModManager:
    def __init__(self, data_dir, assets_dir, store):
        self.data_dir = Path(data_dir)
        self.assets = Path(assets_dir)          # ui/mods
        self.custom = self.data_dir / "custom"  # imported files
        self.store = store
        self._catalog = None

    @property
    def catalog(self):
        if self._catalog is None:
            self._catalog = json.loads((self.assets / "catalog.json").read_text(encoding="utf-8"))
        return self._catalog

    # -------------------------------------------------------------- look lookup
    def looks(self):
        return self.store.d.setdefault("looks", [])

    def look(self, lid):
        return next((l for l in self.looks() if l["id"] == lid), None)

    def ensure_builtin_looks(self):
        """Adds new built-in looks and repairs ones that point at content that no longer exists."""
        valid = {k: {x["id"] for x in self.catalog.get(k, [])} for k in ("skies", "cursors", "shiftlock", "fonts", "sounds")}
        slots = {"sky": "skies", "cursor": "cursors", "shiftlock": "shiftlock", "font": "fonts", "death": "sounds", "jump": "sounds"}
        by_id = {l["id"]: l for l in self.catalog["looks"]}
        have = {l["id"] for l in self.looks()}
        for l in self.catalog["looks"]:
            if l["id"] not in have:
                self.looks().append(dict(l, builtin=True))
        for l in self.looks():
            for slot, kind in slots.items():
                v = l.get(slot) or ""
                if v and not v.startswith("custom:") and v not in valid[kind]:
                    l[slot] = by_id[l["id"]].get(slot, "") if l.get("builtin") and l["id"] in by_id else ""

    def custom_items(self, kind):
        return self.store.d.setdefault("customMods", {}).setdefault(kind, [])

    # -------------------------------------------------------------- source files
    def _valid_ids(self, kind):
        return {x["id"] for x in self.catalog.get(kind, [])}

    def _src(self, kind, item_id):
        """Returns a path (or dict of paths for skies) for a catalog/custom item.
        Only ids that really exist are accepted, so a tampered look can't point
        ROcat at other files on the PC."""
        if not item_id or not isinstance(item_id, str):
            return None
        if not item_id.startswith("custom:") and item_id not in self._valid_ids(kind):
            return None
        if item_id.startswith("custom:"):
            it = next((c for c in self.custom_items(kind) if c["id"] == item_id), None)
            if not it:
                return None
            base = self.custom / kind / it["id"].split(":", 1)[1]
            if kind == "skies":
                return {f: base / f"{f}.png" for f in FACES}
            if kind in ("cursors", "shiftlock"):
                return base / "cursor.png"        # the 64px game file (hd.png is only the preview)
            return base / it["file"]
        if kind == "skies":
            return {f: self.assets / "skies" / item_id / f"{f}.png" for f in FACES}
        if kind == "cursors":
            return self.assets / "cursors" / f"{item_id}.png"
        if kind == "shiftlock":
            return self.assets / "shiftlock" / f"{item_id}.png"
        if kind == "fonts":
            return self.assets / "fonts" / f"{item_id}.ttf"
        if kind == "sounds":
            return self.assets / "sounds" / item_id  # extension chosen per target
        return None

    # -------------------------------------------------------------- backup / restore
    def _manifest_path(self, vdir):
        return self.data_dir / "backups" / Path(vdir).name / "manifest.json"

    def _manifest(self, vdir):
        p = self._manifest_path(vdir)
        return json.loads(p.read_text()) if p.exists() else {}

    def _save_manifest(self, vdir, m):
        p = self._manifest_path(vdir)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(m, indent=1))

    def _write(self, vdir, rel, data, manifest):
        vdir = Path(vdir)
        target = vdir / rel
        if rel not in manifest:
            bk = self._manifest_path(vdir).parent / "files" / rel
            if target.exists():
                bk.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, bk)
                manifest[rel] = "backup"
            else:
                manifest[rel] = "absent"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def restore(self, vdir):
        """Put every file ROcat touched in this version back to how Roblox shipped it."""
        vdir = Path(vdir)
        m = self._manifest(vdir)
        for rel, state in m.items():
            target = vdir / rel
            bk = self._manifest_path(vdir).parent / "files" / rel
            try:
                if state == "backup" and bk.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(bk, target)
                elif state == "absent" and target.exists():
                    target.unlink()
            except OSError:
                pass
        return len(m)

    def _original(self, vdir, rel):
        """Original bytes of a file (from backup if ROcat already changed it)."""
        m = self._manifest(vdir)
        bk = self._manifest_path(vdir).parent / "files" / rel
        if m.get(rel) == "backup" and bk.exists():
            return bk.read_bytes()
        p = Path(vdir) / rel
        return p.read_bytes() if p.exists() and rel not in m else None

    @staticmethod
    def _pick(vdir, candidates):
        existing = [c for c in candidates if (Path(vdir) / c).exists()]
        return existing or candidates

    # -------------------------------------------------------------- apply
    def apply(self, vdir, look):
        """Restore vanilla, then write the look. Returns a list of short notes."""
        vdir = Path(vdir)
        self.restore(vdir)
        notes = []
        if not look:
            return notes
        m = self._manifest(vdir)
        try:
            # cursors
            src = self._src("cursors", look.get("cursor"))
            if src and src.exists():
                data = src.read_bytes()
                for key in ("arrow", "arrowFar"):
                    for rel in self._pick(vdir, CURSOR_TARGETS[key]):
                        self._write(vdir, rel, data, m)
            src = self._src("shiftlock", look.get("shiftlock"))
            if src and src.exists():
                for rel in SHIFTLOCK_TARGETS:
                    self._write(vdir, rel, src.read_bytes(), m)
            # sky
            faces = self._src("skies", look.get("sky"))
            if faces and not (look.get("visuals") or {}).get("graySky"):
                wrote = False
                for sd in SKY_DIRS:
                    for f in FACES:
                        rel = f"{sd}/sky512_{f}.tex"
                        orig = self._original(vdir, rel)
                        if orig is None or not faces[f].exists():
                            continue
                        enc = encode_like(orig, Image.open(faces[f]))
                        if enc:
                            self._write(vdir, rel, enc, m)
                            wrote = True
                if not wrote:
                    notes.append("Sky skipped: this Roblox version stores its sky differently")
            # font
            src = self._src("fonts", look.get("font"))
            if src and src.exists():
                self._write(vdir, FONT_FILE, src.read_bytes(), m)
                fam = vdir / FONT_FAMILIES
                if fam.is_dir():
                    for j in fam.glob("*.json"):
                        if any(x in j.stem.lower() for x in ("emoji", "icon")):
                            continue
                        rel = f"{FONT_FAMILIES}/{j.name}"
                        raw = self._original(vdir, rel)
                        try:
                            d = json.loads(raw)
                        except Exception:
                            continue
                        for face in d.get("faces", []):
                            if "assetId" in face:
                                face["assetId"] = "rbxasset://fonts/RoCatFont.ttf"
                        self._write(vdir, rel, json.dumps(d).encode(), m)
                else:
                    notes.append("Font skipped: font list not found")
            # sounds
            for slot in ("death", "jump"):
                sid = look.get(slot)
                if not sid:
                    continue
                for rel in SOUND_TARGETS[slot]:
                    ext = rel.rsplit(".", 1)[1]
                    src = self._src("sounds", sid)
                    if sid.startswith("custom:"):
                        p = src
                    else:
                        p = src.with_suffix("." + ext)
                    if p and p.exists():
                        self._write(vdir, rel, p.read_bytes(), m)
        finally:
            self._save_manifest(vdir, m)
        return notes

    # -------------------------------------------------------------- imports
    def import_file(self, kind, paths, tip="center"):
        """Import files the user picked. Everything goes through validate.py first."""
        if kind not in ("skies", "cursors", "shiftlock", "fonts", "sounds"):
            raise ValueError("Unknown mod type")
        paths = [Path(p) for p in paths][:6]
        files = {}
        for p in paths:
            if not p.is_file() or p.stat().st_size > MAX_IMPORT:
                raise ValueError("File is missing or larger than 25 MB")
            files[p.stem] = p.read_bytes()
        if kind == "skies":
            got = {}
            for stem, data in files.items():
                key = next((f for f in FACES if stem.lower().endswith(f) or f"_{f}" in stem.lower()), None)
                if key:
                    got[key] = data
            if len(got) < 6:
                raise ValueError("Pick all 6 sky images (names ending in bk, dn, ft, lf, rt, up)")
            return self.import_bytes(kind, got, paths[0].stem.rsplit("_", 1)[0] or "My sky")
        return self.import_bytes(kind, {"file": files[paths[0].stem]}, paths[0].stem, tip=tip)

    @staticmethod
    def _clean_name(name):
        name = re.sub(r"[^\w \-.!'()&+]", "", str(name or ""))[:24].strip()
        return name or "Imported"

    def import_bytes(self, kind, files, name, tip="center", uses=None):
        """Validate + re-encode, then store under %APPDATA%/ROcat/custom. Returns the item."""
        from . import validate
        iid = uuid.uuid4().hex[:8]
        dest = self.custom / kind / iid
        out = {}
        if kind == "skies":
            if set(files) != set(FACES):
                raise ValueError("A sky needs all 6 faces")
            for f in FACES:
                out[f"{f}.png"] = validate.clean_sky_face(files[f])
            item = {"file": "ft.png"}
        elif kind in ("cursors", "shiftlock"):
            game, hd = validate.clean_cursor(files["file"], tip)
            out = {"cursor.png": game, "hd.png": hd}
            item = {"file": "hd.png", "tip": "topleft" if tip == "topleft" else "center"}
        elif kind == "fonts":
            out = {"font.ttf": validate.clean_font(files["file"])}
            item = {"file": "font.ttf"}
        elif kind == "sounds":
            data, ext = validate.clean_sound(files["file"])
            out = {f"sound.{ext}": data}
            item = {"file": f"sound.{ext}", "uses": uses or ["death", "jump"]}
        else:
            raise ValueError("Unknown mod type")
        dest.mkdir(parents=True, exist_ok=True)
        for fname, data in out.items():
            (dest / fname).write_bytes(data)
        item.update(id=f"custom:{iid}", name=self._clean_name(name), vibe="custom")
        self.custom_items(kind).append(item)
        self.store.save()
        return item

    def custom_files(self, kind, iid):
        """The stored (already clean) files of a custom item, for sharing."""
        it = next((c for c in self.custom_items(kind) if c["id"] == iid), None)
        if not it:
            return None, {}
        base = self.custom / kind / iid.split(":", 1)[1]
        if kind == "skies":
            return it, {f: (base / f"{f}.png").read_bytes() for f in FACES}
        if kind in ("cursors", "shiftlock"):
            return it, {"file": (base / "hd.png").read_bytes()}
        return it, {"file": (base / it["file"]).read_bytes()}

    def remove_custom(self, kind, iid):
        if kind not in ("skies", "cursors", "shiftlock", "fonts", "sounds") or not re.fullmatch(r"custom:[0-9a-f]{8}", str(iid)):
            raise ValueError("Unknown item")
        items = self.custom_items(kind)
        if not any(c["id"] == iid for c in items):
            raise ValueError("Unknown item")
        self.store.d["customMods"][kind] = [c for c in items if c["id"] != iid]
        shutil.rmtree(self.custom / kind / iid.split(":", 1)[-1], ignore_errors=True)
        slot_keys = {"skies": ["sky"], "cursors": ["cursor"], "shiftlock": ["shiftlock"], "fonts": ["font"],
                     "sounds": ["death", "jump"]}[kind]
        for l in self.looks():
            for k in slot_keys:
                if l.get(k) == iid:
                    l[k] = ""
        self.store.save()

    def custom_preview(self, kind, item):
        """data: URL for an imported item's preview image (or font/sound file)."""
        base = self.custom / kind / item["id"].split(":", 1)[1]
        p = base / item["file"]
        if not p.exists():
            return None
        mime = {"png": "image/png", "ttf": "font/ttf", "otf": "font/otf", "ogg": "audio/ogg",
                "mp3": "audio/mpeg", "wav": "audio/wav"}.get(p.suffix[1:].lower(), "application/octet-stream")
        return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"
