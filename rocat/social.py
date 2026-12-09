"""Roblox social lookups: public server list, follow a player, friends online.
All requests go through roblox._open (HTTPS, Roblox hosts only, no redirects)."""
from . import roblox
from .roblox import RobloxError

PRESENCE = {0: "Offline", 1: "Online", 2: "In game", 3: "In Studio", 4: "Invisible"}


def servers(place_id, cookie=None, pages=2, sort="Asc"):
    """Public servers for a place: [{id, playing, maxPlayers, ping, fps}]"""
    place_id = roblox.parse_place_id(str(place_id))
    if not place_id:
        raise RobloxError("Pick a game first")
    out, cursor = [], ""
    for _ in range(max(1, min(pages, 5))):
        url = (f"https://games.roblox.com/v1/games/{place_id}/servers/Public?sortOrder={'Desc' if sort == 'Desc' else 'Asc'}"
               f"&excludeFullGames=true&limit=100" + (f"&cursor={cursor}" if cursor else ""))
        d = roblox._json(url, cookie)
        for s in d.get("data", []):
            out.append({"id": str(s.get("id", ""))[:64], "playing": int(s.get("playing") or 0),
                        "maxPlayers": int(s.get("maxPlayers") or 0), "ping": int(s.get("ping") or 0),
                        "fps": round(float(s.get("fps") or 0))})
        cursor = d.get("nextPageCursor")
        if not cursor:
            break
    return out


def user_by_name(name, cookie=None):
    name = (name or "").strip()[:20]
    if not name:
        raise RobloxError("Type a username")
    d = roblox._json("https://users.roblox.com/v1/usernames/users", cookie, "POST",
                     {"usernames": [name], "excludeBannedUsers": True})
    data = d.get("data") or []
    if not data:
        raise RobloxError(f"No player called {name}")
    u = data[0]
    return {"id": int(u["id"]), "name": u.get("name", name), "displayName": u.get("displayName", name)}


def presence(cookie, user_ids):
    ids = [int(i) for i in user_ids][:100]
    if not ids:
        return {}
    d = roblox._json("https://presence.roblox.com/v1/presence/users", cookie, "POST", {"userIds": ids})
    out = {}
    for p in d.get("userPresences", []):
        t = int(p.get("userPresenceType") or 0)
        out[int(p.get("userId"))] = {
            "type": t, "status": PRESENCE.get(t, "Offline"), "game": p.get("lastLocation") or "",
            "placeId": str(p.get("placeId") or p.get("rootPlaceId") or ""), "jobId": str(p.get("gameId") or "")}
    return out


def follow(cookie, username):
    """Where is this player? Returns user + presence. jobId is only there when
    their privacy settings let you see it (e.g. you're friends)."""
    u = user_by_name(username, cookie)
    p = presence(cookie, [u["id"]]).get(u["id"], {"type": 0, "status": "Offline"})
    u.update(p)
    return u


def users(ids, cookie=None):
    ids = [int(i) for i in ids][:200]
    if not ids:
        return {}
    d = roblox._json("https://users.roblox.com/v1/users", cookie, "POST", {"userIds": ids, "excludeBannedUsers": True})
    return {int(u["id"]): {"name": u.get("name", ""), "displayName": u.get("displayName", "")} for u in d.get("data", [])}


def friend_ids(cookie, user_id):
    uid = int(user_id)
    try:   # newer paginated endpoint
        ids, cursor = [], ""
        for _ in range(6):
            d = roblox._json(f"https://friends.roblox.com/v1/users/{uid}/friends/find?limit=50"
                             + (f"&cursor={cursor}" if cursor else ""), cookie)
            ids += [int(x["id"]) for x in d.get("PageItems", []) if x.get("id")]
            cursor = d.get("NextCursor")
            if not cursor:
                break
        if ids:
            return ids
    except RobloxError:
        pass
    d = roblox._json(f"https://friends.roblox.com/v1/users/{uid}/friends", cookie)
    return [int(x["id"]) for x in d.get("data", []) if x.get("id")]


def friends_online(cookie, user_id):
    ids = friend_ids(cookie, user_id)
    pres = {}
    for i in range(0, len(ids), 100):
        pres.update(presence(cookie, ids[i:i + 100]))
    online = [i for i, p in pres.items() if p["type"] in (1, 2)]
    names = users(online, cookie)
    try:
        heads = roblox.get_headshots(online[:100])
    except Exception:
        heads = {}
    out = []
    for i in online:
        p = pres[i]
        n = names.get(i, {})
        out.append({"id": i, "name": n.get("name", ""), "displayName": n.get("displayName", ""), "avatar": heads.get(i, ""),
                    **p})
    out.sort(key=lambda f: (f["type"] != 2, f["displayName"].lower()))
    return out
