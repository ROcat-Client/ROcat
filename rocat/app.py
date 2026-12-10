"""pywebview front door: JS API + window + Roblox login helper process."""
import base64
import copy
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

from . import optimize, roblox, winsys
from .lock import AppLock
from .cloud import KOFI_URL, Cloud, CloudError
from .engine import DATA_DIR, Engine, new_preset
from .roblox import RobloxError

VERSION = "1.0.0"
UPDATE_REPO = "ROcat-Client/ROcat"   # official releases only, not changeable in the app
DISCORD_APP_ID = "1580618454438907926"   # the official ROcat app, used when no custom ID is set
DISCORD_CODE = "k4GQG5kcjP"
DISCORD_INVITE = f"https://discord.gg/{DISCORD_CODE}"


def resource(*parts):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


import random
import re

from . import sanitize, share, social, skygen, updater
from .discord_rpc import DiscordRPC
from .validate import BadFile

_s, _id, _int = sanitize.s, sanitize.ident, sanitize.num
MOD_KINDS = ("skies", "cursors", "shiftlock", "fonts", "sounds")
SETTING_RULES = sanitize.SETTING_RULES


def _ok(**kw):
    return {"ok": True, **kw}


def _err(e):
    return {"ok": False, "error": str(e)}


class Api:
    def __init__(self, engine: Engine):
        self._engine = engine
        self._store = engine.store
        self._window = None
        self._push_lock = threading.Lock()
        self._lock = AppLock(self._store)
        self._last_running = 0
        self._tray = None
        self._mini_prev = None
        self._gallery = []
        self._update = None
        self._discord = DiscordRPC()
        self._dc_mx, self._dc_last, self._dc_names, self._dc_aid = threading.Lock(), None, {}, None
        st = self._store.settings
        self._discord.configure(st.get("discord"), (st.get("discordAppId") or DISCORD_APP_ID))
        engine.session_listeners.append(self._on_session)
        self._cloud = Cloud(self._store, on_change=lambda: self._push("cloud"))
        threading.Thread(target=self._cloud_loop, daemon=True).start()
        threading.Thread(target=self._discord_loop, daemon=True).start()

    def _cloud_loop(self):
        time.sleep(20)
        while True:
            try:
                if self._lock.unlocked:
                    self._cloud.tick()
                    self._engine.check_badges()
            except Exception:
                pass
            time.sleep(60)

    # ---------------------------------------------------------- state
    def _snapshot(self):
        d = self._store.public()
        d["running"] = self._last_running
        d["multiActive"] = self._engine.multi.enabled
        d["version"] = VERSION
        d["cpuCount"] = winsys.cpu_count()
        d["builtinIds"] = sorted(optimize.BUILTIN_IDS)
        return d

    def get_state(self):
        self._last_running = self._engine.running_count()
        return self._snapshot()

    def _push(self, kind, toast=None):
        if not self._window or not self._lock.unlocked:
            return
        with self._push_lock:
            self._last_running = self._engine.running_count()
            payload = json.dumps({"kind": kind, "toast": toast, "state": self._snapshot()})
            try:
                self._window.evaluate_js(f"window.rocat && window.rocat.push({payload})")
            except Exception:
                pass

    def roblox_info(self):
        return self._engine.roblox_info()

    def flags_preview(self, profile):
        return optimize.build_flags(profile)

    def game_name(self, text):
        pid = roblox.parse_place_id(text)
        if not pid:
            return None
        try:
            return roblox.place_name(pid)
        except Exception:
            return None

    # ---------------------------------------------------------- saved games
    def save_game(self, text):
        try:
            pid = roblox.parse_place_id(_s(text, 400))
            if not pid:
                return _err("Paste a game link or place ID")
            saved = self._store.settings.setdefault("savedGames", [])
            if any(g["place"] == pid for g in saved):
                return _err("That game is already saved")
            if len(saved) >= 60:
                return _err("You can save up to 60 games")
            info = roblox.game_info(pid)
            saved.insert(0, sanitize.saved_games([info])[0])
            self._store.save()
            self._push("data")
            return _ok(game=saved[0])
        except Exception as e:
            return _err(e)

    def unsave_game(self, place):
        place = _s(place, 20)
        self._store.settings["savedGames"] = [g for g in self._store.settings.get("savedGames", []) if g["place"] != place]
        self._store.save()
        self._push("data")
        return _ok()

    def move_game(self, place, to):
        saved = self._store.settings.get("savedGames", [])
        i = next((k for k, g in enumerate(saved) if g["place"] == _s(place, 20)), None)
        if i is None:
            return _err("Not saved")
        g = saved.pop(i)
        saved.insert(_int(to, 0, len(saved), 0), g)
        self._store.save()
        self._push("data")
        return _ok()

    def _refresh_saved_games(self):
        """Fresh icons and player counts (icon links expire now and then)."""
        saved = self._store.settings.get("savedGames", [])
        changed = False
        for g in list(saved):
            try:
                info = roblox.game_info(g["place"])
                g.update(sanitize.saved_games([info])[0])
                changed = True
            except Exception:
                pass
        if changed:
            self._store.save()
            self._push("data")

    def refresh_saved_games(self):
        threading.Thread(target=self._refresh_saved_games, daemon=True).start()
        return _ok()

    # ---------------------------------------------------------- accounts
    def login_account(self):
        try:
            cookie = run_login_window()
            if not cookie:
                return _err("Login cancelled")
            acc = self._engine.add_cookie(cookie)
            return _ok(username=acc["username"])
        except Exception as e:
            return _err(e)

    def add_cookie(self, cookie):
        try:
            acc = self._engine.add_cookie(cookie)
            return _ok(username=acc["username"])
        except Exception as e:
            return _err(e)

    def update_account(self, aid, patch):
        acc = self._store.account(aid)
        if not acc:
            return _err("Account not found")
        for k, fn in (("alias", lambda v: _s(v, 40)), ("note", lambda v: _s(v, 2000)), ("profile", _id), ("look", _id)):
            if k in (patch or {}):
                acc[k] = fn(patch[k])
        self._store.save()
        return _ok()

    def remove_account(self, aid):
        with self._store.lock:
            self._store.d["accounts"] = [a for a in self._store.d["accounts"] if a["id"] != aid]
            for p in self._store.d["presets"]:
                p["accounts"] = [x for x in p["accounts"] if x != aid]
            self._store.save()
        return _ok()

    def check_account(self, aid):
        return _ok(valid=self._engine.check_account(aid))

    def launch_accounts(self, ids, spec):
        try:
            st = self._store.settings
            spec = {"game": _s(spec.get("game"), 400), "profile": _id(spec.get("profile") or "__account__"),
                    "delay": _int(spec.get("delay", st["delay"]), 0, 120, 8), "server": "public"}
            st["quickGame"] = spec["game"]
            st["quickProfile"] = spec["profile"]
            self._store.save()
            if not roblox.parse_place_id(spec.get("game", "")):
                return _err("Pick a game first")
            spec.setdefault("delay", st["delay"])
            spec.setdefault("server", "public")
            self._engine.launch(ids, spec)
            return _ok()
        except Exception as e:
            return _err(e)

    def launch_preset(self, pid):
        try:
            self._engine.launch_preset(pid)
            return _ok()
        except Exception as e:
            return _err(e)

    def close_accounts(self, ids):
        self._engine.close(ids)
        return _ok()

    def close_all(self):
        self._engine.close_all()
        return _ok()

    def foreign_instances(self):
        return {"count": len(self._engine.foreign_pids())}

    def close_foreign(self):
        return _ok(closed=self._engine.close_foreign())

    def tile_windows(self):
        return _ok(count=self._engine.tile())

    # ---------------------------------------------------------- presets
    def save_preset(self, preset):
        clean = sanitize.preset(preset)
        if not clean["id"]:
            return _err("Bad preset")
        with self._store.lock:
            cur = self._store.preset(clean["id"])
            if cur:
                cur.update(clean)
            else:
                self._store.d["presets"].append(clean)
            self._store.save()
        return _ok()

    def new_preset(self):
        p = new_preset(f"Slot {len(self._store.d['presets']) + 1}")
        self._store.d["presets"].append(p)
        self._store.save()
        return _ok(id=p["id"])

    def duplicate_preset(self, pid):
        src = self._store.preset(pid)
        if not src:
            return _err("Preset not found")
        p = copy.deepcopy(src)
        p.update(id=uuid.uuid4().hex[:8], name=src["name"] + " copy")
        self._store.d["presets"].insert(self._store.d["presets"].index(src) + 1, p)
        self._store.save()
        return _ok(id=p["id"])

    def delete_preset(self, pid):
        self._store.d["presets"] = [p for p in self._store.d["presets"] if p["id"] != pid]
        if not self._store.d["presets"]:
            self._store.d["presets"].append(new_preset())
        self._store.save()
        return _ok()

    # ---------------------------------------------------------- profiles
    def save_profile(self, profile):
        profile = sanitize.profile(profile)
        if not profile["id"]:
            return _err("Bad profile")
        with self._store.lock:
            p = optimize.normalize(profile)
            cur = self._store.profile(p["id"])
            if cur:
                cur.clear()
                cur.update(p)
            else:
                self._store.d["profiles"].append(p)
            self._store.save()
        return _ok()

    def new_profile(self, base_id=None):
        src = self._store.profile(base_id) if base_id else None
        p = copy.deepcopy(src) if src else optimize.normalize({})
        p.update(id=uuid.uuid4().hex[:8], builtin=False,
                 name=(src["name"] + " copy") if src else "Custom",
                 desc=src.get("desc", "") if src else "Your own mix",
                 level=src.get("level", 2) if src else 2)
        self._store.d["profiles"].append(p)
        self._store.save()
        return _ok(id=p["id"])

    def delete_profile(self, pid):
        if pid in optimize.BUILTIN_IDS:
            return _err("Built-in profiles can be reset, not deleted")
        with self._store.lock:
            self._store.d["profiles"] = [p for p in self._store.d["profiles"] if p["id"] != pid]
            for a in self._store.d["accounts"]:
                if a.get("profile") == pid:
                    a["profile"] = ""
            for pr in self._store.d["presets"]:
                if pr.get("profile") == pid:
                    pr["profile"] = "__account__"
            self._store.save()
        return _ok()

    def reset_profile(self, pid):
        if pid not in optimize.BUILTIN_IDS:
            return _err("Only built-in profiles can be reset")
        cur = self._store.profile(pid)
        cur.clear()
        cur.update(optimize.builtin(pid))
        self._store.save()
        return _ok()

    # ---------------------------------------------------------- mods / looks
    def mods_catalog(self):
        m = self._engine.mods
        cat = dict(m.catalog)
        cat.pop("looks", None)
        custom = {}
        for kind in ("skies", "cursors", "shiftlock", "fonts", "sounds"):
            custom[kind] = [dict(it, data=m.custom_preview(kind, it)) for it in m.custom_items(kind)]
        cat["custom"] = custom
        return cat

    def save_look(self, look):
        clean = sanitize.look(look)
        if not clean["id"]:
            return _err("Bad look")
        with self._store.lock:
            cur = self._engine.mods.look(clean["id"])
            if cur:
                cur.update(clean)
            else:
                clean.update(vibe="custom", builtin=False)
                self._store.d["looks"].append(clean)
            self._store.save()
        self._engine._applied_look = None
        return _ok()

    def new_look(self, base_id=None):
        src = self._engine.mods.look(base_id) if base_id else None
        look = copy.deepcopy(src) if src else {
            "name": "My look", "vibe": "custom", "sky": "", "cursor": "", "shiftlock": "", "font": "",
            "death": "", "jump": "",
            "visuals": {"quality": "default", "graySky": False, "grass": "default", "fullscreen": False, "api": "auto"}}
        look.update(id=uuid.uuid4().hex[:8], builtin=False)
        if src:
            look["name"] = src["name"] + " copy"
        self._store.d["looks"].append(look)
        self._store.save()
        return _ok(id=look["id"])

    def delete_look(self, lid):
        with self._store.lock:
            self._store.d["looks"] = [l for l in self._store.d["looks"] if l["id"] != lid]
            if self._store.settings.get("globalLook") == lid:
                self._store.settings["globalLook"] = ""
            for a in self._store.d["accounts"]:
                if a.get("look") == lid:
                    a["look"] = ""
            for p in self._store.d["presets"]:
                if p.get("look") == lid:
                    p["look"] = "__account__"
            self._store.save()
        return _ok()

    def set_global_look(self, lid):
        self._store.settings["globalLook"] = _id(lid)
        self._store.save()
        return _ok()

    def apply_look_now(self, lid):
        try:
            notes = self._engine.apply_look_now(lid)
            return _ok(notes=notes)
        except Exception as e:
            return _err(e)

    def client_launch(self, aid, game, look_id, server_link=""):
        """Purrfect: launch one account with a look and no alt optimization.
        server_link (optional) is a private server link; game may then be empty."""
        try:
            st = self._store.settings
            if not self._store.account(aid):
                return _err("Pick an account")
            look_id = _id(look_id)
            game = _s(game, 400).strip()
            server_link = _s(server_link, 400).strip()
            place = roblox.parse_place_id(game)
            kind = None
            if server_link:
                kind, pl, _code = roblox.parse_private(server_link)
                if not kind:
                    return _err("That private server link isn't recognised")
                place = place or pl
            elif game:
                kind, pl, _code = roblox.parse_private(game)   # a private link pasted in the game box still works
                if kind:
                    server_link, place = game, place or pl
            if not place and kind != "share":
                return _err("Paste a game link or place ID")
            st.update(clientAccount=aid, clientLook=look_id, clientGame=game, clientServer=server_link)
            spec = {"game": game, "server": "private" if kind else "public", "serverValue": server_link if kind else "",
                    "profile": "__none__", "look": look_id or "__vanilla__", "delay": 0, "source": "Purrfect"}
            self._engine.launch([aid], spec)
            if place and game:
                threading.Thread(target=self._remember_game, args=(place, game), daemon=True).start()
            self._store.save()
            return _ok()
        except Exception as e:
            return _err(e)

    def _remember_game(self, place, text):
        try:
            name = roblox.place_name(place)
        except Exception:
            name = None
        rec = [g for g in self._store.settings.get("recentGames", []) if g.get("place") != place]
        rec.insert(0, {"place": place, "name": name or f"Place {place}", "link": text})
        self._store.settings["recentGames"] = rec[:6]
        self._store.save()
        self._push("data")

    def import_mod(self, kind, tip="center"):
        if kind not in MOD_KINDS:
            return _err("Unknown mod type")
        import webview
        types = {"skies": ("Images (*.png;*.jpg;*.jpeg)",), "cursors": ("Images (*.png)",),
                 "shiftlock": ("Images (*.png)",), "fonts": ("Fonts (*.ttf;*.otf)",),
                 "sounds": ("Sounds (*.ogg;*.mp3;*.wav)",)}[kind]
        dialog = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        paths = self._window.create_file_dialog(dialog, allow_multiple=(kind == "skies"), file_types=types)
        if not paths:
            return _err("cancelled")
        try:
            item = self._engine.mods.import_file(kind, paths, tip="topleft" if tip == "topleft" else "center")
            return _ok(item=dict(item, data=self._engine.mods.custom_preview(kind, item)))
        except Exception as e:
            return _err(e)

    def remove_custom(self, kind, iid):
        try:
            self._engine.mods.remove_custom(kind, iid)
            return _ok()
        except ValueError as e:
            return _err(e)

    # ---------------------------------------------------------- settings
    def save_settings(self, patch):
        st = self._store.settings
        patch = sanitize.settings(patch)          # unknown keys / wrong types are dropped
        st.update(patch)
        if "discord" in patch or "discordAppId" in patch:
            self._discord.configure(st.get("discord"), (st.get("discordAppId") or DISCORD_APP_ID))
            self._dc_last = None
            threading.Thread(target=self._discord_refresh, daemon=True).start()
        if "multiInstance" in patch:
            (self._engine.multi.enable if patch["multiInstance"] else self._engine.multi.disable)()
        self._store.save()
        return _ok(multiActive=self._engine.multi.enabled)

    def open_path(self, which):
        if which not in ("data", "roblox"):
            return _err("Unknown folder")
        target = {"data": DATA_DIR, "roblox": Path(self._engine.roblox_info()["path"] or DATA_DIR)}.get(which)
        if target and winsys.IS_WIN:
            os.startfile(str(target))  # noqa
        return _ok()

    # ---------------------------------------------------------- community
    def open_discord(self):
        """Open the official ROcat Discord invite (fixed URL, never taken from the UI)."""
        try:
            if winsys.IS_WIN:
                os.startfile(DISCORD_INVITE)  # noqa  (Discord app or default browser)
            else:
                import webbrowser
                webbrowser.open(DISCORD_INVITE)
        except Exception as e:
            return _err(e)
        st = self._store.settings
        st["community"] = 2
        self._store.save()
        return _ok(url=DISCORD_INVITE)

    def discord_invite_info(self):
        """Live member / online counts for the invite card. Best effort, never blocks for long."""
        now = time.time()
        cached = getattr(self, "_invite_cache", None)
        if cached and now - cached[0] < 300:
            return _ok(**cached[1])
        import urllib.request
        try:
            req = urllib.request.Request(
                f"https://discord.com/api/v10/invites/{DISCORD_CODE}?with_counts=true",
                headers={"User-Agent": "ROcat (+https://github.com/ROcat-Client/ROcat)"})
            with urllib.request.urlopen(req, timeout=4) as r:
                d = json.loads(r.read(200_000))
            info = {"members": _int(d.get("approximate_member_count"), 0, 10 ** 8, 0),
                    "online": _int(d.get("approximate_presence_count"), 0, 10 ** 8, 0),
                    "name": _s((d.get("guild") or {}).get("name"), 60) or "ROcat Client"}
        except Exception:
            return _ok(members=0, online=0, name="ROcat Client")
        self._invite_cache = (now, info)
        return _ok(**info)

    # ---------------------------------------------------------- helpers
    def _any_cookie(self, prefer=None):
        accs = self._store.d["accounts"]
        order = ([self._store.account(prefer)] if prefer else []) + accs
        for a in order:
            if a and a.get("cookie"):
                try:
                    return a["id"], self._store.cookie(a)
                except Exception:
                    continue
        return None, None

    # ---------------------------------------------------------- health / bulk / history
    def health_check(self):
        threading.Thread(target=self._engine.health_check, daemon=True).start()
        return _ok()

    def add_cookies(self, text):
        added, failed = self._engine.add_cookies(_s(text, 200_000))
        return _ok(added=added, failed=failed)

    def account_history(self, aid):
        return self._engine.history(_int(aid, 0, 2 ** 63, 0), 30)

    def badges(self):
        from . import stats as _stats
        self._engine.check_badges()
        return _ok(**_stats.badges_state(self._store, self._engine._live_rows()))

    def badges_seen(self, ids):
        from . import stats as _stats
        _stats.badges_seen(self._store, [i for i in (ids or [])[:200] if isinstance(i, str) and i in _stats.BADGE_IDS])
        self._store.save()
        return _ok()

    # ---------------------------------------------------------- ROcat Cloud / Discord
    def cloud_status(self):
        return _ok(**self._cloud.status())

    def discord_link(self):
        try:
            me = self._cloud.link()
        except CloudError as e:
            return _err(e)
        self._engine.check_badges()
        return _ok(**me)

    def discord_link_cancel(self):
        self._cloud.cancel_link()
        return _ok()

    def discord_refresh(self):
        try:
            me = self._cloud.refresh()
            self._cloud.push()
        except CloudError as e:
            return _err(e)
        self._engine.check_badges()
        return _ok(**me)

    def discord_unlink(self):
        self._cloud.unlink()
        return _ok()

    def cloud_sync(self):
        try:
            self._cloud.pull()
            self._cloud.push(force=True)
        except CloudError as e:
            return _err(e)
        self._engine.check_badges()
        return _ok(**self._cloud.status())

    def cloud_delete(self):
        try:
            self._cloud.delete_cloud()
        except CloudError as e:
            return _err(e)
        return _ok()

    def open_kofi(self):
        try:
            if winsys.IS_WIN:
                os.startfile(KOFI_URL)  # noqa
            else:
                import webbrowser
                webbrowser.open(KOFI_URL)
        except Exception as e:
            return _err(e)
        return _ok()

    def stats(self, aid=None, rng="7d"):
        try:
            return _ok(**self._engine.stats(_int(aid, 0, 2 ** 63, 0) if aid else None,
                                            rng if rng in ("24h", "7d", "30d", "6m", "1y", "all") else "7d"))
        except Exception as e:
            return _err(e)

    def playtime(self, aid=None, days=7):
        return self._engine.playtime(_int(aid, 0, 2 ** 63, 0) if aid else None, _int(days, 1, 31, 7))

    # ---------------------------------------------------------- servers / follow / friends
    def servers(self, game, sort="Asc"):
        try:
            _aid, cookie = self._any_cookie()
            place = roblox.parse_place_id(_s(game, 400))
            data = social.servers(place, cookie, pages=2, sort="Desc" if sort == "Desc" else "Asc")
            try:
                name = roblox.place_name(place)
            except Exception:
                name = None
            return _ok(servers=data, place=place, name=name)
        except Exception as e:
            return _err(e)

    def follow_lookup(self, username):
        try:
            _aid, cookie = self._any_cookie(self._store.settings.get("clientAccount"))
            if not cookie:
                return _err("Add an account first, Roblox only shows where players are to logged-in users")
            u = social.follow(cookie, _s(username, 20))
            try:
                u["avatar"] = roblox.get_headshots([u["id"]]).get(u["id"], "")
            except Exception:
                u["avatar"] = ""
            return _ok(user=u)
        except Exception as e:
            return _err(e)

    def send_to_server(self, ids, place, job="", source="Alt manager"):
        try:
            place = roblox.parse_place_id(_s(place, 40))
            if not place:
                return _err("Pick a game first")
            ids = [_int(i, 0, 2 ** 63, 0) for i in (ids or [])][:100]
            ids = [i for i in ids if self._store.account(i)]
            if not ids:
                return _err("Pick accounts to send")
            job = _s(job, 64)
            if job and not re.fullmatch(r"[0-9a-fA-F\-]{8,64}", job):
                return _err("That server ID doesn't look right")
            spec = {"game": place, "server": "job" if job else "public", "serverValue": job,
                    "profile": "__account__" if source != "Purrfect" else "__none__",
                    "look": "__account__" if source != "Purrfect" else (self._store.settings.get("clientLook") or "__vanilla__"),
                    "delay": self._store.settings.get("delay", 8), "source": "Purrfect" if source == "Purrfect" else "Alt manager"}
            self._engine.launch(ids, spec)
            return _ok(count=len(ids))
        except Exception as e:
            return _err(e)

    def friends_online(self, aid=None):
        try:
            aid, cookie = self._any_cookie(_int(aid, 0, 2 ** 63, 0) if aid else self._store.settings.get("clientAccount"))
            if not cookie:
                return _err("Add an account first")
            return _ok(friends=social.friends_online(cookie, aid)[:60], aid=aid)
        except Exception as e:
            return _err(e)

    # ---------------------------------------------------------- windows / layouts
    def tile_layout(self, layout="grid"):
        layout = _s(layout, 50)
        if not (layout in ("grid", "focus", "columns", "corner") or layout.startswith("saved:")):
            return _err("Unknown layout")
        return _ok(count=self._engine.tile(layout))

    def save_layout(self, name):
        try:
            return _ok(count=self._engine.save_layout(_s(name, 24).strip() or "My layout"))
        except Exception as e:
            return _err(e)

    def delete_layout(self, name):
        st = self._store.settings
        st["layouts"] = [l for l in st.get("layouts", []) if l.get("name") != name]
        self._store.save()
        return _ok()

    # ---------------------------------------------------------- seasons
    def auto_season(self):
        return _ok(message=self._engine.auto_season())

    # ---------------------------------------------------------- screenshot gallery
    def gallery_list(self):
        files = []
        for d in winsys.screenshots_dirs():
            for f in d.iterdir():
                if f.suffix.lower() in (".png", ".jpg", ".jpeg") and f.is_file():
                    files.append(f)
        files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        self._gallery = files[:150]              # the page only ever gets indexes, never paths
        thumbs = DATA_DIR / "thumbs"
        thumbs.mkdir(parents=True, exist_ok=True)
        out = []
        from PIL import Image
        for i, f in enumerate(self._gallery):
            st = f.stat()
            key = thumbs / (str(abs(hash((str(f), st.st_mtime)))) + ".jpg")
            try:
                if not key.exists():
                    im = Image.open(f).convert("RGB")
                    im.thumbnail((360, 240))
                    im.save(key, "JPEG", quality=82)
                out.append({"i": i, "name": f.name, "t": st.st_mtime,
                            "thumb": "data:image/jpeg;base64," + base64.b64encode(key.read_bytes()).decode()})
            except Exception:
                continue
        return _ok(items=out, folder=str(winsys.screenshots_dirs()[0]) if winsys.screenshots_dirs() else "")

    def gallery_image(self, i):
        i = _int(i, 0, 10_000, -1)
        if not 0 <= i < len(self._gallery):
            return _err("Not found")
        from PIL import Image
        import io as _io
        im = Image.open(self._gallery[i]).convert("RGB")
        im.thumbnail((1800, 1100))
        buf = _io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        return _ok(src="data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(), name=self._gallery[i].name)

    def gallery_reveal(self, i=None):
        if not winsys.IS_WIN:
            return _ok()
        i = _int(i, 0, 10_000, -1) if i is not None else -1
        if 0 <= i < len(self._gallery):
            subprocess.Popen(["explorer", "/select,", str(self._gallery[i])])
        elif winsys.screenshots_dirs():
            os.startfile(str(winsys.screenshots_dirs()[0]))  # noqa
        return _ok()

    # ---------------------------------------------------------- look builder
    def random_look(self):
        m = self._engine.mods
        cat = m.catalog
        pick = lambda kind, **f: random.choice([x["id"] for x in cat[kind] if all(x.get(k) == v for k, v in f.items())] or [""])
        look = {"id": uuid.uuid4().hex[:8], "name": random.choice(["Lucky", "Mystery", "Surprise", "Shuffle", "Dice"]) + " " + random.choice(["Paws", "Whiskers", "Meow", "Kitty", "Purr"]),
                "sky": pick("skies"), "cursor": pick("cursors"), "shiftlock": pick("shiftlock"), "font": pick("fonts"),
                "death": random.choice([x["id"] for x in cat["sounds"] if "death" in x.get("uses", [])]),
                "jump": random.choice([x["id"] for x in cat["sounds"] if "jump" in x.get("uses", [])] + [""]),
                "visuals": {"quality": "pretty", "graySky": False, "grass": "default", "fullscreen": False, "api": "auto"}}
        look = sanitize.look(look)
        look.update(builtin=False, vibe="custom")
        m.looks().append(look)
        self._store.save()
        return _ok(id=look["id"])

    def make_sky(self, top, mid, horizon, stars=0, clouds=0, glow=0, preview_only=True, name="My sky"):
        try:
            faces, preview = skygen.make(top, mid, horizon, stars, clouds, glow, preview_only=bool(preview_only))
            url = "data:image/jpeg;base64," + base64.b64encode(preview).decode()
            if preview_only:
                return _ok(preview=url)
            item = self._engine.mods.import_bytes("skies", faces, _s(name, 24) or "My sky")
            return _ok(item=dict(item, data=self._engine.mods.custom_preview("skies", item)))
        except Exception as e:
            return _err(e)

    # ---------------------------------------------------------- sharing / backup
    def _save_dialog(self, filename, label, ext):
        import webview
        dialog = getattr(getattr(webview, "FileDialog", None), "SAVE", None) or webview.SAVE_DIALOG
        path = self._window.create_file_dialog(dialog, save_filename=filename, file_types=(f"{label} (*{ext})",))
        if isinstance(path, (list, tuple)):
            path = path[0] if path else None
        return path

    def _open_dialog(self, label, ext):
        import webview
        dialog = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        paths = self._window.create_file_dialog(dialog, allow_multiple=False, file_types=(f"{label} (*{ext})",))
        return paths[0] if paths else None

    def export_item(self, what, item_id=""):
        try:
            m = self._engine.mods
            if what == "look":
                l = m.look(_id(item_id))
                data, fname, label, ext = share.export_look(m, _id(item_id)), f"{(l or {}).get('name', 'look')}.rocatlook", "ROcat look", ".rocatlook"
            elif what == "preset":
                p = self._store.preset(_id(item_id))
                data, fname, label, ext = share.export_preset(self._store, m, _id(item_id)), f"{(p or {}).get('name', 'preset')}.rocatpreset", "ROcat preset", ".rocatpreset"
            elif what == "backup":
                data, fname, label, ext = share.export_backup(self._store, m), f"ROcat backup {time.strftime('%Y-%m-%d')}.rocatbackup", "ROcat backup", ".rocatbackup"
            else:
                return _err("Unknown export")
            fname = re.sub(r'[\\/:*?"<>|]', "", fname)
            path = self._save_dialog(fname, label, ext)
            if not path:
                return _err("cancelled")
            Path(path).write_bytes(data)
            return _ok(path=str(path))
        except Exception as e:
            return _err(e)

    def import_item(self, what):
        try:
            exts = {"look": ("ROcat look", ".rocatlook"), "preset": ("ROcat preset", ".rocatpreset"),
                    "backup": ("ROcat backup", ".rocatbackup")}
            if what not in exts:
                return _err("Unknown import")
            path = self._open_dialog(*exts[what])
            if not path:
                return _err("cancelled")
            p = Path(path)
            if p.stat().st_size > share.MAX_FILE:
                return _err("File is too large")
            data = p.read_bytes()
            m = self._engine.mods
            if what == "look":
                look = share.import_look(m, data)
                return _ok(id=look["id"], name=look["name"])
            if what == "preset":
                pre = share.import_preset(self._store, m, data)
                return _ok(id=pre["id"], name=pre["name"])
            res = share.restore_backup(self._store, m, data)
            return _ok(**res)
        except BadFile as e:
            return _err(e)
        except Exception as e:
            return _err(f"Couldn't import: {e}")

    # ---------------------------------------------------------- updates
    def check_update(self):
        try:
            self._update = updater.check(UPDATE_REPO, VERSION)
            return _ok(update=self._update, current=VERSION)
        except Exception as e:
            return _err(e)

    def install_update(self):
        if not self._update:
            return _err("No update to install")
        try:
            updater.download_and_install(self._update)
            threading.Timer(1.0, self.quit_app).start()
            return _ok()
        except Exception as e:
            return _err(e)

    # ---------------------------------------------------------- discord status
    def _on_session(self, acc, sess, status):
        """Discord status follows whichever account is in a game, from either side."""
        if status == "In game" and sess:
            self._dc_aid = acc["id"]          # the account that joined most recently wins
        self._discord_refresh()

    def _discord_refresh(self):
        """Point Discord at an account that is in game right now, or clear it."""
        with self._dc_mx:
            if not self._discord.enabled:
                self._dc_last = None
                return
            live = {a: s for a, s in list(self._engine.sessions.items()) if s.in_game}
            aid = getattr(self, "_dc_aid", None)
            if aid not in live:
                aid = max(live, key=lambda a: live[a].started) if live else None
                self._dc_aid = aid
            if not aid:
                if self._dc_last is not None:
                    self._dc_last = None
                    self._discord.clear()
                return
            sess = live[aid]
            game = sess.game_name
            if not game and sess.place:
                game = self._dc_names.get(sess.place)
                if game is None:
                    try:
                        game = roblox.place_name(sess.place) or ""
                    except Exception:
                        game = ""
                    self._dc_names[sess.place] = game
            look = self._engine.mods.look(sess.spec.get("look"))
            key = (aid, game or "Roblox", look["name"] if look else None, int(sess.started))
            if key != self._dc_last:
                self._dc_last = key
                self._discord.set(key[1], key[2], sess.started)

    def _discord_loop(self):
        while True:
            time.sleep(15)
            try:
                self._discord_refresh()
            except Exception:
                pass

    def discord_test(self):
        self._discord.configure(True, (self._store.settings.get("discordAppId") or DISCORD_APP_ID))
        if not self._discord.enabled:
            return _err("Turn on Discord status first")
        self._discord.set("ROcat", "Testing", time.time())
        threading.Timer(15, self._discord_test_done).start()
        return _ok()

    def _discord_test_done(self):
        self._discord.clear()
        self._discord.configure(self._store.settings.get("discord"), (self._store.settings.get("discordAppId") or DISCORD_APP_ID))
        self._dc_last = None
        self._discord_refresh()

    # ---------------------------------------------------------- app lock
    def lock_status(self):
        st = self._store.settings
        side = st.get("side", "alts")
        return {"setup": self._lock.has_password(), "locked": not self._lock.unlocked,
                "theme": st.get("themeClient", "midnight") if side == "purrfect" else st.get("theme", "midnight"),
                "side": side, "logo": st.get("logo", "auto"), "wait": self._lock.wait_left()}

    def create_password(self, pw):
        try:
            self._lock.create(pw)
            return _ok()
        except Exception as e:
            return _err(e)

    def unlock(self, pw, remember=False):
        ok, msg = self._lock.unlock(_s(pw, 1024), bool(remember))
        return _ok() if ok else _err(msg)

    def lock_now(self):
        self._lock.lock()
        return _ok()

    def change_password(self, old, new):
        try:
            self._lock.change(old, new)
            return _ok()
        except Exception as e:
            return _err(e)

    def reset_lock(self):
        self._lock.reset()
        self._engine.log("Password reset, saved logins were removed", "warn", toast=False)
        return _ok()

    def remember_left(self):
        return self._lock.remember_left()

    # ---------------------------------------------------------- window chrome
    def win_minimize(self):
        self._window.minimize()

    def win_toggle_max(self):
        w = self._window
        if getattr(self, "_maxed", False):
            w.restore()
            self._maxed = False
        else:
            w.maximize()
            self._maxed = True

    def win_close(self):
        """X button: hide to the tray (keeps schedules, rejoin and notifications running)."""
        if self._store.settings.get("closeToTray", True) and self._tray and self._tray.ok:
            self._window.hide()
            if not getattr(self, "_tray_hint", False):
                self._tray_hint = True
                self._tray.notify("ROcat is still running here. Right-click the icon to quit.")
            return
        self.quit_app()

    def quit_app(self):
        """Quit for real: nothing may stay behind in the tray (an update needs ROcat fully closed)."""
        threading.Timer(3, lambda: os._exit(0)).start()   # last resort if the window won't close
        for step in (self._engine.shutdown, self._discord.clear,
                     lambda: self._tray and self._tray.stop(), self._window.destroy):
            try:
                step()
            except Exception:
                pass

    def win_show(self):
        self._window.show()
        try:
            self._window.restore()
        except Exception:
            pass

    def _hwnd(self):
        try:
            h = int(self._window.native.Handle.ToInt64())
            if h:
                return h
        except Exception:
            pass
        return winsys.own_window("ROcat")

    def win_on_top(self, on):
        on = bool(on)
        try:
            if winsys.place_window(self._hwnd(), topmost=on):
                return _ok(on=on)
        except Exception:
            pass
        try:
            self._window.on_top = on
        except Exception:
            pass
        return _ok(on=on)

    def win_mini(self, on, on_top=True):
        """Mini mode: a small window that can stay on top. Uses plain Win32 calls,
        because resizing through the webview from this thread could crash ROcat,
        most often when the window was maximized or fullscreen."""
        hwnd = self._hwnd()
        try:
            if on:
                if not self._mini_prev:
                    self._mini_prev = winsys.window_rect(hwnd) or (None, None, 1200, 760)
                self._maxed = False
                if not winsys.place_window(hwnd, 360, 560, topmost=bool(on_top), restore=True):
                    self._window.resize(360, 560)
                    self.win_on_top(bool(on_top))
            else:
                x, y, pw, ph = self._mini_prev or (None, None, 1200, 760)
                self._mini_prev = None
                if not winsys.place_window(hwnd, max(1000, pw), max(640, ph), x=x, y=y, topmost=False, scale=False):
                    self.win_on_top(False)
                    self._window.resize(max(1000, pw), max(640, ph))
            return _ok()
        except Exception as e:
            return _err(e)


# Every API call except these is refused while ROcat is locked.
_OPEN_WHEN_LOCKED = {"lock_status", "create_password", "unlock", "reset_lock",
                     "win_minimize", "win_toggle_max", "win_close", "quit_app", "win_show"}


def _guard(fn):
    def wrapper(self, *a, **kw):
        if not self._lock.unlocked:
            return {"ok": False, "error": "locked", "locked": True}
        return fn(self, *a, **kw)
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


for _name, _fn in list(vars(Api).items()):
    if callable(_fn) and not _name.startswith("_") and _name not in _OPEN_WHEN_LOCKED :
        setattr(Api, _name, _guard(_fn))


# ------------------------------------------------------------------ login
def _child_cmd(*args):
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    return [sys.executable, "-m", "rocat", *args]


def run_login_window(timeout=900):
    """Opens Roblox's own login page in a separate, throwaway browser session and
    returns the session cookie once the user has logged in (None if closed)."""
    out = Path(tempfile.gettempdir()) / f"rocat-login-{uuid.uuid4().hex}.bin"
    cwd = str(resource())
    try:
        subprocess.run(_child_cmd("--login", str(out)), cwd=cwd, timeout=timeout)
        if out.exists():
            return winsys.unprotect(out.read_bytes()).decode()
        return None
    finally:
        try:
            out.unlink()
        except OSError:
            pass


def login_main(out_path):
    import webview

    profile_dir = tempfile.mkdtemp(prefix="rocat-login-")
    win = webview.create_window("Log in to Roblox", "https://www.roblox.com/login",
                                width=520, height=760, background_color="#111111")

    def watch():
        while True:
            time.sleep(1)
            try:
                cookies = win.get_cookies()
            except Exception:
                continue
            for c in cookies or []:
                for name, morsel in c.items():
                    domain = (morsel["domain"] or "").lstrip(".").lower()
                    if name == ".ROBLOSECURITY" and morsel.value and (domain == "roblox.com" or domain.endswith(".roblox.com") or not domain):
                        Path(out_path).write_bytes(winsys.protect(morsel.value.encode()))
                        win.destroy()
                        return

    try:
        webview.start(watch, private_mode=True, storage_path=profile_dir)
    finally:
        import shutil
        shutil.rmtree(profile_dir, ignore_errors=True)


# ------------------------------------------------------------------ main
def main():
    if "--login" in sys.argv:
        login_main(sys.argv[sys.argv.index("--login") + 1])
        return
    import webview

    winsys.set_dpi_aware()
    engine = Engine()
    api = Api(engine)
    bg = {"blossom": "#fff4f8", "void": "#08060d", "sakura": "#0e070f"}.get(engine.store.settings["themeClient"] if engine.store.settings.get("side") == "purrfect" else engine.store.settings["theme"], "#070b16")
    win = webview.create_window("ROcat", url=str(resource("ui", "index.html")), js_api=api,
                                width=1200, height=760, min_size=(340, 480), frameless=True,
                                easy_drag=False, background_color=bg)
    api._window = win
    engine.on_change = api._push
    win.events.closed += engine.shutdown
    try:
        from .tray import Tray
        api._tray = Tray(str(resource("ui", "img", "app-icon.png")), on_open=api.win_show, on_quit=api.quit_app,
                         get_presets=lambda: engine.store.d["presets"],
                         on_preset=lambda pid: engine.launch_preset(pid) if api._lock.unlocked or engine.store.entropy else None,
                         on_tile=engine.tile, on_close_all=engine.close_all)
        engine.on_alert = api._tray.notify
    except Exception:
        api._tray = None
    webview.start(engine.start, private_mode=False, storage_path=str(DATA_DIR / "webview"))
    os._exit(0)          # the window is gone: make sure no tray icon or thread keeps ROcat alive
