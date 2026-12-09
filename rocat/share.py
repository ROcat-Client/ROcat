"""Share & backup files.

  .rocatlook    one look + any custom cursor/sky/font/sound it uses
  .rocatpreset  one preset (without your accounts) + its profile and look
  .rocatbackup  presets, profiles, looks, settings, account list. Never logins or the password.

They're zip files with fixed, known file names. Reading one never writes its
contents to disk directly: every record is cleaned (sanitize.py) and every
asset is decoded and re-encoded (validate.py) before ROcat stores it.
"""
import io
import json
import uuid
import zipfile

from . import sanitize, optimize
from .validate import BadFile

FORMAT = 1
MAX_FILE = 60 * 1024 * 1024
MAX_MEMBER = 16 * 1024 * 1024
MAX_MEMBERS = 400
MAX_RATIO = 200
SLOTS = {"sky": "skies", "cursor": "cursors", "shiftlock": "shiftlock", "font": "fonts", "death": "sounds", "jump": "sounds"}
FACES = ("bk", "dn", "ft", "lf", "rt", "up")


# ------------------------------------------------------------------ writing
def _asset_entries(mods, look, prefix):
    """Custom assets a look uses -> {zip name: bytes} and slot -> asset meta."""
    files, meta = {}, {}
    for slot, kind in SLOTS.items():
        iid = look.get(slot) or ""
        if not iid.startswith("custom:"):
            continue
        it, data = mods.custom_files(kind, iid)
        if not it:
            look[slot] = ""
            continue
        key = f"{prefix}{slot}"
        meta[slot] = {"kind": kind, "name": it.get("name", ""), "tip": it.get("tip", "center"),
                      "uses": it.get("uses", ["death", "jump"])}
        for k, b in data.items():
            files[f"assets/{key}-{k}"] = b
    return files, meta


def _zip(manifest, files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=1))
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def export_look(mods, look_id):
    l = mods.look(look_id)
    if not l:
        raise BadFile("Look not found")
    look = sanitize.look(l)
    files, meta = _asset_entries(mods, look, "look-")
    return _zip({"type": "rocat-look", "format": FORMAT, "look": look, "assets": meta}, files)


def export_preset(store, mods, preset_id):
    p = store.preset(preset_id)
    if not p:
        raise BadFile("Preset not found")
    pre = sanitize.preset(p, keep_accounts=False)
    pre["schedule"] = sanitize.schedule({})
    man = {"type": "rocat-preset", "format": FORMAT, "preset": pre, "assets": {}}
    files = {}
    prof = store.profile(p.get("profile"))
    if prof and not prof.get("builtin"):
        man["profile"] = sanitize.profile(prof)
    look = mods.look(p.get("look"))
    if look and not look.get("builtin"):
        man["look"] = sanitize.look(look)
        files, man["assets"] = _asset_entries(mods, man["look"], "look-")
    return _zip(man, files)


def export_backup(store, mods):
    d = store.d
    accounts = [{"id": a["id"], "username": a.get("username", ""), "displayName": a.get("displayName", ""),
                 "alias": a.get("alias", ""), "note": a.get("note", ""), "profile": a.get("profile", ""),
                 "look": a.get("look", "")} for a in d["accounts"]]
    man = {"type": "rocat-backup", "format": FORMAT,
           "settings": sanitize.settings(d["settings"], sanitize.PORTABLE_SETTINGS),
           "presets": [sanitize.preset(p) for p in d["presets"]],
           "profiles": [sanitize.profile(p) for p in d["profiles"] if not p.get("builtin")],
           "looks": [], "accounts": accounts, "custom": []}
    files = {}
    for kind in ("skies", "cursors", "shiftlock", "fonts", "sounds"):
        for it in mods.custom_items(kind):
            _, data = mods.custom_files(kind, it["id"])
            key = it["id"].split(":", 1)[1]
            man["custom"].append({"kind": kind, "id": it["id"], "name": it.get("name", ""), "tip": it.get("tip", "center"),
                                  "uses": it.get("uses", ["death", "jump"])})
            for k, b in data.items():
                files[f"custom/{kind}-{key}-{k}"] = b
    for l in mods.looks():
        man["looks"].append(dict(sanitize.look(l), builtin=bool(l.get("builtin"))))
    return _zip(man, files)


# ------------------------------------------------------------------ reading
def _open(data):
    if not data or len(data) > MAX_FILE:
        raise BadFile("File is empty or too large")
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        raise BadFile("That isn't a ROcat file")
    infos = z.infolist()
    if len(infos) > MAX_MEMBERS:
        raise BadFile("That file has too many parts")
    total = 0
    for i in infos:
        if i.file_size > MAX_MEMBER or (i.compress_size and i.file_size / i.compress_size > MAX_RATIO):
            raise BadFile("That file looks unsafe (oversized part)")
        total += i.file_size
    if total > MAX_FILE * 2:
        raise BadFile("That file is too large when unpacked")
    try:
        man = json.loads(z.read("manifest.json")[:2_000_000])
    except Exception:
        raise BadFile("That isn't a ROcat file")
    if not isinstance(man, dict) or man.get("format") != FORMAT:
        raise BadFile("This file was made by a different ROcat version")
    return z, man


def _read(z, name):
    try:
        return z.read(name)
    except KeyError:
        return None


def _import_look_assets(mods, z, look, meta, prefix):
    """Re-validate each embedded asset and point the look at the new copy."""
    for slot, kind in SLOTS.items():
        if not str(look.get(slot, "")).startswith("custom:"):
            if look.get(slot) and look[slot] not in {x["id"] for x in mods.catalog.get(kind, [])}:
                look[slot] = ""
            continue
        m = (meta or {}).get(slot)
        look[slot] = ""
        if not isinstance(m, dict) or m.get("kind") != kind:
            continue
        key = f"assets/{prefix}{slot}-"
        if kind == "skies":
            parts = {f: _read(z, key + f) for f in FACES}
            if not all(parts.values()):
                continue
        else:
            b = _read(z, key + "file")
            if not b:
                continue
            parts = {"file": b}
        it = mods.import_bytes(kind, parts, sanitize.s(m.get("name"), 24) or "Shared",
                               tip="topleft" if m.get("tip") == "topleft" else "center",
                               uses=[u for u in (m.get("uses") or []) if u in ("death", "jump")] or None)
        look[slot] = it["id"]


def import_look(mods, data):
    z, man = _open(data)
    if man.get("type") != "rocat-look":
        raise BadFile("That isn't a look file")
    look = sanitize.look(man.get("look"))
    _import_look_assets(mods, z, look, man.get("assets"), "look-")
    look.update(id=uuid.uuid4().hex[:8], builtin=False, vibe="custom")
    mods.looks().append(look)
    mods.store.save()
    return look


def import_preset(store, mods, data):
    z, man = _open(data)
    if man.get("type") != "rocat-preset":
        raise BadFile("That isn't a preset file")
    pre = sanitize.preset(man.get("preset"), keep_accounts=False)
    pre["schedule"] = sanitize.schedule({})
    if isinstance(man.get("profile"), dict):
        prof = optimize.normalize(sanitize.profile(man["profile"]))
        prof.update(id=uuid.uuid4().hex[:8], builtin=False)
        store.d["profiles"].append(prof)
        pre["profile"] = prof["id"]
    elif pre["profile"] and not store.profile(pre["profile"]):
        pre["profile"] = "__account__"
    if isinstance(man.get("look"), dict):
        look = sanitize.look(man["look"])
        _import_look_assets(mods, z, look, man.get("assets"), "look-")
        look.update(id=uuid.uuid4().hex[:8], builtin=False, vibe="custom")
        mods.looks().append(look)
        pre["look"] = look["id"]
    elif pre["look"] not in ("__account__", "__vanilla__") and not mods.look(pre["look"]):
        pre["look"] = "__account__"
    pre["id"] = uuid.uuid4().hex[:8]
    store.d["presets"].append(pre)
    store.save()
    return pre


def restore_backup(store, mods, data):
    """Brings back presets, profiles, looks, settings and the account list.
    Logins are never in a backup, so restored accounts need logging in again."""
    z, man = _open(data)
    if man.get("type") != "rocat-backup":
        raise BadFile("That isn't a backup file")
    # custom assets first, remembering old id -> new id
    remap = {}
    for c in (man.get("custom") or [])[:300]:
        if not isinstance(c, dict) or c.get("kind") not in ("skies", "cursors", "shiftlock", "fonts", "sounds"):
            continue
        kind, key = c["kind"], sanitize.s(c.get("id"), 20).split(":", 1)[-1]
        if not key.isalnum():
            continue
        base = f"custom/{kind}-{key}-"
        if kind == "skies":
            parts = {f: _read(z, base + f) for f in FACES}
        else:
            parts = {"file": _read(z, base + "file")}
        if not all(parts.values()):
            continue
        try:
            it = mods.import_bytes(kind, parts, sanitize.s(c.get("name"), 24),
                                   tip="topleft" if c.get("tip") == "topleft" else "center",
                                   uses=[u for u in (c.get("uses") or []) if u in ("death", "jump")] or None)
            remap[sanitize.s(c.get("id"), 20)] = it["id"]
        except BadFile:
            continue
    with store.lock:
        store.d["settings"].update(sanitize.settings(man.get("settings"), sanitize.PORTABLE_SETTINGS))
        for p in (man.get("profiles") or [])[:100]:
            prof = optimize.normalize(sanitize.profile(p))
            if prof["id"] and not store.profile(prof["id"]):
                prof["builtin"] = False
                store.d["profiles"].append(prof)
        for l in (man.get("looks") or [])[:200]:
            look = sanitize.look(l)
            for slot, kind in SLOTS.items():
                v = look.get(slot, "")
                if v.startswith("custom:"):
                    look[slot] = remap.get(v, "")
                elif v and v not in {x["id"] for x in mods.catalog.get(kind, [])}:
                    look[slot] = ""
            cur = mods.look(look["id"])
            if cur:
                cur.update(look)
            elif look["id"]:
                look.update(builtin=False, vibe="custom")
                mods.looks().append(look)
        presets = [sanitize.preset(p) for p in (man.get("presets") or [])[:100]]
        if presets:
            store.d["presets"] = [p for p in presets if p["id"]]
        added = 0
        for a in (man.get("accounts") or [])[:500]:
            try:
                aid = int(a.get("id"))
            except Exception:
                continue
            if store.account(aid):
                continue
            store.d["accounts"].append({"id": aid, "username": sanitize.s(a.get("username"), 20),
                                        "displayName": sanitize.s(a.get("displayName"), 40),
                                        "alias": sanitize.s(a.get("alias"), 40), "avatar": "",
                                        "profile": sanitize.ident(a.get("profile")), "look": sanitize.ident(a.get("look")),
                                        "note": sanitize.s(a.get("note"), 2000), "cookie": "", "lastLaunched": 0,
                                        "status": "Login expired", "statusAt": 0})
            added += 1
        store.save()
    return {"accounts": added, "presets": len(presets), "custom": len(remap)}
