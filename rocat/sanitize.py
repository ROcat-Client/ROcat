"""One place that turns untrusted data (from the interface or from imported
files) into clean records with known keys, types and lengths."""
import re

_ID = re.compile(r"^[A-Za-z0-9_\-:]{1,64}$")
_FLAG = re.compile(r"^[A-Za-z0-9_]{1,100}$")
_HM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
THEMES = ("midnight", "void", "sakura", "blossom")


def s(v, n=200):
    return str(v if v is not None else "")[:n]


def ident(v):
    v = s(v, 64)
    return v if (v == "" or _ID.match(v)) else ""


def num(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


SETTING_RULES = {
    "theme": lambda v: v if v in THEMES else None,
    "themeClient": lambda v: v if v in THEMES else None,
    "logo": lambda v: v if v in ("auto", "angels", "cuddle", "kitten") else None,
    "animations": bool, "multiInstance": bool, "closeExisting": bool, "autoRejoin": bool,
    "launchMethod": lambda v: v if v in ("direct", "protocol") else None,
    "delay": lambda v: num(v, 0, 120, 8), "pollSec": lambda v: num(v, 1, 10, 3), "rejoinMax": lambda v: num(v, 1, 20, 5),
    "robloxPath": lambda v: s(v, 400), "quickGame": lambda v: s(v, 400), "quickProfile": ident,
    "globalLook": ident, "side": lambda v: v if v in ("alts", "purrfect") else None,
    "clientAccount": lambda v: num(v, 0, 2 ** 63, 0), "clientLook": ident,
    "clientGame": lambda v: s(v, 400), "clientServer": lambda v: s(v, 400),
    "autoSeasons": bool, "closeToTray": bool, "notify": bool, "discord": bool,
    "discordAppId": lambda v: re.sub(r"\D", "", s(v, 24)),
    "autoUpdate": bool, "updateRepo": lambda v: v if re.fullmatch(r"[\w.\-]{1,39}/[\w.\-]{1,100}", s(v, 140)) or v == "" else None,
    "tourDone": bool, "miniOnTop": bool, "themeV": lambda v: num(v, 1, 9, 2),
    "savedGames": lambda v: saved_games(v),
    "badgeShowcase": lambda v: [x for x in (v if isinstance(v, list) else []) if isinstance(x, str) and re.fullmatch(r"[a-z]+-\d{1,6}", x)][:3],
    "badgeSound": bool,
    "community": lambda v: num(v, 0, 2, 0), "communityAsked": bool, "opens": lambda v: num(v, 0, 10 ** 6, 0),
}


def saved_games(v):
    out, seen = [], set()
    for g in (v if isinstance(v, list) else [])[:60]:
        if not isinstance(g, dict):
            continue
        place = re.sub(r"\D", "", s(g.get("place"), 20))
        if not place or place in seen:
            continue
        seen.add(place)
        icon = s(g.get("icon"), 400)
        out.append({"place": place, "name": s(g.get("name"), 80) or f"Place {place}",
                    "icon": icon if re.match(r"^https://[\w.-]+\.rbxcdn\.com/", icon) else "",
                    "creator": s(g.get("creator"), 60), "playing": num(g.get("playing"), 0, 10 ** 8, 0)})
    return out

# settings that make sense to move to another PC in a backup
PORTABLE_SETTINGS = {"theme", "themeClient", "logo", "animations", "multiInstance", "closeExisting", "autoRejoin", "launchMethod",
                     "delay", "pollSec", "rejoinMax", "quickGame", "quickProfile", "globalLook", "clientLook",
                     "autoSeasons", "savedGames", "closeToTray", "notify", "discord", "discordAppId", "autoUpdate", "updateRepo", "miniOnTop"}


def settings(patch, keys=None):
    out = {}
    for k, v in (patch or {}).items():
        rule = SETTING_RULES.get(k)
        if rule is None or (keys is not None and k not in keys):
            continue
        val = rule(v)
        if val is not None:
            out[k] = val
    return out


def schedule(sc):
    sc = sc or {}
    return {"on": bool(sc.get("on")),
            "time": sc.get("time") if _HM.match(s(sc.get("time"), 5)) else "",
            "close": sc.get("close") if _HM.match(s(sc.get("close"), 5)) else "",
            "days": sorted({num(d, 0, 6, 0) for d in (sc.get("days") or [])})}


def preset(p, keep_accounts=True):
    p = p or {}
    return {"id": ident(p.get("id")), "name": s(p.get("name"), 40) or "Slot",
            "game": s(p.get("game"), 400),
            "server": p.get("server") if p.get("server") in ("public", "job", "private") else "public",
            "serverValue": s(p.get("serverValue"), 400), "profile": ident(p.get("profile")),
            "look": ident(p.get("look")) or "__account__",
            "accounts": [num(a, 0, 2 ** 63, 0) for a in (p.get("accounts") or [])][:200] if keep_accounts else [],
            "delay": num(p.get("delay"), 0, 120, 8), "autoRejoin": bool(p.get("autoRejoin")),
            "schedule": schedule(p.get("schedule"))}


def look(l):
    l = l or {}
    v = l.get("visuals") or {}
    out = {"id": ident(l.get("id")), "name": s(l.get("name"), 40) or "Look"}
    for slot in ("sky", "cursor", "shiftlock", "font", "death", "jump"):
        out[slot] = ident(l.get(slot))
    out["visuals"] = {
        "quality": v.get("quality") if v.get("quality") in ("default", "performance", "pretty", "ultra") else "default",
        "graySky": bool(v.get("graySky")), "fullscreen": bool(v.get("fullscreen")),
        "grass": v.get("grass") if v.get("grass") in ("default", "off", "max") else "default",
        "api": v.get("api") if v.get("api") in ("auto", "d3d11", "vulkan", "opengl") else "auto"}
    return out


def profile(p):
    p = dict(p or {})
    p["id"] = ident(p.get("id"))
    p["name"] = s(p.get("name"), 40) or "Profile"
    p["desc"] = s(p.get("desc"), 80)
    p["custom"] = {s(k, 100): (v if isinstance(v, (bool, int, float)) else s(v, 200))
                   for k, v in list((p.get("custom") or {}).items())[:300] if _FLAG.match(str(k))}
    for k in ("graphics", "process", "window"):
        if not isinstance(p.get(k), dict):
            p[k] = {}
    return p
