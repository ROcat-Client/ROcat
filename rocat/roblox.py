"""Roblox web API + launch URI building (stdlib only)."""
import json
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


class RobloxError(Exception):
    pass


_csrf = {}
_ALLOWED_HOSTS = ("roblox.com", "rbxcdn.com")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib copies our Cookie header onto redirects, even to other sites.
    Logged-in requests therefore never follow redirects."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "redirect blocked", headers, fp)


_auth_opener = urllib.request.build_opener(_NoRedirect)


def _check_url(url):
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not any(host == h or host.endswith("." + h) for h in _ALLOWED_HOSTS):
        raise RobloxError("Blocked a request to a non-Roblox address")


def _open(url, cookie=None, method="GET", payload=None, timeout=15):
    _check_url(url)
    headers = {"User-Agent": UA, "Accept": "application/json",
               "Referer": "https://www.roblox.com/", "Origin": "https://www.roblox.com"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    if cookie:
        headers["Cookie"] = f".ROBLOSECURITY={cookie}"
        if method != "GET" and cookie in _csrf:
            headers["x-csrf-token"] = _csrf[cookie]
    for attempt in range(2):
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            return (_auth_opener.open(req, timeout=timeout) if cookie
                    else urllib.request.urlopen(req, timeout=timeout))
        except urllib.error.HTTPError as e:
            tok = e.headers.get("x-csrf-token")
            if e.code == 403 and tok and cookie and attempt == 0:
                _csrf[cookie] = headers["x-csrf-token"] = tok
                continue
            if e.code == 401:
                raise RobloxError("Login expired")
            if e.code == 429:
                raise RobloxError("Rate limited, try again in a moment")
            raise RobloxError(f"Roblox returned HTTP {e.code}")
        except urllib.error.URLError as e:
            raise RobloxError(f"Network error: {e.reason}")
    raise RobloxError("Request failed")


def _json(url, cookie=None, method="GET", payload=None):
    with _open(url, cookie, method, payload) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def clean_cookie(raw):
    c = (raw or "").strip().strip('"').strip()
    if c.lower().startswith(".roblosecurity="):
        c = c.split("=", 1)[1]
    return c.strip().rstrip(";")


def get_user(cookie):
    d = _json("https://users.roblox.com/v1/users/authenticated", cookie)
    if "id" not in d:
        raise RobloxError("Login expired")
    return d


def get_auth_ticket(cookie):
    with _open("https://auth.roblox.com/v1/authentication-ticket", cookie, "POST", {}) as r:
        t = r.headers.get("rbx-authentication-ticket")
    if not t:
        raise RobloxError("Roblox didn't return a launch ticket")
    return t


def get_presence(cookie, user_id):
    d = _json("https://presence.roblox.com/v1/presence/users", cookie, "POST", {"userIds": [user_id]})
    pres = d.get("userPresences") or [{}]
    return pres[0]


def get_headshots(user_ids):
    if not user_ids:
        return {}
    ids = ",".join(str(i) for i in user_ids)
    d = _json(f"https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={ids}"
              "&size=150x150&format=Png&isCircular=false")
    return {x["targetId"]: x.get("imageUrl") for x in d.get("data", []) if x.get("imageUrl")}


def latest_client_version():
    return _json("https://clientsettingscdn.roblox.com/v2/client-version/WindowsPlayer").get("clientVersionUpload")


_place_names = {}


def place_name(place_id):
    place_id = str(place_id)
    if place_id in _place_names:
        return _place_names[place_id]
    uni = _json(f"https://apis.roblox.com/universes/v1/places/{place_id}/universe").get("universeId")
    name = None
    if uni:
        data = _json(f"https://games.roblox.com/v1/games?universeIds={uni}").get("data") or []
        if data:
            name = data[0].get("name")
    _place_names[place_id] = name
    return name


def game_info(place_id):
    """Name, icon and player count for a place, for the saved-games shelf."""
    place_id = str(place_id)
    uni = _json(f"https://apis.roblox.com/universes/v1/places/{place_id}/universe").get("universeId")
    if not uni:
        raise RobloxError("That game doesn't exist")
    g = (_json(f"https://games.roblox.com/v1/games?universeIds={uni}").get("data") or [{}])[0]
    icon = ""
    try:
        d = _json(f"https://thumbnails.roblox.com/v1/games/icons?universeIds={uni}&size=256x256&format=Png&isCircular=false")
        icon = ((d.get("data") or [{}])[0].get("imageUrl")) or ""
    except Exception:
        pass
    if icon and not re.match(r"^https://[\w.-]+\.rbxcdn\.com/", icon):
        icon = ""
    _place_names[place_id] = g.get("name")
    return {"place": place_id, "universe": str(uni), "name": (g.get("name") or f"Place {place_id}")[:80],
            "icon": icon, "playing": int(g.get("playing") or 0), "creator": ((g.get("creator") or {}).get("name") or "")[:60]}


def parse_place_id(text):
    text = (text or "").strip()
    m = re.search(r"/games/(\d+)", text) or re.search(r"[?&]placeId=(\d+)", text)
    if m:
        return m.group(1)
    return text if text.isdigit() else None


def parse_private(text):
    """Returns (kind, place_id|None, code). kind: 'link' (privateServerLinkCode) or 'share'."""
    text = (text or "").strip()
    m = re.search(r"privateServerLinkCode=([\w-]+)", text)
    if m:
        return "link", parse_place_id(text), m.group(1)
    m = re.search(r"share\?code=([\w-]+)", text)
    if m:
        return "share", None, m.group(1)
    if re.fullmatch(r"[\w-]{16,}", text):
        return "link", None, text
    return None, None, None


def resolve_share_link(cookie, code):
    d = _json("https://apis.roblox.com/sharelinks/v1/resolve-link", cookie, "POST",
              {"linkId": code, "linkType": "Server"})
    inv = d.get("privateServerInviteData") or {}
    if not inv.get("placeId") or not inv.get("linkCode"):
        raise RobloxError("Private server link is invalid or expired")
    return str(inv["placeId"]), inv["linkCode"]


def build_launch_uri(ticket, place_id, job_id=None, link_code=None):
    tracker = str(random.randint(10 ** 11, 10 ** 12 - 1))
    if link_code:
        q = {"request": "RequestPrivateGame", "placeId": place_id, "accessCode": "", "linkCode": link_code}
    elif job_id:
        q = {"request": "RequestGameJob", "placeId": place_id, "gameId": job_id, "isTeleport": "true"}
    else:
        q = {"request": "RequestGame", "placeId": place_id}
    q.update(browserTrackerId=tracker, isPlayTogetherGame="false",
             joinAttemptId=str(uuid.uuid4()), joinAttemptOrigin="PlayButton")
    launcher = "https://assetgame.roblox.com/game/PlaceLauncher.ashx?" + urllib.parse.urlencode(q)
    return "+".join([
        "roblox-player:1", "launchmode:play", f"gameinfo:{ticket}",
        f"launchtime:{int(time.time() * 1000)}",
        f"placelauncherurl:{urllib.parse.quote(launcher, safe='')}",
        f"browsertrackerid:{tracker}", "robloxLocale:en_us", "gameLocale:en_us",
        "channel:", "LaunchExp:InApp",
    ])
