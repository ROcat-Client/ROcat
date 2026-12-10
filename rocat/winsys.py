"""Windows-only helpers: DPAPI, multi-instance lock, process tweaks, window layout.

Every function degrades to a harmless no-op on other platforms so the rest of
the app can be tested anywhere.
"""
import ctypes
import hashlib
import math
import os
import sys
from pathlib import Path

IS_WIN = sys.platform == "win32"
ROBLOX_EXE = "RobloxPlayerBeta.exe"

if IS_WIN:
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    c32 = ctypes.WinDLL("crypt32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    class CPU_RATE(ctypes.Structure):
        _fields_ = [("ControlFlags", wintypes.DWORD), ("CpuRate", wintypes.DWORD)]

    k32.LocalFree.argtypes = [ctypes.c_void_p]
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k32.CreateEventW.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    u32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u32.IsWindowVisible.argtypes = [wintypes.HWND]
    u32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u32.IsIconic.argtypes = [wintypes.HWND]
    u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
    u32.IsZoomed.argtypes = [wintypes.HWND]
    u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    try:
        u32.GetDpiForWindow.argtypes = [wintypes.HWND]
    except AttributeError:
        pass

PROCESS_TERMINATE = 0x0001
PROCESS_SET_QUOTA = 0x0100
PROCESS_QUERY_INFORMATION = 0x0400


def set_dpi_aware():
    if IS_WIN:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


# ---------------------------------------------------------------- DPAPI
def _blob(data: bytes):
    buf = ctypes.create_string_buffer(data, len(data))
    return DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def protect(data: bytes, entropy: bytes = None) -> bytes:
    """DPAPI-encrypt for the current Windows user. With `entropy`, the same secret
    is also needed to decrypt (ROcat passes a key derived from the app password)."""
    if not IS_WIN:
        # test stand-in only (not secure): mimics DPAPI refusing without the same entropy
        return (b"\x00ENT" + hashlib.sha256(entropy).digest()[:8] + data) if entropy else data
    bi, _keep = _blob(data)
    ent, _keep2 = _blob(entropy) if entropy else (None, None)
    bo = DATA_BLOB()
    if not c32.CryptProtectData(ctypes.byref(bi), "ROcat", ctypes.byref(ent) if ent else None,
                                None, None, 0x1, ctypes.byref(bo)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(bo.pbData, bo.cbData)
    finally:
        k32.LocalFree(ctypes.cast(bo.pbData, ctypes.c_void_p))


def unprotect(data: bytes, entropy: bytes = None) -> bytes:
    if not IS_WIN:
        tagged = data.startswith(b"\x00ENT")
        if entropy:
            if not data.startswith(b"\x00ENT" + hashlib.sha256(entropy).digest()[:8]):
                raise ValueError("wrong key")
            return data[12:]
        if tagged:
            raise ValueError("needs key")
        return data
    bi, _keep = _blob(data)
    ent, _keep2 = _blob(entropy) if entropy else (None, None)
    bo = DATA_BLOB()
    if not c32.CryptUnprotectData(ctypes.byref(bi), None, ctypes.byref(ent) if ent else None,
                                  None, None, 0x1, ctypes.byref(bo)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(bo.pbData, bo.cbData)
    finally:
        k32.LocalFree(ctypes.cast(bo.pbData, ctypes.c_void_p))


# ---------------------------------------------------------------- multi-instance
class MultiInstance:
    """Lets several Roblox clients run at once.

    Roblox allows one client by creating a named object (ROBLOX_singletonEvent,
    older clients ROBLOX_singletonMutex). If ROcat creates those names first,
    Roblox's check never trips. If Roblox was already running, Roblox owns them,
    so ROcat closes that one handle inside the running client(s) instead, the
    same thing Process Explorer's "Close handle" does by hand."""
    NAMES = ("ROBLOX_singletonMutex", "ROBLOX_singletonEvent")
    ERROR_ALREADY_EXISTS = 183

    def __init__(self):
        self.handles = []
        self.owned = False      # True only when ROcat created the names itself
        self.last_error = ""

    @property
    def enabled(self):
        return self.owned or not IS_WIN

    def enable(self):
        if not IS_WIN:
            return True
        if self.owned:
            return True
        self.disable()
        owned = True
        for name in self.NAMES:
            ctypes.set_last_error(0)
            h = k32.CreateMutexW(None, True, name)
            err = ctypes.get_last_error()
            if not h:
                # 6 = ERROR_INVALID_HANDLE: the name exists as an Event that Roblox made
                owned = False
                continue
            self.handles.append(h)
            if err == self.ERROR_ALREADY_EXISTS:
                owned = False
        self.owned = owned
        if not owned:
            # a running Roblox holds the lock; our copies would not help, drop them
            for h in self.handles:
                k32.CloseHandle(h)
            self.handles = []
        return self.owned

    def disable(self):
        if IS_WIN:
            for h in self.handles:
                k32.CloseHandle(h)
        self.handles = []
        self.owned = False

    def ensure(self, running_pids):
        """Call before each launch. Returns True when another client can start."""
        if not IS_WIN or self.owned:
            return True
        if self.enable():
            return True
        closed = 0
        for pid in running_pids:
            try:
                closed += close_named_handles(pid, self.NAMES)
            except OSError as e:
                self.last_error = str(e)
        # once Roblox no longer holds the names, take them so later clients stay fine
        return self.enable() or closed > 0


# --------------------------------------------------- handle cleanup in a process
if IS_WIN:
    ntdll = ctypes.WinDLL("ntdll")

    class _HandleEntry(ctypes.Structure):
        _fields_ = [("Object", ctypes.c_void_p), ("UniqueProcessId", ctypes.c_size_t),
                    ("HandleValue", ctypes.c_size_t), ("GrantedAccess", wintypes.ULONG),
                    ("CreatorBackTraceIndex", wintypes.USHORT), ("ObjectTypeIndex", wintypes.USHORT),
                    ("HandleAttributes", wintypes.ULONG), ("Reserved", wintypes.ULONG)]

    class _UStr(ctypes.Structure):
        _fields_ = [("Length", wintypes.USHORT), ("MaximumLength", wintypes.USHORT), ("Buffer", ctypes.c_void_p)]

    ntdll.NtQuerySystemInformation.restype = ctypes.c_long
    ntdll.NtQuerySystemInformation.argtypes = [ctypes.c_int, ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG)]
    ntdll.NtQueryObject.restype = ctypes.c_long
    ntdll.NtQueryObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG)]
    k32.DuplicateHandle.argtypes = [wintypes.HANDLE, wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.HANDLE),
                                    wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.DuplicateHandle.restype = wintypes.BOOL
    k32.GetCurrentProcess.restype = wintypes.HANDLE


def _handles_of(pids):
    """All handle entries (pid, handle value, type index) owned by the given processes."""
    size = 1 << 20
    while True:
        buf = ctypes.create_string_buffer(size)
        need = wintypes.ULONG(0)
        st = ntdll.NtQuerySystemInformation(64, buf, size, ctypes.byref(need))   # SystemExtendedHandleInformation
        if st & 0xFFFFFFFF == 0xC0000004:                                           # STATUS_INFO_LENGTH_MISMATCH
            size = max(size * 2, need.value + (1 << 16))
            if size > (1 << 30):
                raise OSError("handle list too large")
            continue
        if st != 0:
            raise OSError(f"NtQuerySystemInformation failed (0x{st & 0xFFFFFFFF:08x})")
        break
    count = ctypes.c_size_t.from_buffer(buf, 0).value
    off = ctypes.sizeof(ctypes.c_size_t) * 2
    count = min(count, (size - off) // ctypes.sizeof(_HandleEntry))
    arr = (_HandleEntry * count).from_buffer(buf, off)
    want = set(pids)
    return [(e.UniqueProcessId, e.HandleValue, e.ObjectTypeIndex) for e in arr if e.UniqueProcessId in want]


def _object_text(h, cls):
    buf = ctypes.create_string_buffer(1024)
    need = wintypes.ULONG(0)
    if ntdll.NtQueryObject(h, cls, buf, 1024, ctypes.byref(need)) != 0:
        return ""
    u = _UStr.from_buffer(buf)
    return ctypes.wstring_at(u.Buffer, u.Length // 2) if u.Buffer and u.Length else ""


def close_named_handles(pid, names):
    """Close handles to Event/Mutant objects whose name ends with one of `names`
    inside process `pid`. Returns how many were closed."""
    if not IS_WIN:
        return 0
    PROCESS_DUP_HANDLE, DUPLICATE_CLOSE_SOURCE, DUPLICATE_SAME_ACCESS = 0x40, 0x1, 0x2
    hp = k32.OpenProcess(PROCESS_DUP_HANDLE, False, pid)
    if not hp:
        raise OSError(f"can't open Roblox process {pid} (error {ctypes.get_last_error()})")
    me, closed, type_names = k32.GetCurrentProcess(), 0, {}
    try:
        for _, hv, tix in _handles_of([pid]):
            tname = type_names.get(tix)
            if tname is not None and tname not in ("Event", "Mutant"):
                continue                       # skip files and pipes: naming those can hang
            dup = wintypes.HANDLE()
            if not k32.DuplicateHandle(hp, hv, me, ctypes.byref(dup), 0, False, DUPLICATE_SAME_ACCESS):
                continue
            try:
                if tname is None:
                    tname = type_names[tix] = _object_text(dup, 2)    # ObjectTypeInformation
                if tname not in ("Event", "Mutant"):
                    continue
                oname = _object_text(dup, 1)                          # ObjectNameInformation
            finally:
                k32.CloseHandle(dup)
            if any(oname.endswith("\\" + n) for n in names):
                if k32.DuplicateHandle(hp, hv, None, None, 0, False, DUPLICATE_CLOSE_SOURCE):
                    closed += 1
    finally:
        k32.CloseHandle(hp)
    return closed


# ---------------------------------------------------------------- processes
def _psutil():
    try:
        import psutil
        return psutil
    except ImportError:
        return None


def roblox_pids():
    ps = _psutil()
    if not ps:
        return set()
    out = set()
    for p in ps.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == ROBLOX_EXE.lower():
                out.add(p.pid)
        except Exception:
            pass
    return out


def pid_alive(pid):
    ps = _psutil()
    if not ps or not pid:
        return False
    try:
        p = ps.Process(pid)
        return p.is_running() and p.status() != ps.STATUS_ZOMBIE and p.name().lower() == ROBLOX_EXE.lower()
    except Exception:
        return False


def kill_pid(pid):
    ps = _psutil()
    if ps and pid:
        try:
            ps.Process(pid).kill()
        except Exception:
            pass


def kill_all_roblox():
    for pid in roblox_pids():
        kill_pid(pid)


PRIORITY = {"idle": 0x40, "below": 0x4000, "normal": 0x20, "above": 0x8000, "high": 0x80}


def set_priority(pid, level):
    ps = _psutil()
    if ps and IS_WIN and level in PRIORITY:
        ps.Process(pid).nice(PRIORITY[level])


def set_affinity(pid, cores):
    ps = _psutil()
    if ps and cores:
        ps.Process(pid).cpu_affinity(list(cores))


def cpu_count():
    ps = _psutil()
    return (ps.cpu_count() if ps else os.cpu_count()) or 1


def cpu_limit(pid, percent):
    """Hard-caps the process' CPU use with a job object. Returns the job handle (keep it open)."""
    if not IS_WIN or percent <= 0:
        return None
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return None
    info = CPU_RATE(0x1 | 0x4, max(1, min(10000, int(percent * 100))))
    ok = k32.SetInformationJobObject(job, 15, ctypes.byref(info), ctypes.sizeof(info))
    h = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, pid)
    if ok and h:
        ok = k32.AssignProcessToJobObject(job, h)
    if h:
        k32.CloseHandle(h)
    if not ok:
        k32.CloseHandle(job)
        return None
    return job


def close_handle(h):
    if IS_WIN and h:
        try:
            k32.CloseHandle(h)
        except Exception:
            pass


def trim_memory(pid):
    if not IS_WIN:
        return False
    h = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        return False
    try:
        return bool(psapi.EmptyWorkingSet(h))
    finally:
        k32.CloseHandle(h)


def memory_mb(pid):
    ps = _psutil()
    try:
        return round(ps.Process(pid).memory_info().rss / 1048576)
    except Exception:
        return 0


_com_ready = False


def mute_pid(pid, mute=True):
    """Mutes the Roblox client's own audio session (needs pycaw). True once applied."""
    global _com_ready
    if not IS_WIN:
        return True
    try:
        if not _com_ready:
            import comtypes
            comtypes.CoInitialize()
            _com_ready = True
        from pycaw.pycaw import AudioUtilities
        for s in AudioUtilities.GetAllSessions():
            if s.Process and s.Process.pid == pid:
                s.SimpleAudioVolume.SetMute(1 if mute else 0, None)
                return True
    except Exception:
        pass
    return False


# ---------------------------------------------------------------- windows
def windows_by_pid(pids):
    """{pid: largest visible top-level hwnd} for the given pids."""
    found = {}
    if not IS_WIN:
        return found
    pids = set(pids)

    def cb(hwnd, _):
        if u32.IsWindowVisible(hwnd) and u32.GetWindowTextLengthW(hwnd) > 0:
            pid = wintypes.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in pids:
                r = wintypes.RECT()
                u32.GetWindowRect(hwnd, ctypes.byref(r))
                area = (r.right - r.left) * (r.bottom - r.top)
                if pid.value not in found or area > found[pid.value][1]:
                    found[pid.value] = (hwnd, area)
        return True

    u32.EnumWindows(WNDENUMPROC(cb), 0)
    return {pid: v[0] for pid, v in found.items()}


def resize_window(hwnd, w, h):
    if IS_WIN and hwnd:
        if u32.IsIconic(hwnd):
            u32.ShowWindow(hwnd, 9)
        u32.SetWindowPos(hwnd, None, 0, 0, int(w), int(h), 0x0002 | 0x0004 | 0x0010)


def work_area():
    if not IS_WIN:
        return (0, 0, 1920, 1040)
    r = wintypes.RECT()
    u32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
    return (r.left, r.top, r.right, r.bottom)


def grid_layout(n, area, gap=6, aspect=16 / 9):
    """Pick the column count whose cells are biggest while staying close to 16:9."""
    left, top, right, bottom = area
    W, H = right - left, bottom - top
    best = None
    for cols in range(1, n + 1):
        rows = math.ceil(n / cols)
        cw = (W - gap * (cols + 1)) / cols
        ch = (H - gap * (rows + 1)) / rows
        w = min(cw, ch * aspect)
        h = w / aspect
        if best is None or w * h > best[0]:
            best = (w * h, cols, rows, cw, ch)
    _, cols, rows, cw, ch = best
    rects = []
    for i in range(n):
        r, c = divmod(i, cols)
        rects.append((int(left + gap + c * (cw + gap)), int(top + gap + r * (ch + gap)), int(cw), int(ch)))
    return rects


def tile_roblox_windows():
    pids = sorted(roblox_pids())
    wins = windows_by_pid(pids)
    hwnds = [wins[p] for p in pids if p in wins]
    if not hwnds:
        return 0
    for hwnd, (x, y, w, h) in zip(hwnds, grid_layout(len(hwnds), work_area())):
        u32.ShowWindow(hwnd, 9)
        u32.SetWindowPos(hwnd, None, x, y, w, h, 0x0004 | 0x0010)
    return len(hwnds)


# ---------------------------------------------------------------- roblox install
def roblox_version_dirs():
    roots = []
    la = os.environ.get("LOCALAPPDATA")
    if la:
        roots.append(Path(la) / "Roblox" / "Versions")
    for env in ("ProgramFiles(x86)", "ProgramFiles"):
        if os.environ.get(env):
            roots.append(Path(os.environ[env]) / "Roblox" / "Versions")
    dirs = []
    for root in roots:
        if root.is_dir():
            for d in root.iterdir():
                if (d / ROBLOX_EXE).is_file():
                    dirs.append(d)
    return sorted(dirs, key=lambda d: (d / ROBLOX_EXE).stat().st_mtime, reverse=True)


def find_player(override=""):
    """Only ever returns a file named RobloxPlayerBeta.exe, so a tampered setting
    can't make ROcat start some other program."""
    if override:
        p = Path(override)
        cand = p if p.name.lower() == ROBLOX_EXE.lower() else p / ROBLOX_EXE
        if cand.is_file() and cand.name.lower() == ROBLOX_EXE.lower():
            return cand
    dirs = roblox_version_dirs()
    return dirs[0] / ROBLOX_EXE if dirs else None


# ---------------------------------------------------------------- layouts
def layout_rects(n, layout, area, saved=None, gap=6):
    """Window rectangles (x, y, w, h) for n windows."""
    left, top, right, bottom = area
    W, H = right - left, bottom - top
    if n <= 0:
        return []
    if layout == "focus" and n > 1:
        mw = int(W * .66)
        rects = [(left + gap, top + gap, mw - gap * 2, H - gap * 2)]
        sh = (H - gap) // (n - 1)
        for i in range(n - 1):
            rects.append((left + mw, top + gap + i * sh, W - mw - gap, sh - gap))
        return rects
    if layout == "columns":
        cw = (W - gap) // n
        return [(left + gap + i * cw, top + gap, cw - gap, H - gap * 2) for i in range(n)]
    if layout == "corner":
        w, h = 400, 260
        cols = max(1, min(n, (W // 2) // (w + gap)))
        return [(right - (i % cols + 1) * (w + gap), bottom - (i // cols + 1) * (h + gap), w, h) for i in range(n)]
    if layout == "saved" and saved:
        rects = []
        for i in range(n):
            if i < len(saved):
                fx, fy, fw, fh = saved[i]
                rects.append((int(left + fx * W), int(top + fy * H), int(fw * W), int(fh * H)))
            else:   # more windows than the saved layout: small ones in the corner
                w, h = 320, 220
                k = i - len(saved)
                rects.append((right - (k + 1) * (w + gap), bottom - h - gap, w, h))
        return rects
    return grid_layout(n, area, gap)


def tile_layout(pids, layout="grid", saved=None):
    wins = windows_by_pid(pids)
    hwnds = [wins[p] for p in pids if p in wins]
    if not hwnds:
        return 0
    name = "saved" if saved else layout
    for hwnd, (x, y, w, h) in zip(hwnds, layout_rects(len(hwnds), name, work_area(), saved)):
        if IS_WIN:
            u32.ShowWindow(hwnd, 9)
            u32.SetWindowPos(hwnd, None, x, y, max(160, w), max(120, h), 0x0004 | 0x0010)
    return len(hwnds)


def capture_layout(pids):
    """Current window positions as fractions of the work area (survives resolution changes)."""
    if not IS_WIN:
        return []
    left, top, right, bottom = work_area()
    W, H = max(1, right - left), max(1, bottom - top)
    wins = windows_by_pid(pids)
    out = []
    for p in pids:
        if p in wins:
            r = wintypes.RECT()
            u32.GetWindowRect(wins[p], ctypes.byref(r))
            out.append([round((r.left - left) / W, 4), round((r.top - top) / H, 4),
                        round((r.right - r.left) / W, 4), round((r.bottom - r.top) / H, 4)])
    return out


def screenshots_dirs():
    """Folders where Roblox saves screenshots (Pictures\\Roblox, also under OneDrive)."""
    home = Path.home()
    cands = [home / "Pictures" / "Roblox"]
    for env in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if os.environ.get(env):
            cands.append(Path(os.environ[env]) / "Pictures" / "Roblox")
    if IS_WIN:
        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0027, None, 0, buf) == 0:   # CSIDL_MYPICTURES
                cands.insert(0, Path(buf.value) / "Roblox")
        except Exception:
            pass
    seen, out = set(), []
    for c in cands:
        k = str(c).lower()
        if k not in seen and c.is_dir():
            seen.add(k)
            out.append(c)
    return out


def set_on_top(hwnd_title, on):
    """Fallback for keeping a window above others."""
    if not IS_WIN:
        return False
    hwnd = u32.FindWindowW(None, hwnd_title)
    if not hwnd:
        return False
    return bool(u32.SetWindowPos(hwnd, -1 if on else -2, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010))


# ---------------------------------------------------------------- own window
def own_window(title="ROcat"):
    """The HWND of ROcat's own main window (this process, matching title), or 0."""
    if not IS_WIN:
        return 0
    pid, found = os.getpid(), []

    def cb(hwnd, _):
        p = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd):
            n = u32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value == title:
                found.append(hwnd)
                return False
        return True
    try:
        u32.EnumWindows(WNDENUMPROC(cb), 0)
    except Exception:
        return 0
    return found[0] if found else 0


def window_rect(hwnd):
    r = wintypes.RECT()
    if hwnd and u32.GetWindowRect(hwnd, ctypes.byref(r)):
        return (r.left, r.top, r.right - r.left, r.bottom - r.top)
    return None


def _dpi_scale(hwnd):
    try:
        return max(1.0, u32.GetDpiForWindow(hwnd) / 96.0)
    except Exception:
        return 1.0


def place_window(hwnd, width=None, height=None, x=None, y=None, topmost=None, restore=False, scale=True):
    """Resize/move/pin a window with plain Win32 calls (safe from any thread)."""
    if not (IS_WIN and hwnd):
        return False
    if restore and (u32.IsZoomed(hwnd) or u32.IsIconic(hwnd)):
        u32.ShowWindow(hwnd, 9)                      # SW_RESTORE
    flags = 0x0010 | 0x0200                          # NOACTIVATE | NOOWNERZORDER
    after = 0
    if topmost is None:
        flags |= 0x0004                              # NOZORDER
    else:
        after = -1 if topmost else -2                # TOPMOST / NOTOPMOST
    if width is None or height is None:
        flags |= 0x0001                              # NOSIZE
        width = height = 0
    elif scale:
        s = _dpi_scale(hwnd)
        width, height = int(width * s), int(height * s)
    if x is None or y is None:
        flags |= 0x0002                              # NOMOVE
        x = y = 0
    return bool(u32.SetWindowPos(hwnd, after, int(x), int(y), int(width), int(height), flags))
