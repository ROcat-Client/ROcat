"""Data store, launch queue and live client monitor."""
import base64
import copy
import json
import os
import queue
import subprocess
import threading
import time
import uuid
from pathlib import Path

import sys
import datetime as _dt

from . import mods, optimize, roblox, stats, winsys
from .roblox import RobloxError

DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "ROcat"
ASSETS_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "ui" / "mods"
VANILLA = "__vanilla__"

DEFAULT_SETTINGS = {
    "theme": "midnight",
    "logo": "auto",            # auto | angels | cuddle | kitten
    "animations": True,
    "multiInstance": True,
    "launchMethod": "direct",      # direct = ROcat starts the client itself (flags apply)
    "delay": 8,
    "pollSec": 3,
    "rejoinMax": 5,
    "autoRejoin": False,       # rejoin every account on disconnect/crash, not only presets
    "closeExisting": True,
    "robloxPath": "",
    "quickGame": "",
    "quickProfile": "__account__",
    "globalLook": "",          # look used by alt accounts set to "Global"
    "side": "alts",            # alts | purrfect
    "themeClient": "midnight",  # Purrfect keeps its own theme; blue by default like the alt manager
    "themeV": 2,
    "clientAccount": 0,
    "clientLook": "cutecore",
    "clientGame": "",
    "clientServer": "",
    "recentGames": [],
    "savedGames": [],
    "autoSeasons": False,
    "seasonApplied": "",
    "seasonPrev": "",
    "closeToTray": True,
    "notify": True,
    "discord": True,
    "discordAppId": "",
    "layouts": [],
    "tourDone": False,
    "miniOnTop": True,
    "badgeShowcase": [],       # up to 3 badge ids shown on Home
    "badgeSound": True,
    "community": 0,            # 0 = not yet, 1 = hid the home card, 2 = opened the invite
    "communityAsked": False,   # the one-time friendly invite was shown
    "opens": 0,
}

ALIVE = {"Launching", "Joining", "In game", "In menu", "Disconnected"}


def new_preset(name="Slot 1"):
    return {"id": uuid.uuid4().hex[:8], "name": name, "game": "", "server": "public", "serverValue": "",
            "profile": "medium", "look": "__account__", "accounts": [], "delay": 8, "autoRejoin": False}


class Store:
    def __init__(self, path=None):
        self.lock = threading.RLock()
        self.path = Path(path) if path else DATA_DIR / "data.json"
        self.d = {"accounts": [], "presets": [], "profiles": [], "settings": dict(DEFAULT_SETTINGS),
                  "activity": [], "looks": [], "customMods": {}, "lock": {}, "history": [],
                  "stats": {}, "events": []}
        self.load()

    # ---- persistence
    def load(self):
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                for k in self.d:
                    if k in raw:
                        self.d[k] = raw[k] if k != "settings" else {**DEFAULT_SETTINGS, "themeV": 1, **raw[k]}
            except Exception:
                self.path.rename(self.path.with_suffix(f".broken-{int(time.time())}.json"))
        elif self._import_zod():
            return self.load()
        else:
            self._import_roalt()
        st = self.d["settings"]
        if st.get("themeV", 1) < 2:
            # older versions forced pink on the Purrfect side; start it on the alt manager's colours
            st["themeClient"] = st.get("theme", "midnight")
            st["themeV"] = 2
        have = {p["id"] for p in self.d["profiles"]}
        missing = [optimize.builtin(i) for i in ("slight", "medium", "hard", "max") if i not in have]
        self.d["profiles"] = missing + self.d["profiles"]
        self.d["profiles"] = [optimize.normalize(p) for p in self.d["profiles"]]
        if not self.d["presets"]:
            self.d["presets"].append(new_preset())
        for a in self.d["accounts"]:
            if a.get("status") in ALIVE or a.get("status") == "Queued":
                a["status"] = "Offline"
        self.save()

    def _import_zod(self):
        """First start after the rename: bring over zodManager's data."""
        old = self.path.parent.parent / "ZodManager" / "data.json"
        if old.exists() and not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_bytes(old.read_bytes())
            return True
        return False

    def _import_roalt(self):
        old = self.path.parent.parent / "RoAltManager" / "accounts.json"
        if not old.exists():
            return
        try:
            for a in json.loads(old.read_text(encoding="utf-8")).get("accounts", []):
                self.d["accounts"].append({
                    "id": a["user_id"], "username": a["username"], "displayName": a["display_name"],
                    "alias": a.get("alias", ""), "avatar": "", "profile": "", "note": "",
                    "cookie": a["cookie_enc"], "lastLaunched": 0, "status": "Offline", "statusAt": 0})
        except Exception:
            pass

    def save(self):
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.d, indent=1), encoding="utf-8")
            tmp.replace(self.path)

    # ---- accessors
    @property
    def settings(self):
        return self.d["settings"]

    def account(self, aid):
        return next((a for a in self.d["accounts"] if a["id"] == aid), None)

    def preset(self, pid):
        return next((p for p in self.d["presets"] if p["id"] == pid), None)

    def profile(self, pid):
        return next((p for p in self.d["profiles"] if p["id"] == pid), None)

    # Saved logins: DPAPI (this Windows user) + a key from the app password ("cv": 2).
    entropy = None

    def _enc(self, cookie, key):
        return base64.b64encode(winsys.protect(cookie.encode(), key)).decode()

    def cookie(self, acc):
        if not acc.get("cookie"):
            raise RobloxError("Login expired")
        if acc.get("cv") == 2:
            if not self.entropy:
                raise RobloxError("ROcat is locked")
            return winsys.unprotect(base64.b64decode(acc["cookie"]), self.entropy).decode()
        return winsys.unprotect(base64.b64decode(acc["cookie"])).decode()

    def migrate_cookies(self):
        """Older saves (Windows-only protection) get the password key added."""
        if not self.entropy:
            return
        changed = False
        with self.lock:
            for a in self.d["accounts"]:
                if a.get("cookie") and a.get("cv") != 2:
                    try:
                        plain = winsys.unprotect(base64.b64decode(a["cookie"])).decode()
                        a["cookie"], a["cv"] = self._enc(plain, self.entropy), 2
                    except Exception:
                        a["cookie"], a["status"] = "", "Login expired"
                    changed = True
            if changed:
                self.save()

    def rekey_cookies(self, old_key, new_key):
        with self.lock:
            for a in self.d["accounts"]:
                if a.get("cookie") and a.get("cv") == 2:
                    plain = winsys.unprotect(base64.b64decode(a["cookie"]), old_key).decode()
                    a["cookie"] = self._enc(plain, new_key)

    def upsert_account(self, user, cookie):
        if not self.entropy:
            raise RobloxError("ROcat is locked")
        enc = self._enc(cookie, self.entropy)
        with self.lock:
            acc = self.account(user["id"])
            if acc:
                acc.update(username=user["name"], displayName=user["displayName"], cookie=enc, cv=2)
                if acc["status"] == "Login expired":
                    acc["status"] = "Offline"
            else:
                acc = {"id": user["id"], "username": user["name"], "displayName": user["displayName"],
                       "alias": "", "avatar": "", "profile": "", "look": "", "note": "", "cookie": enc, "cv": 2,
                       "lastLaunched": 0, "status": "Offline", "statusAt": time.time()}
                self.d["accounts"].append(acc)
            self.save()
        return acc

    def public(self):
        """Snapshot for the UI. Cookies never leave Python."""
        with self.lock:
            d = copy.deepcopy(self.d)
        for a in d["accounts"]:
            a.pop("cookie", None)
            a.pop("cv", None)
        d.pop("lock", None)          # password hash, salts and remember token stay in Python
        d.pop("stats", None)         # can be large; the Stats page asks for exactly what it shows
        d.pop("events", None)
        d.pop("cloud", None)         # Discord session token; the UI asks cloud_status()
        return d


class Session:
    def __init__(self, aid, spec, profile):
        self.aid, self.spec, self.profile = aid, spec, profile
        self.pid = None
        self.popen = None
        self.job = None
        self.started = time.time()
        self.in_game = False
        self.miss = 0
        self.muted = False
        self.last_presence = 0
        self.last_trim = time.time()
        self.user_closed = False
        self.retries = spec.get("_retries", 0)
        self.place = ""
        self.source = spec.get("source") or "Alt manager"
        self.game_name = ""


class Engine:
    def __init__(self, store=None):
        self.store = store or Store()
        with self.store.lock:
            stats.ensure(self.store)        # first run on this version: builds stats from past sessions
        st = self.store.settings
        if not st.get("discordOnV1"):       # 1.0.10: Discord status became on-by-default; switch it on once
            st["discord"], st["discordOnV1"] = True, True
            self.store.save()
        self.multi = winsys.MultiInstance()
        self.sessions = {}
        self._badge_check = 0
        self.q = queue.Queue()
        self.on_change = None          # callable(kind, toast|None)
        self._core_cursor = 1
        self._version = (0, None)
        self.flags_backed_up = False
        self.mods = mods.ModManager(DATA_DIR, ASSETS_DIR, self.store)
        try:
            self.mods.ensure_builtin_looks()
            self.store.save()
        except Exception:
            pass
        self._applied_look = None
        self._last_launch = None
        self._notes_shown = set()
        self.on_alert = None            # callable(text) -> tray notification
        self.session_listeners = []     # callable(acc, session|None, status)
        self._sched_done = set()

    # ------------------------------------------------------------ lifecycle
    def start(self):
        if self.store.settings["multiInstance"]:
            self.multi.enable()
        threading.Thread(target=self._worker, daemon=True).start()
        threading.Thread(target=self._monitor, daemon=True).start()
        threading.Thread(target=self.refresh_avatars, daemon=True).start()
        threading.Thread(target=self._scheduler, daemon=True).start()

    def shutdown(self):
        for aid, s in list(self.sessions.items()):
            acc = self.store.account(aid)
            if acc and self._alive(s)[0]:
                self._record_history(acc, s, "Still running")
        self.multi.disable()
        self.store.save()

    def notify(self, kind="status", toast=None):
        if self.on_change:
            try:
                self.on_change(kind, toast)
            except Exception:
                pass

    def log(self, text, kind="info", toast=True):
        with self.store.lock:
            self.store.d["activity"].insert(0, {"t": time.time(), "text": text, "kind": kind})
            del self.store.d["activity"][40:]
        self.notify("status", {"text": text, "kind": kind} if toast else None)

    def set_status(self, acc, status):
        if acc and acc.get("status") != status:
            acc["status"] = status
            acc["statusAt"] = time.time()
            sess = self.sessions.get(acc["id"])
            for fn in list(self.session_listeners):
                try:
                    fn(acc, sess, status)
                except Exception:
                    pass
            return True
        return False

    def alert(self, text):
        if self.on_alert and self.store.settings.get("notify", True):
            try:
                self.on_alert(text)
            except Exception:
                pass

    # ------------------------------------------------------------ history / playtime
    def _record_history(self, acc, s, end_status):
        if not s or not s.started:
            return
        dur = time.time() - s.started
        if dur < 5:
            return
        entry = {"aid": acc["id"], "place": s.place, "game": s.game_name, "start": s.started, "end": time.time(),
                 "status": end_status, "source": s.source}
        with self.store.lock:
            h = self.store.d.setdefault("history", [])
            h.insert(0, entry)
            del h[5000:]
        stats.record_session(self.store, entry)
        if s.place and not s.game_name:
            def fill(e=entry):
                try:
                    e["game"] = roblox.place_name(e["place"]) or ""
                    stats.name_game(self.store, e["place"], e["game"])
                    self.store.save()
                except Exception:
                    pass
            threading.Thread(target=fill, daemon=True).start()

    def history(self, aid=None, limit=40):
        h = self.store.d.get("history", [])
        return [e for e in h if aid is None or e["aid"] == aid][:limit]

    def _live_rows(self):
        return [{"aid": a, "place": s.place, "game": s.game_name, "start": s.started}
                for a, s in list(self.sessions.items()) if self._alive(s)[0]]

    def check_badges(self):
        try:
            new = stats.check_badges(self.store, self._live_rows())
        except Exception:
            return []
        if new:
            names = {d["id"]: d["name"] for d in stats.badge_defs()}
            self.log(f"Badge unlocked: {names[new[-1]]}" + (f" (+{len(new) - 1} more)" if len(new) > 1 else ""), "ok", toast=False)
            self.store.save()
            self.notify("badge")
        return new

    def stats(self, aid=None, rng="7d"):
        now = time.time()
        live = [{"aid": a, "place": s.place, "game": s.game_name, "start": s.started}
                for a, s in list(self.sessions.items()) if self._alive(s)[0]]
        return stats.compute(self.store, live, aid, rng, now)

    def playtime(self, aid=None, days=7):
        """Seconds played per game and per day over the last `days` days (live sessions included)."""
        now = time.time()
        today = _dt.date.today()
        start_day = today - _dt.timedelta(days=days - 1)
        rows = list(self.store.d.get("history", []))
        for a_id, s in self.sessions.items():
            if self._alive(s)[0]:
                rows.append({"aid": a_id, "place": s.place, "game": s.game_name, "start": s.started, "end": now, "source": s.source})
        per_game, per_day = {}, {(start_day + _dt.timedelta(days=i)).isoformat(): 0 for i in range(days)}
        for e in rows:
            if aid is not None and e["aid"] != aid:
                continue
            st, en = e["start"], e["end"]
            day = _dt.date.fromtimestamp(st)
            while st < en:
                nxt = _dt.datetime.combine(day + _dt.timedelta(days=1), _dt.time()).timestamp()
                part = min(en, nxt) - st
                k = day.isoformat()
                if k in per_day:
                    per_day[k] += part
                    g = per_game.setdefault(e.get("place") or "?", {"place": e.get("place"), "name": e.get("game") or "", "seconds": 0})
                    g["seconds"] += part
                    if e.get("game"):
                        g["name"] = e["game"]
                st, day = min(en, nxt), day + _dt.timedelta(days=1)
        games = sorted(per_game.values(), key=lambda g: -g["seconds"])
        return {"days": [{"day": k, "seconds": int(v)} for k, v in per_day.items()],
                "games": [dict(g, seconds=int(g["seconds"])) for g in games[:8]],
                "total": int(sum(per_day.values()))}

    # ------------------------------------------------------------ health / bulk add
    def health_check(self):
        """Checks every saved login, slowly, so expired ones show up before a launch fails."""
        bad = 0
        for acc in list(self.store.d["accounts"]):
            if not acc.get("cookie"):
                self.set_status(acc, "Login expired")
                bad += 1
                continue
            if acc.get("status") in ALIVE or acc.get("status") == "Queued":
                continue
            try:
                roblox.get_user(self.store.cookie(acc))
                if acc.get("status") == "Login expired":
                    self.set_status(acc, "Offline")
            except RobloxError as e:
                if "expired" in str(e).lower():
                    self.set_status(acc, "Login expired")
                    bad += 1
            except Exception:
                pass
            acc["checkedAt"] = time.time()
            time.sleep(1.2)
        self.store.save()
        self.notify("status")
        if bad:
            self.alert(f"{bad} account login{'s' if bad > 1 else ''} expired")
        return bad

    def add_cookies(self, text):
        import re as _re
        found = _re.findall(r"_\|WARNING:[^\s]+|[A-Za-z0-9_\-]{200,}", text or "")
        added, failed = [], 0
        for c in list(dict.fromkeys(found))[:50]:
            try:
                added.append(self.add_cookie(c)["username"])
            except Exception:
                failed += 1
            time.sleep(0.4)
        return added, failed

    # ------------------------------------------------------------ queries
    def running_count(self):
        return len(winsys.roblox_pids())

    def roblox_info(self):
        player = winsys.find_player(self.store.settings.get("robloxPath", ""))
        latest = self.latest_version()
        cur = player.parent.name if player else None
        return {"path": str(player.parent) if player else "", "version": cur, "latest": latest,
                "upToDate": bool(cur and (latest is None or cur == latest))}

    def latest_version(self):
        t, v = self._version
        if time.time() - t > 600:
            try:
                v = roblox.latest_client_version()
            except Exception:
                v = None
            self._version = (time.time(), v)
        return v

    def refresh_avatars(self):
        ids = [a["id"] for a in self.store.d["accounts"]]
        try:
            urls = roblox.get_headshots(ids)
        except Exception:
            return
        with self.store.lock:
            for a in self.store.d["accounts"]:
                if urls.get(a["id"]):
                    a["avatar"] = urls[a["id"]]
            self.store.save()
        self.notify("data")

    # ------------------------------------------------------------ accounts
    def add_cookie(self, raw):
        cookie = roblox.clean_cookie(raw)
        if len(cookie) < 100:
            raise RobloxError("That doesn't look like a full cookie")
        user = roblox.get_user(cookie)
        acc = self.store.upsert_account(user, cookie)
        threading.Thread(target=self.refresh_avatars, daemon=True).start()
        self.log(f"Added {user['name']}", "ok")
        return acc

    def check_account(self, aid):
        acc = self.store.account(aid)
        try:
            user = roblox.get_user(self.store.cookie(acc))
            acc.update(username=user["name"], displayName=user["displayName"])
            if acc["status"] == "Login expired":
                self.set_status(acc, "Offline")
            ok = True
        except RobloxError:
            self.set_status(acc, "Login expired")
            ok = False
        self.store.save()
        self.notify("data")
        return ok

    # ------------------------------------------------------------ launching
    def launch(self, account_ids, spec):
        spec = dict(spec)
        for aid in account_ids:
            acc = self.store.account(aid)
            if acc:
                self.set_status(acc, "Queued")
                self.q.put((aid, spec))
        self.notify("status")

    def launch_preset(self, preset_id):
        p = self.store.preset(preset_id)
        if not p:
            raise RobloxError("Preset not found")
        ids = [a for a in p["accounts"] if self.store.account(a)]
        if not ids:
            raise RobloxError("No accounts in this preset")
        if not (p["game"] or p["server"] == "private"):
            raise RobloxError("Pick a game first")
        self.launch(ids, {"game": p["game"], "server": p["server"], "serverValue": p["serverValue"],
                          "profile": p["profile"], "look": p.get("look", "__account__"),
                          "autoRejoin": p["autoRejoin"], "delay": p["delay"],
                          "source": p["name"]})
        self.log(f"Launching {p['name']} ({len(ids)})", "info")

    def _worker(self):
        while True:
            aid, spec = self.q.get()
            try:
                self._launch_one(aid, spec)
            except RobloxError as e:
                acc = self.store.account(aid)
                if acc:
                    self.set_status(acc, "Login expired" if "expired" in str(e).lower() else "Failed")
                    stats.bump(self.store, aid, "f")
                self.log(f"{self._name(aid)}: {e}", "error")
            except Exception as e:
                acc = self.store.account(aid)
                if acc:
                    self.set_status(acc, "Failed")
                    stats.bump(self.store, aid, "f")
                self.log(f"{self._name(aid)}: {e}", "error")
            self.store.save()
            self.notify("status")
            if not self.q.empty():
                time.sleep(max(0, int(spec.get("delay", self.store.settings["delay"]))))

    def _name(self, aid):
        a = self.store.account(aid)
        return (a.get("alias") or a["username"]) if a else str(aid)

    def _resolve_profile(self, acc, spec):
        pid = spec.get("profile") or "__account__"
        if pid == "__none__":          # Purrfect launches never use alt optimization
            return None
        if pid == "__account__":
            pid = acc.get("profile") or ""
        return self.store.profile(pid) if pid else None

    def resolve_look(self, acc, spec=None):
        lid = (spec or {}).get("look") or "__account__"
        if lid == "__account__":
            lid = acc.get("look") or ""
        if lid == "":
            lid = self.store.settings.get("globalLook") or ""
        if not lid or lid == VANILLA:
            return None
        return self.mods.look(lid)

    def _wait_for_previous(self, look_id):
        """Clients load sky/font/cursor files while joining. If the previous account
        used a different look and is still joining, wait so it isn't overwritten."""
        prev = self._last_launch
        if not prev or prev[1] == look_id:
            return
        s = self.sessions.get(prev[0])
        end = time.time() + 45
        while s and time.time() < end and not s.in_game and self._alive(s)[0]:
            acc = self.store.account(prev[0])
            if acc and acc.get("status") == "In game":
                break
            time.sleep(1)

    def apply_look_now(self, look_id):
        """Writes a look into the installed Roblox (for launches outside ROcat too)."""
        player = winsys.find_player(self.store.settings.get("robloxPath", ""))
        if not player:
            raise RobloxError("Roblox isn't installed")
        look = None if look_id in ("", VANILLA) else self.mods.look(look_id)
        self._backup_flags(player.parent)
        notes = self.mods.apply(player.parent, look)
        optimize.write_flags(player.parent, mods.look_flags(look))
        self._applied_look = (str(player.parent), look_id or VANILLA)
        return notes

    def _launch_one(self, aid, spec):
        st = self.store.settings
        acc = self.store.account(aid)
        if not acc:
            return
        old = self.sessions.get(aid)
        if old and winsys.pid_alive(old.pid) and st["closeExisting"]:
            old.user_closed = True
            winsys.kill_pid(old.pid)
            time.sleep(1.5)
        self.set_status(acc, "Launching")
        self.notify("status")

        cookie = self.store.cookie(acc)
        place = roblox.parse_place_id(spec.get("game", ""))
        job = link = None
        if spec.get("server") == "job" and spec.get("serverValue", "").strip():
            job = spec["serverValue"].strip()
        elif spec.get("server") == "private":
            kind, pl, code = roblox.parse_private(spec.get("serverValue", ""))
            if not kind:
                raise RobloxError("Private server link not recognised")
            if kind == "share":
                pl, link = roblox.resolve_share_link(cookie, code)
            else:
                link = code
            place = pl or place
        if not place:
            raise RobloxError("No game set")

        profile = self._resolve_profile(acc, spec)
        player = winsys.find_player(st.get("robloxPath", ""))
        latest = self.latest_version()
        direct = (st["launchMethod"] == "direct" and player is not None
                  and (latest is None or player.parent.name == latest))
        if st["launchMethod"] == "direct" and not direct:
            self.log("Roblox needs an update, launching through Roblox this time", "warn")
        look = self.resolve_look(acc, spec)
        look_id = look["id"] if look else VANILLA
        if direct:
            self._wait_for_previous(look_id)
            self._backup_flags(player.parent)
            flags = mods.look_flags(look)
            flags.update(optimize.build_flags(profile))   # optimization wins over looks
            optimize.write_flags(player.parent, flags)
            key = (str(player.parent), look_id)
            if self._applied_look != key:
                for note in self.mods.apply(player.parent, look):
                    if note not in self._notes_shown:
                        self._notes_shown.add(note)
                        self.log(note, "warn")
                self._applied_look = key

        if st.get("multiInstance") and not self.multi.ensure(sorted(winsys.roblox_pids())):
            self.log("Roblox was already open before ROcat and is blocking a second window. "
                     "Close Roblox once (ROcat can do it for you), then multi-instance works until you quit ROcat."
                     + (f" ({self.multi.last_error})" if self.multi.last_error else ""), "warn")
        ticket = roblox.get_auth_ticket(cookie)
        uri = roblox.build_launch_uri(ticket, place, job, link)
        sess = Session(aid, spec, profile)
        sess.place = str(place)
        if direct:
            sess.popen = subprocess.Popen([str(player), uri], cwd=str(player.parent))
            sess.pid = sess.popen.pid
        else:
            before = winsys.roblox_pids()
            os.startfile(uri)  # noqa  (Windows only)
            sess.pid = self._wait_new_pid(before, 40)
        self.sessions[aid] = sess
        stats.bump(self.store, aid, "l")
        self._last_launch = (aid, look_id)
        acc["lastLaunched"] = time.time()
        acc["lastGame"] = place
        self.set_status(acc, "Joining")
        self.notify("status")

        hwnd = self._wait_window(sess.pid, 45)
        self._apply_process(sess, hwnd)
        extra = " · ".join(x for x in (profile and profile["name"], look and look["name"]) if x)
        self.log(f"{self._name(aid)} launched" + (f" · {extra}" if extra else ""), "ok", toast=False)

    def _backup_flags(self, version_dir):
        if self.flags_backed_up:
            return
        f = Path(version_dir) / "ClientSettings" / "ClientAppSettings.json"
        bk = DATA_DIR / "original-ClientAppSettings.json"
        if f.exists() and not bk.exists():
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            bk.write_bytes(f.read_bytes())
        self.flags_backed_up = True

    def _wait_new_pid(self, before, timeout):
        end = time.time() + timeout
        while time.time() < end:
            new = winsys.roblox_pids() - before
            if new:
                return max(new)
            time.sleep(0.5)
        raise RobloxError("Roblox didn't start")

    def _wait_window(self, pid, timeout):
        end = time.time() + timeout
        while pid and time.time() < end:
            w = winsys.windows_by_pid([pid]).get(pid)
            if w:
                return w
            if not winsys.pid_alive(pid):
                return None
            time.sleep(0.5)
        return None

    def _apply_process(self, sess, hwnd):
        p = sess.profile and optimize.normalize(sess.profile)
        if not p or not sess.pid:
            return
        pr = p["process"]
        steps = [
            (pr["priority"] != "normal", lambda: winsys.set_priority(sess.pid, pr["priority"])),
            (int(pr["cores"]) > 0, lambda: self._set_cores(sess.pid, int(pr["cores"]))),
            (float(pr["cpuLimit"]) > 0, lambda: setattr(sess, "job", winsys.cpu_limit(sess.pid, float(pr["cpuLimit"])))),
            (bool(optimize.window_size(p)) and hwnd, lambda: winsys.resize_window(hwnd, *optimize.window_size(p))),
        ]
        for cond, fn in steps:
            if cond:
                try:
                    fn()
                except Exception:
                    pass

    def _set_cores(self, pid, n):
        total = winsys.cpu_count()
        n = min(n, total)
        cores = [(self._core_cursor + i) % total for i in range(n)]
        self._core_cursor = (self._core_cursor + n) % total or 1
        winsys.set_affinity(pid, cores)

    # ------------------------------------------------------------ closing / windows
    def close(self, account_ids):
        for aid in account_ids:
            s = self.sessions.get(aid)
            if s:
                s.user_closed = True
                winsys.kill_pid(s.pid)

    def close_all(self):
        for s in self.sessions.values():
            s.user_closed = True
        winsys.kill_all_roblox()
        self.log("Closed all clients", "info")

    def foreign_pids(self):
        """Roblox clients that ROcat didn't start (opened from the website, desktop app, etc.)."""
        ours = {sess.pid for sess in self.sessions.values() if sess.pid}
        return winsys.roblox_pids() - ours

    def close_foreign(self):
        pids = self.foreign_pids()
        for pid in pids:
            winsys.kill_pid(pid)
        end = time.time() + 6
        while time.time() < end and self.foreign_pids():
            time.sleep(0.3)
        # take Roblox's single-client lock again now that nothing else holds it
        if self.store.settings.get("multiInstance"):
            self.multi.disable()
            self.multi.enable()
        if pids:
            self.log(f"Closed {len(pids)} Roblox window{'s' if len(pids) != 1 else ''} not started by ROcat", "info", toast=False)
        return len(pids)

    def _ordered_pids(self):
        ours = [s.pid for s in sorted(self.sessions.values(), key=lambda x: x.started) if s.pid]
        rest = sorted(winsys.roblox_pids() - set(ours))
        return [p for p in ours if p in winsys.roblox_pids()] + rest

    def tile(self, layout="grid"):
        saved = None
        if layout.startswith("saved:"):
            saved = next((l for l in self.store.settings.get("layouts", []) if l.get("name") == layout[6:]), None)
            if not saved:
                return 0
        return winsys.tile_layout(self._ordered_pids(), layout, saved and saved.get("rects"))

    def save_layout(self, name):
        rects = winsys.capture_layout(self._ordered_pids())
        if not rects:
            raise RobloxError("Open some Roblox windows first")
        lays = [l for l in self.store.settings.get("layouts", []) if l.get("name") != name]
        lays.append({"name": name, "rects": rects})
        self.store.settings["layouts"] = lays[-12:]
        self.store.save()
        return len(rects)

    # ------------------------------------------------------------ schedules
    def _scheduler(self):
        while True:
            time.sleep(15)
            try:
                self._run_schedules(_dt.datetime.now())
            except Exception:
                pass

    def _run_schedules(self, now):
        hm, day, date = now.strftime("%H:%M"), now.weekday(), now.date().isoformat()
        for p in list(self.store.d["presets"]):
            sc = p.get("schedule") or {}
            if not sc.get("on") or day not in (sc.get("days") or []):
                continue
            for what in ("time", "close"):
                if sc.get(what) != hm:
                    continue
                key = f"{p['id']}:{what}:{date}:{hm}"
                if key in self._sched_done:
                    continue
                self._sched_done.add(key)
                if what == "close":
                    self.close(p.get("accounts", []))
                    self.log(f"Schedule closed {p['name']}", "info")
                    continue
                if not self.store.entropy:
                    self.log(f"Schedule skipped {p['name']}: unlock ROcat first", "warn")
                    self.alert(f"Couldn't start {p['name']}: ROcat is locked")
                    continue
                try:
                    self.launch_preset(p["id"])
                    self.alert(f"Schedule started {p['name']}")
                except Exception as e:
                    self.log(f"Schedule {p['name']}: {e}", "error")

    # ------------------------------------------------------------ seasonal looks
    @staticmethod
    def _easter(y):
        a, b, c = y % 19, y // 100, y % 100
        d, e = b // 4, b % 4
        g = (8 * b + 13) // 25
        h = (19 * a + b - d - g + 15) % 30
        j, k = c // 4, c % 4
        m = (a + 11 * h) // 319
        r = (2 * e + 2 * j - k - h + m + 32) % 7
        n = (h - m + r + 90) // 25
        return _dt.date(y, n, (h - m + r + n + 19) % 32)

    def season_for(self, day=None):
        day = day or _dt.date.today()
        if day.month == 10:
            return "halloween"
        if day.month == 12 and day.day <= 26:
            return "christmas"
        e = self._easter(day.year)
        if e - _dt.timedelta(days=14) <= day <= e + _dt.timedelta(days=7):
            return "easter"
        return ""

    def auto_season(self, day=None):
        """Switches Purrfect to the season's look while it lasts, then back. Returns a message or ''."""
        st = self.store.settings
        if not st.get("autoSeasons"):
            return ""
        season = self.season_for(day)
        seasons = {"halloween", "easter", "christmas"}
        cur = st.get("clientLook", "")
        if season and self.mods.look(season):
            if cur != season and st.get("seasonApplied") != season:
                if cur not in seasons:
                    st["seasonPrev"] = cur
                st.update(clientLook=season, seasonApplied=season)
                self.store.save()
                return f"It's {'Halloween' if season == 'halloween' else season.title()} season, switched to {self.mods.look(season)['name']}"
        elif st.get("seasonApplied"):
            if cur in seasons and st.get("seasonPrev"):
                st["clientLook"] = st["seasonPrev"]
            st.update(seasonApplied="", seasonPrev="")
            self.store.save()
            return "Season's over, your usual look is back"
        return ""

    # ------------------------------------------------------------ monitor
    def _monitor(self):
        while True:
            time.sleep(max(1, int(self.store.settings.get("pollSec", 3))))
            changed = False
            now = time.time()
            for aid, s in list(self.sessions.items()):
                acc = self.store.account(aid)
                if not acc:
                    self.sessions.pop(aid, None)
                    continue
                if acc["status"] in ("Launching", "Queued"):
                    continue
                alive, rc = self._alive(s)
                if not alive:
                    # 0 = normal exit (X or Leave), 1 = ended from Task Manager: both are the user closing it
                    status = "Offline" if s.user_closed else ("Crashed" if rc not in (None, 0, 1) else "Closed")
                    winsys.close_handle(s.job)
                    self.sessions.pop(aid, None)
                    self._record_history(acc, s, status)
                    changed |= self.set_status(acc, status)
                    if status == "Crashed":
                        stats.bump(self.store, aid, "c")
                        self.log(f"{self._name(aid)} crashed", "error")
                        self.alert(f"{self._name(aid)} crashed")
                        self._maybe_rejoin(s)
                    continue
                p = s.profile and optimize.normalize(s.profile)
                if p and p["window"]["mute"] and not s.muted:
                    s.muted = winsys.mute_pid(s.pid)
                if p and int(p["process"]["trimSec"]) > 0 and now - s.last_trim >= int(p["process"]["trimSec"]):
                    winsys.trim_memory(s.pid)
                    s.last_trim = now
                if now - s.last_presence >= 8:
                    s.last_presence = now
                    try:
                        pres = roblox.get_presence(self.store.cookie(acc), aid)
                    except Exception:
                        continue
                    if pres.get("userPresenceType") == 2:
                        if not s.in_game:
                            stats.bump(self.store, aid, "j", join_sec=now - s.started)
                            if s.retries:
                                stats.bump(self.store, aid, "ro")
                        s.in_game, s.miss = True, 0
                        if pres.get("placeId"):
                            s.place = str(pres.get("rootPlaceId") or pres.get("placeId"))
                        if pres.get("lastLocation") and not s.game_name:
                            s.game_name = str(pres.get("lastLocation"))[:80]
                        status = "In game"
                    elif s.in_game:
                        s.miss += 1
                        status = "Disconnected" if s.miss >= 2 else acc["status"]
                    else:
                        status = "Joining" if now - s.started < 90 else "In menu"
                    if self.set_status(acc, status):
                        changed = True
                        if status == "Disconnected":
                            stats.bump(self.store, aid, "dc")
                            self.log(f"{self._name(aid)} disconnected", "warn")
                            self.alert(f"{self._name(aid)} disconnected")
                            if self._rejoin_on(s) and s.retries < int(self.store.settings["rejoinMax"]):
                                s.user_closed = True
                                winsys.kill_pid(s.pid)
                                self._maybe_rejoin(s, force=True)
            stats.peak(self.store, len(self.sessions))
            stats.peak_ingame(self.store, sum(1 for x in list(self.sessions.values()) if x.in_game))
            if now - self._badge_check >= 30:
                self._badge_check = now
                self.check_badges()
            if changed:
                self.store.save()
            self.notify("status")

    def _alive(self, s):
        if s.popen is not None:
            rc = s.popen.poll()
            return rc is None, rc
        return winsys.pid_alive(s.pid), None

    def _rejoin_on(self, s):
        return bool(s.spec.get("autoRejoin") or self.store.settings.get("autoRejoin"))

    def _maybe_rejoin(self, s, force=False):
        if not (force or self._rejoin_on(s)):
            return
        if s.retries >= int(self.store.settings["rejoinMax"]):
            stats.bump(self.store, s.aid, "gu")
            self.log(f"{self._name(s.aid)}: gave up rejoining", "warn")
            return
        stats.bump(self.store, s.aid, "r")
        spec = dict(s.spec, _retries=s.retries + 1)
        self.log(f"Rejoining {self._name(s.aid)} ({spec['_retries']})", "info")
        self.alert(f"Rejoining {self._name(s.aid)}")
        threading.Timer(5, lambda: self.launch([s.aid], spec)).start()
