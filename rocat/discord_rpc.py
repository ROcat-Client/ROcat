"""Discord status ("ROcat - playing Adopt Me!") over Discord's local IPC pipe.

Discord shows the *application name* as the headline. ROcat uses its own
official Discord app unless a custom Application ID is set in Settings. Nothing is sent anywhere except to the Discord app on this PC.
"""
import json
import os
import queue
import struct
import sys
import threading
import time
import uuid


class DiscordRPC:
    def __init__(self):
        self.app_id = ""
        self.enabled = False
        self._pipe = None
        self._q = queue.Queue()
        threading.Thread(target=self._loop, daemon=True).start()

    def configure(self, enabled, app_id):
        app_id = "".join(c for c in str(app_id or "") if c.isdigit())[:24]
        changed = app_id != self.app_id
        self.enabled, self.app_id = bool(enabled) and bool(app_id), app_id
        if changed or not self.enabled:
            self._close()

    def set(self, game, look=None, start=None):
        if self.enabled:
            self._q.put(("set", game, look, start))

    def clear(self):
        self._q.put(("clear", None, None, None))

    # ------------------------------------------------------------ internals
    def _connect(self):
        if sys.platform != "win32" or not self.app_id:
            return False
        for i in range(10):
            try:
                self._pipe = open(rf"\\?\pipe\discord-ipc-{i}", "r+b", buffering=0)
                self._send(0, {"v": 1, "client_id": self.app_id})
                self._recv()
                return True
            except OSError:
                self._pipe = None
        return False

    def _send(self, op, payload):
        data = json.dumps(payload).encode()
        self._pipe.write(struct.pack("<II", op, len(data)) + data)

    def _recv(self):
        hdr = self._pipe.read(8)
        if len(hdr) < 8:
            raise OSError("closed")
        _op, n = struct.unpack("<II", hdr)
        return json.loads(self._pipe.read(n) or b"{}")

    def _close(self):
        try:
            if self._pipe:
                self._pipe.close()
        except OSError:
            pass
        self._pipe = None

    def _activity(self, game, look, start):
        act = {"details": f"ROcat - playing {game}"[:128], "assets": {"large_image": "https://raw.githubusercontent.com/ROcat-Client/ROcat/main/assets/ROcat-512.png", "large_text": "ROcat"}}
        if look:
            act["state"] = f"Look: {look}"[:128]
        if start:
            act["timestamps"] = {"start": int(start)}
        return act

    def _loop(self):
        while True:
            kind, game, look, start = self._q.get()
            if kind == "set" and not self.enabled:
                continue
            for _ in range(2):
                try:
                    if not self._pipe and not self._connect():
                        break
                    self._send(1, {"cmd": "SET_ACTIVITY", "nonce": str(uuid.uuid4()),
                                   "args": {"pid": os.getpid(), "activity": self._activity(game, look, start) if kind == "set" else None}})
                    self._recv()
                    break
                except (OSError, ValueError):
                    self._close()
                    time.sleep(1)
