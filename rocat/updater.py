"""Optional auto-update from your own GitHub releases.

A release must contain ROcat-Setup.exe and ROcat-Setup.exe.sha256 (Build ROcat.bat
makes both). The installer is only run if its SHA-256 matches. Downloads are
HTTPS-only and only from GitHub's own hosts.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HOSTS = ("api.github.com", "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")
UA = "ROcat-updater"
MAX_DOWNLOAD = 300 * 1024 * 1024


class UpdateError(Exception):
    pass


def _host_ok(url):
    u = urllib.parse.urlsplit(url)
    return u.scheme == "https" and (u.hostname or "").lower() in HOSTS


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _host_ok(newurl):
            raise urllib.error.HTTPError(newurl, code, "redirect to an unknown host blocked", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_SafeRedirect)


def _get(url, accept="application/json", limit=5_000_000):
    if not _host_ok(url):
        raise UpdateError("Blocked a download from an unknown address")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with _opener.open(req, timeout=30) as r:
            data = r.read(limit + 1)
    except urllib.error.URLError as e:
        raise UpdateError(f"Couldn't reach GitHub ({getattr(e, 'reason', e)})")
    if len(data) > limit:
        raise UpdateError("Download is larger than expected")
    return data


def _ver(tag):
    nums = re.findall(r"\d+", str(tag))[:3]
    return tuple(int(n) for n in nums) + (0,) * (3 - len(nums))


def check(repo, current):
    """-> None (up to date) or {version, notes, exe_url, sha_url}"""
    if not re.fullmatch(r"[\w.\-]{1,39}/[\w.\-]{1,100}", repo or ""):
        raise UpdateError("Set the update source as owner/repo in Settings")
    rel = json.loads(_get(f"https://api.github.com/repos/{repo}/releases/latest"))
    tag = rel.get("tag_name", "")
    if _ver(tag) <= _ver(current):
        return None
    assets = {a.get("name"): a.get("browser_download_url") for a in rel.get("assets", [])}
    exe, sha = assets.get("ROcat-Setup.exe"), assets.get("ROcat-Setup.exe.sha256")
    if not exe or not sha:
        raise UpdateError(f"Release {tag} is missing ROcat-Setup.exe or its .sha256 file")
    return {"version": tag.lstrip("v"), "notes": str(rel.get("body") or "")[:1500], "exe_url": exe, "sha_url": sha}


def download_and_install(info):
    expected = re.findall(r"[0-9a-fA-F]{64}", _get(info["sha_url"], "text/plain", 10_000).decode(errors="ignore"))
    if not expected:
        raise UpdateError("The checksum file is unreadable")
    data = _get(info["exe_url"], "application/octet-stream", MAX_DOWNLOAD)
    if hashlib.sha256(data).hexdigest().lower() != expected[0].lower():
        raise UpdateError("Download doesn't match its checksum, so it wasn't installed")
    path = os.path.join(tempfile.mkdtemp(prefix="rocat-update-"), "ROcat-Setup.exe")
    with open(path, "wb") as f:
        f.write(data)
    flags = 0x00000008 | 0x00000200 if os.name == "nt" else 0   # DETACHED_PROCESS | NEW_PROCESS_GROUP
    subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], creationflags=flags, close_fds=True)
    return path
