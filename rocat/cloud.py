"""ROcat Cloud: link Discord, read server roles for badges, and keep stats/badges/settings safe across reinstalls.

Never uploaded: Roblox cookies, passwords, the ROcat lock, account list. Only what `payload()` builds.
"""
import base64
import copy
import hashlib
import html
import json
import secrets
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from . import sanitize, stats, winsys

CLOUD_URL = "https://rocat-cloud.rocat-client.workers.dev"
KOFI_URL = "https://ko-fi.com/rocatclient"
SYNC_EVERY = 600          # seconds between uploads (only when something changed)
CHECK_EVERY = 3 * 3600    # seconds between role checks
HISTORY_SYNC = 400        # most recent sessions kept in the cloud


class CloudError(Exception):
    def __init__(self, msg, code=0):
        super().__init__(msg)
        self.code = code


class Cloud:
    def __init__(self, store, on_change=None, base=None):
        self.store = store
        self.base = (base or CLOUD_URL).rstrip("/")
        self.on_change = on_change or (lambda: None)
        self._lock = threading.Lock()
        self._linking = None

    # ------------------------------------------------------------ local state
    @property
    def st(self):
        return self.store.d.setdefault("cloud", {})

    def _token(self):
        t = self.st.get("tok")
        if not t:
            return None
        try:
            return winsys.unprotect(base64.b64decode(t)).decode()
        except Exception:
            return None

    def linked(self):
        return bool(self._token())

    def status(self):
        s = self.st
        return {"linked": self.linked(), "user": s.get("user"), "member": s.get("member"),
                "checked": s.get("checked", 0), "synced": s.get("synced", 0), "error": s.get("error", ""),
                "linking": self._linking is not None, "kofi": KOFI_URL}

    # ------------------------------------------------------------ http
    def _req(self, method, path, body=None, auth=True):
        headers = {"User-Agent": "ROcat", "Accept": "application/json"}
        if auth:
            tok = self._token()
            if not tok:
                raise CloudError("Not linked")
            headers["Authorization"] = "Bearer " + tok
        data = None
        if body is not None:
            data = json.dumps(body, separators=(",", ":")).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read(4_000_000) or b"{}")
        except urllib.error.HTTPError as e:
            if e.code == 401 and auth:
                self._forget("Your Discord link expired. Link again to keep syncing.")
            try:
                msg = json.loads(e.read(10000)).get("error")
            except Exception:
                msg = None
            raise CloudError(msg or f"ROcat Cloud error {e.code}", e.code)
        except (urllib.error.URLError, TimeoutError, OSError):
            raise CloudError("Can't reach ROcat Cloud. Check your internet.")

    def _forget(self, error=""):
        with self.store.lock:
            for k in ("tok", "user", "member"):
                self.st.pop(k, None)
            self.st["error"] = error
        self.store.save()
        self.on_change()

    # ------------------------------------------------------------ link
    def link(self, timeout=300, opener=webbrowser.open):
        """Opens Discord in the browser and waits for the sign-in to come back to ROcat."""
        if self._linking:
            raise CloudError("Already linking. Finish in your browser.")
        nonce = secrets.token_urlsafe(24)
        result = {}
        done = threading.Event()

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                u = urlparse(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                if u.path != "/rocat-callback" or q.get("nonce") != nonce:
                    self.send_response(404)
                    self.end_headers()
                    return
                if q.get("token") and len(q["token"]) <= 80 and q["token"].isalnum():
                    result["token"] = q["token"]
                    title, text = "Linked ♡", "Your Discord is linked to ROcat. You can close this tab."
                else:
                    result["error"] = q.get("error") or "failed"
                    title, text = "Not linked", "Linking was cancelled. You can close this tab and try again in ROcat."
                body = _page(title, text).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                done.set()

        srv = HTTPServer(("127.0.0.1", 0), H)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        self._linking = srv
        self.on_change()
        try:
            opener(f"{self.base}/auth/start?port={port}&nonce={nonce}")
            if not done.wait(timeout):
                raise CloudError("Linking timed out. Try again.")
        finally:
            srv.shutdown()
            srv.server_close()
            self._linking = None
        if "token" not in result:
            raise CloudError("Linking was cancelled." if result.get("error") == "cancelled" else "Linking failed. Try again.")
        with self.store.lock:
            self.st["tok"] = base64.b64encode(winsys.protect(result["token"].encode())).decode()
            self.st["error"] = ""
        self.store.save()
        me = self.refresh()
        try:
            self.pull()
            self.push(force=True)
        except CloudError:
            pass
        return me

    def cancel_link(self):
        srv = self._linking
        if srv:
            threading.Thread(target=srv.shutdown, daemon=True).start()

    def unlink(self):
        try:
            self._req("POST", "/auth/logout", {})
        except CloudError:
            pass
        self._forget()

    def delete_cloud(self):
        self._req("DELETE", "/data")
        self._forget()

    # ------------------------------------------------------------ roles -> badges
    def refresh(self):
        me = self._req("GET", "/me")
        user = {k: str(me.get("user", {}).get(k, ""))[:200] for k in ("id", "name", "username", "avatar")}
        m = me.get("member") or {}
        member = {"inServer": bool(m.get("inServer")), "joinedAt": _iso(m.get("joinedAt")),
                  "boostingSince": _iso(m.get("boostingSince")),
                  "roles": [r for r in m.get("roles") or [] if isinstance(r, str) and len(r) < 40][:40]}
        with self.store.lock:
            self.st.update(user=user, member=member, checked=int(time.time()), error="")
        stats.disc_update(self.store, member)
        self.store.save()
        self.on_change()
        return {"user": user, "member": member}

    # ------------------------------------------------------------ sync
    def payload(self):
        d = self.store.d
        with self.store.lock:
            st = copy.deepcopy(stats.ensure(self.store))
            st.pop("badgesNew", None)
            settings = sanitize.settings(d["settings"], sanitize.PORTABLE_SETTINGS)
            for k in ("savedGames", "badgeShowcase", "badgeSound"):
                if k in d["settings"]:
                    settings[k] = copy.deepcopy(d["settings"][k])
            hist = copy.deepcopy(d.get("history", [])[:HISTORY_SYNC])
        return {"v": 1, "stats": st, "settings": settings, "history": hist}

    def _digest(self, p):
        return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def push(self, force=False):
        p = self.payload()
        dg = self._digest(p)
        if not force and dg == self.st.get("pushed"):
            return False
        try:
            self._req("PUT", "/data", p)
        except CloudError as e:
            if e.code == 429:          # uploaded moments ago; the next tick sends this
                with self.store.lock:
                    self.st["synced"] = int(time.time()) - SYNC_EVERY + 30
                return False
            raise
        with self.store.lock:
            self.st.update(pushed=dg, synced=int(time.time()))
        self.store.save()
        self.on_change()
        return True

    def pull(self):
        r = self._req("GET", "/data")
        data = r.get("data")
        if isinstance(data, dict):
            merge(self.store, data)
            self.store.save()
            self.on_change()
        return bool(data)

    def tick(self):
        """Called every minute by the app: role check every few hours, upload when something changed."""
        if not self.linked() or self._linking:
            return
        now = time.time()
        try:
            if now - self.st.get("checked", 0) >= CHECK_EVERY:
                self.refresh()
            if now - self.st.get("synced", 0) >= SYNC_EVERY:
                self.push()
        except CloudError as e:
            with self.store.lock:
                self.st["error"] = str(e)


# ---------------------------------------------------------------- merge (cloud -> this PC)
def merge(store, data):
    """Adds what the cloud knows to what this PC knows. Never deletes local data."""
    with store.lock:
        local = stats.ensure(store)
        rs = data.get("stats") if isinstance(data.get("stats"), dict) else {}
        for key, b in (rs.get("d") or {}).items():
            if not isinstance(b, dict) or "|" not in str(key):
                continue
            lb = local["d"].setdefault(key, {})
            for k, v in b.items():
                if k == "g" and isinstance(v, dict):
                    g = lb.setdefault("g", {})
                    for p, s in v.items():
                        if isinstance(s, (int, float)):
                            g[str(p)] = max(g.get(str(p), 0), s)
                elif isinstance(v, (int, float)):
                    lb[k] = max(lb.get(k, 0), v)
        for day, n in (rs.get("peak") or {}).items():
            if isinstance(n, int):
                local["peak"][day] = max(local["peak"].get(day, 0), n)
        for p, n in (rs.get("names") or {}).items():
            local["names"].setdefault(str(p), str(n)[:80])
        if isinstance(rs.get("since"), (int, float)) and rs["since"] > 0:
            local["since"] = min(local["since"] or rs["since"], rs["since"])
        if isinstance(rs.get("peakGame"), int):
            local["peakGame"] = max(local.get("peakGame", 0), rs["peakGame"])
        got = local.setdefault("badges", {})
        for bid, t in (rs.get("badges") or {}).items():
            if bid in stats.BADGE_IDS and isinstance(t, (int, float)):
                got[bid] = min(got.get(bid, t), t)
        stats.disc_merge(local, rs.get("disc"))
        # session history: union, newest first
        hist = store.d.setdefault("history", [])
        seen = {(e.get("aid"), int(e.get("start", 0))) for e in hist}
        for e in data.get("history") or []:
            try:
                k = (int(e["aid"]), int(e["start"]))
                if k not in seen and float(e["end"]) > float(e["start"]):
                    hist.append({"aid": k[0], "place": str(e.get("place") or "")[:20], "game": str(e.get("game") or "")[:80],
                                 "start": float(e["start"]), "end": float(e["end"]),
                                 "status": str(e.get("status") or "Closed")[:20], "source": str(e.get("source") or "")[:20]})
                    seen.add(k)
            except (KeyError, TypeError, ValueError):
                continue
        hist.sort(key=lambda e: -e["start"])
        del hist[5000:]
        # settings only fill in a fresh install, so a reinstall looks like before
        rset = data.get("settings")
        if isinstance(rset, dict) and store.d["settings"].get("opens", 0) <= 2:
            clean = sanitize.settings(rset, sanitize.PORTABLE_SETTINGS)
            store.d["settings"].update(clean)
            for k in ("savedGames", "badgeShowcase", "badgeSound"):
                if k in rset:
                    store.d["settings"][k] = sanitize.settings({k: rset[k]}).get(k, store.d["settings"].get(k))


def _iso(v):
    return v if isinstance(v, str) and 10 <= len(v) <= 40 else None


def _page(title, text):
    return f"""<!doctype html><meta charset="utf-8"><title>{html.escape(title)}</title>
<body style="margin:0;display:grid;place-items:center;height:100vh;background:#0b1020;color:#e8ecf8;font:15px system-ui,sans-serif">
<div style="text-align:center;max-width:420px;padding:24px"><div style="font-size:44px">ᓚᘏᗢ</div><h2>{html.escape(title)}</h2>
<p style="color:#9aa4bf">{html.escape(text)}</p></div>"""
