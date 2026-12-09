"""App password.

* The password is stored only as a salted PBKDF2-SHA256 hash.
* A second, separate PBKDF2 key (never stored) is fed to Windows DPAPI as extra
  "entropy" for every saved Roblox login. So a login can only be decrypted by
  this Windows user AND someone who knows the ROcat password. Another program
  running as you can't read them by itself.
* "Remember for 24 hours" keeps that key in a DPAPI-protected token for a day.
  That is the convenience trade-off: during those 24 hours, the Windows account
  alone is enough.
* Wrong guesses are processed one at a time, slow down, and after 5 misses lock
  the screen for a while, even across restarts.
* Forgetting the password means resetting, which deletes the saved logins
  (they can't be decrypted without it anyway).
"""
import base64
import hashlib
import hmac
import json
import os
import threading
import time

from . import winsys

ITERATIONS = 240_000
REMEMBER_SECONDS = 24 * 3600
MIN_LEN = 6
FREE_TRIES = 5


class AppLock:
    def __init__(self, store):
        self.store = store
        self.unlocked = False
        self._attempt = threading.Lock()
        self.check_remember()

    @property
    def cfg(self):
        return self.store.d.setdefault("lock", {})

    def has_password(self):
        return bool(self.cfg.get("hash"))

    @staticmethod
    def _pbkdf2(pw, salt, iterations):
        return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, iterations)

    def _verify(self, pw):
        c = self.cfg
        if not c.get("hash"):
            return False
        got = self._pbkdf2(pw, base64.b64decode(c["salt"]), int(c.get("iterations", ITERATIONS)))
        return hmac.compare_digest(got, base64.b64decode(c["hash"]))

    def _key_for(self, pw, cfg=None):
        c = cfg or self.cfg
        return self._pbkdf2(pw, base64.b64decode(c["ksalt"]), int(c.get("iterations", ITERATIONS)))

    def _new_cfg(self, pw):
        salt, ksalt = os.urandom(16), os.urandom(16)
        return {"salt": base64.b64encode(salt).decode(), "ksalt": base64.b64encode(ksalt).decode(),
                "iterations": ITERATIONS, "hash": base64.b64encode(self._pbkdf2(pw, salt, ITERATIONS)).decode()}

    def _open_with(self, key):
        self.store.entropy = key
        self.store.migrate_cookies()
        self.unlocked = True

    # ------------------------------------------------------------------ actions
    def create(self, pw):
        with self._attempt:
            if self.has_password():
                raise ValueError("A password is already set")
            if len(pw or "") < MIN_LEN:
                raise ValueError(f"Use at least {MIN_LEN} characters")
            self.cfg.clear()
            self.cfg.update(self._new_cfg(pw))
            self._open_with(self._key_for(pw))
            self.store.save()

    def wait_left(self):
        return max(0, int(self.cfg.get("lockedUntil", 0) - time.time()))

    def unlock(self, pw, remember=False):
        """Returns (ok, message)."""
        with self._attempt:                       # one guess at a time
            wait = self.wait_left()
            if wait:
                return False, f"Too many tries. Wait {wait}s"
            if self._verify(pw or ""):
                self.cfg.pop("fails", None)
                self.cfg.pop("lockedUntil", None)
                key = self._key_for(pw)
                self._open_with(key)
                if remember:
                    token = json.dumps({"until": time.time() + REMEMBER_SECONDS, "h": self.cfg["hash"][:24],
                                        "k": base64.b64encode(key).decode()})
                    self.cfg["remember"] = base64.b64encode(winsys.protect(token.encode())).decode()
                else:
                    self.cfg.pop("remember", None)
                self.store.save()
                return True, ""
            fails = int(self.cfg.get("fails", 0)) + 1
            self.cfg["fails"] = fails
            if fails >= FREE_TRIES:
                self.cfg["lockedUntil"] = time.time() + min(900, 30 * 2 ** (fails - FREE_TRIES))
            self.store.save()
            time.sleep(min(fails, 6) * 0.4)
            wait = self.wait_left()
            return False, (f"Wrong password. Wait {wait}s" if wait else "Wrong password")

    def check_remember(self):
        tok = self.cfg.get("remember")
        if not tok or not self.has_password():
            return False
        try:
            d = json.loads(winsys.unprotect(base64.b64decode(tok)).decode())
            if d.get("until", 0) > time.time() and d.get("h") == self.cfg["hash"][:24] and d.get("k"):
                self._open_with(base64.b64decode(d["k"]))
                return True
        except Exception:
            pass
        self.cfg.pop("remember", None)
        return False

    def remember_left(self):
        tok = self.cfg.get("remember")
        if not tok:
            return 0
        try:
            d = json.loads(winsys.unprotect(base64.b64decode(tok)).decode())
            return max(0, int(d.get("until", 0) - time.time()))
        except Exception:
            return 0

    def lock(self):
        """Locks the window. The key stays in memory so running accounts keep being
        watched and can auto-rejoin; it is never written to disk."""
        self.unlocked = False
        self.cfg.pop("remember", None)
        self.store.save()

    def change(self, old, new):
        with self._attempt:
            if not self._verify(old or ""):
                raise ValueError("Current password is wrong")
            if len(new or "") < MIN_LEN:
                raise ValueError(f"Use at least {MIN_LEN} characters")
            old_key = self._key_for(old)
            cfg = self._new_cfg(new)
            new_key = self._key_for(new, cfg)
            self.store.rekey_cookies(old_key, new_key)
            self.cfg.clear()
            self.cfg.update(cfg)
            self.store.entropy = new_key
            self.store.save()

    def reset(self):
        """Forgot password: remove every saved login, then allow a new password."""
        with self._attempt, self.store.lock:
            for a in self.store.d["accounts"]:
                a["cookie"] = ""
                a.pop("cv", None)
                a["status"] = "Login expired"
            self.cfg.clear()
            self.store.entropy = None
            self.store.save()
        self.unlocked = False
