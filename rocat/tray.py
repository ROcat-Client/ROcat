"""System tray icon: keeps ROcat running when the window is closed, quick actions,
and Windows notifications for crashes/disconnects/rejoins."""
import threading


class Tray:
    def __init__(self, icon_path, on_open, on_quit, get_presets, on_preset, on_tile, on_close_all):
        self.icon = None
        self.ok = False
        try:
            import pystray
            from PIL import Image
        except Exception:
            return
        self._pystray = pystray
        img = Image.open(icon_path)

        def presets_menu():
            items = [pystray.MenuItem(p["name"], (lambda pid: (lambda icon, item: on_preset(pid)))(p["id"]))
                     for p in get_presets()[:15]]
            return items or [pystray.MenuItem("No presets", None, enabled=False)]

        menu = pystray.Menu(
            pystray.MenuItem("Open ROcat", lambda icon, item: on_open(), default=True),
            pystray.MenuItem("Launch preset", pystray.Menu(presets_menu)),
            pystray.MenuItem("Tile windows", lambda icon, item: on_tile()),
            pystray.MenuItem("Close all Roblox", lambda icon, item: on_close_all()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit ROcat", lambda icon, item: on_quit()),
        )
        self.icon = pystray.Icon("ROcat", img, "ROcat", menu)
        try:
            self.icon.run_detached()
            self.ok = True
        except Exception:
            threading.Thread(target=self.icon.run, daemon=True).start()
            self.ok = True

    def notify(self, text, title="ROcat"):
        if self.icon and self.ok:
            try:
                self.icon.notify(str(text)[:200], title)
            except Exception:
                pass

    def stop(self):
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass
